"""根据 MySQL 表结构生成模型文件（与具体项目无关）。

本文件分两部分：
    MysqlModelsGeneratorUtil：通用生成器，只接收参数，不依赖任何项目结构；
    文件末尾的 __main__ 块：项目接入点，包含数据库连接、输出目录与 Base 配置；
    移植到其他项目时，只需要修改这里的几个参数即可
用法：
    python ./util/MysqlModelsGeneratorUtil.py
生成规则：
    - 表名映射类名/文件名：order_item -> OrderItem
    - 列名映射属性名：created_at -> createdAt，并显式声明数据库列名
    - 生成列、类型、主键、nullable、server_default、ON UPDATE
    - 单个整数主键自动加 autoincrement=True
    - 文件头默认写 "# 由MysqlModelsGeneratorUtil工具类生成，可手动调整"，可用 header 覆盖
    - 不生成索引、唯一约束、外键、relationship，这些以数据库为准
类型映射：
    TINYINT / MEDIUMINT / INT                  Integer
    SMALLINT                                   SmallInteger
    BIGINT                                     BigInteger
    DECIMAL(p,s) / NUMERIC(p,s)                Numeric(p, s)
    FLOAT / DOUBLE / REAL                      Float
    BIT                                        LargeBinary
    BOOLEAN                                    Boolean
    YEAR                                       Integer
    CHAR(n) / VARCHAR(n)                       String(n)
    TINYTEXT / TEXT / MEDIUMTEXT / LONGTEXT    Text
    BINARY(n) / VARBINARY(n)                   LargeBinary
    TINYBLOB / BLOB / MEDIUMBLOB / LONGBLOB    LargeBinary
    ENUM('a', 'b')                             Enum('a', 'b')
    SET('a', 'b')                              Text
    DATE                                       Date
    TIME                                       Time
    DATETIME / TIMESTAMP                       DateTime
    JSON                                       JSON
说明：
    - unsigned 标记不保留，unsigned 整数仍映射为对应的整数类型
    - MySQL 的 BOOLEAN 实际是 TINYINT(1)，反射后通常按 Integer 处理
    - SET 按字符串处理，统一映射为 Text
以下情况会中止生成，且不写入任何文件：
    - 列类型无法映射（如 geometry 或驱动无法识别的类型）
    - 表名无法转换为合法类名（数字开头、Python 关键字等）
    - 列名无法转换为合法属性名（数字开头、Python 关键字等）
    - 列名转换后与 SQLAlchemy 保留属性冲突（metadata、registry）
    - 同一张表内有两个列映射成同一个属性名
    - 两个表映射成同一个类名
    - 传入 baseFile 且文件不存在
执行前会列出将被覆盖的文件，输入 y 继续；其他输入取消，且不写入任何文件。
数据库没有表时直接退出，不写入文件；输出目录中没有对应表的 .py 只提示、不删除。
"""

import keyword
import re
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy import types


class _UnsupportedTypeError(ValueError):
    """列类型无法映射到 SQLAlchemy 类型。"""


class MysqlModelsGeneratorUtil:
    """通用模型生成器，不依赖具体项目结构。

    参数：
        databaseUrl: SQLAlchemy 数据库连接串
        outputDir:   模型文件输出目录
        baseImport:  生成文件里 Base 的导入路径，例如 "model.Base"
        baseFile:    可选的 Base 文件路径，传入时会检查是否存在
        header:      可选的文件头注释
    """

    _reservedAttrNames = {"metadata", "registry"}
    _defaultHeader = "# 由MysqlModelsGeneratorUtil工具类生成，可手动调整"

    def __init__(self, databaseUrl, outputDir, baseImport, baseFile=None, header=None):
        self.databaseUrl = databaseUrl
        self.outputDir = Path(outputDir)
        self.baseImport = baseImport
        self.baseFile = Path(baseFile) if baseFile else None
        self.header = header or self._defaultHeader

    # ------------------------------------------------------------------ 入口

    def generate(self):
        """执行生成流程，返回进程退出码。"""
        engine = create_engine(self.databaseUrl)
        try:
            inspector = inspect(engine)
            tableNames = sorted(inspector.get_table_names())

            if not tableNames:
                print("数据库中没有任何表，未生成文件")
                return 0

            if self.baseFile is not None and not self.baseFile.exists():
                print(f"错误: 缺少模型基类 {self.baseFile}，请先创建后再执行")
                return 1

            onUpdateColumns = self._loadOnUpdateColumns(engine)
            plans, errors = self._buildPlans(inspector, tableNames, onUpdateColumns)

            if errors:
                for message in errors:
                    print(f"错误: {message}")
                print("生成已中止，未修改任何文件")
                return 1

            if not self._confirm(plans, engine.url.database):
                print("已取消，未修改任何文件")
                return 1

            self._writeFiles(plans)
            self._reportOrphans(plans)
            return 0
        finally:
            engine.dispose()

    # ------------------------------------------------------------------ 流程

    def _buildPlans(self, inspector, tableNames, onUpdateColumns):
        """逐表生成源码，返回 (待写入列表, 错误列表)。"""
        plans = []
        errors = []
        usedClassNames = {}

        for tableName in tableNames:
            try:
                columns = inspector.get_columns(tableName)
                primaryKeys = (
                    inspector.get_pk_constraint(tableName).get("constrained_columns") or []
                )
                className, source = self._renderModelSource(
                    tableName,
                    columns,
                    primaryKeys,
                    onUpdateColumns,
                )
            except _UnsupportedTypeError as exc:
                errors.append(f"{tableName}: 不支持的类型 {exc}")
                continue
            except ValueError as exc:
                errors.append(str(exc))
                continue

            if className in usedClassNames:
                errors.append(
                    f"表 {usedClassNames[className]!r} 与 {tableName!r} "
                    f"都映射为类名 {className!r}"
                )
                continue

            usedClassNames[className] = tableName
            plans.append((className, self.outputDir / f"{className}.py", source))

        return plans, errors

    def _confirm(self, plans, databaseName):
        """打印待写入清单并等待用户确认。"""
        print(f"即将从数据库 {databaseName} 生成 {len(plans)} 个模型文件到 {self.outputDir.name}/：")
        for _, path, _ in plans:
            mark = "覆盖已有文件" if path.exists() else "新建"
            print(f"  {path.name:<24} {mark}")

        print("继续会覆盖已存在的文件，是否继续？(y/N): ", end="")
        try:
            answer = input().strip()
        except EOFError:
            return False
        return answer in ("y", "Y")

    def _writeFiles(self, plans):
        """把生成结果写入输出目录。"""
        self.outputDir.mkdir(parents=True, exist_ok=True)
        for _, path, source in plans:
            path.write_text(source, encoding="utf-8", newline="\r\n")
        print(f"完成，共写入 {len(plans)} 个模型文件")

    def _reportOrphans(self, plans):
        """提示没有对应表的模型文件，不做删除。"""
        generatedNames = {path.name for _, path, _ in plans}
        reservedNames = {"__init__.py"}
        if self.baseFile is not None:
            reservedNames.add(self.baseFile.name)

        orphans = sorted(
            path.name
            for path in self.outputDir.glob("*.py")
            if path.name not in generatedNames and path.name not in reservedNames
        )
        if not orphans:
            return

        print("以下文件没有对应的表，未做处理：")
        for name in orphans:
            print(f"  {name}")

    # ------------------------------------------------------------------ 命名转换

    @staticmethod
    def _tableToClassName(tableName):
        """order_item -> OrderItem。"""
        parts = [part for part in re.split(r"[^0-9a-zA-Z]+", tableName) if part]
        if not parts:
            raise ValueError(f"表名 {tableName!r} 无法转换为类名")

        className = "".join(part[:1].upper() + part[1:] for part in parts)
        if className[0].isdigit():
            raise ValueError(f"表名 {tableName!r} 转换出的类名以数字开头")
        if keyword.iskeyword(className) or not className.isidentifier():
            raise ValueError(f"表名 {tableName!r} 无法转换为合法的类名")
        return className

    @staticmethod
    def _columnToAttrName(columnName):
        """created_at -> createdAt。"""
        parts = [part for part in re.split(r"[^0-9a-zA-Z]+", columnName) if part]
        if not parts:
            raise ValueError(f"列名 {columnName!r} 无法转换为属性名")

        attrName = parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:])
        if attrName[0].isdigit():
            raise ValueError(f"列名 {columnName!r} 转换出的属性名以数字开头")
        if keyword.iskeyword(attrName) or not attrName.isidentifier():
            raise ValueError(f"列名 {columnName!r} 无法转换为合法的属性名")
        if attrName in MysqlModelsGeneratorUtil._reservedAttrNames:
            raise ValueError(
                f"列名 {columnName!r} 转换出的属性名 {attrName!r} 与 SQLAlchemy 保留名冲突"
            )
        return attrName

    # ------------------------------------------------------------------ 数据库元数据

    @staticmethod
    def _loadOnUpdateColumns(engine):
        """返回所有带 ON UPDATE 的 (表名, 列名) 集合。"""
        sql = text(
            "SELECT TABLE_NAME, COLUMN_NAME, EXTRA FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = :schema"
        )
        with engine.connect() as conn:
            rows = conn.execute(sql, {"schema": engine.url.database}).fetchall()
        return {
            (row[0], row[1])
            for row in rows
            if row[2] and "on update" in str(row[2]).lower()
        }

    # ------------------------------------------------------------------ 代码生成

    @staticmethod
    def _renderColumnType(columnType):
        """返回 (类型表达式, 需要导入的类型名)。"""
        # MySQL 方言里部分类型不继承通用类型，只能按类名判断
        typeName = type(columnType).__name__
        if typeName in {"TINYBLOB", "MEDIUMBLOB", "LONGBLOB", "BIT"}:
            return "LargeBinary", "LargeBinary"
        if typeName == "YEAR":
            return "Integer", "Integer"
        if isinstance(columnType, types.Enum):
            values = ", ".join(repr(value) for value in columnType.enums)
            return f"Enum({values})", "Enum"
        if typeName == "SET":
            return "Text", "Text"

        if isinstance(columnType, types.BigInteger):
            return "BigInteger", "BigInteger"
        if isinstance(columnType, types.SmallInteger):
            return "SmallInteger", "SmallInteger"
        if isinstance(columnType, types.Integer):
            return "Integer", "Integer"
        # Float 是 Numeric 的子类，必须先判断
        if isinstance(columnType, types.Float):
            return "Float", "Float"
        if isinstance(columnType, types.Numeric):
            if columnType.precision is not None and columnType.scale is not None:
                return f"Numeric({columnType.precision}, {columnType.scale})", "Numeric"
            return "Numeric", "Numeric"
        if isinstance(columnType, types.DateTime):
            return "DateTime", "DateTime"
        if isinstance(columnType, types.Date):
            return "Date", "Date"
        if isinstance(columnType, types.Time):
            return "Time", "Time"
        if isinstance(columnType, types.JSON):
            return "JSON", "JSON"
        if isinstance(columnType, types.Boolean):
            return "Boolean", "Boolean"
        if isinstance(columnType, (types.LargeBinary, types.BINARY, types.VARBINARY)):
            return "LargeBinary", "LargeBinary"
        # MySQL 方言里 TINYTEXT / MEDIUMTEXT / LONGTEXT 并不继承 Text，只能按类名判断
        if isinstance(columnType, types.Text) or type(columnType).__name__ in {
            "TINYTEXT",
            "MEDIUMTEXT",
            "LONGTEXT",
        }:
            return "Text", "Text"
        if isinstance(columnType, types.String):
            length = getattr(columnType, "length", None)
            return (f"String({length})", "String") if length else ("String", "String")
        raise _UnsupportedTypeError(type(columnType).__name__)

    @staticmethod
    def _renderColumn(column, isPrimaryKey, isSinglePrimaryKey, onUpdate):
        """返回 (属性名, 源代码行, 需要导入的类型名)。"""
        columnName = column["name"]
        attrName = MysqlModelsGeneratorUtil._columnToAttrName(columnName)
        typeExpression, typeName = MysqlModelsGeneratorUtil._renderColumnType(column["type"])

        args = []
        if attrName != columnName:
            args.append(f'"{columnName}"')
        args.append(typeExpression)

        if isPrimaryKey:
            args.append("primary_key=True")
        if isPrimaryKey and isSinglePrimaryKey and isinstance(column["type"], types.Integer):
            args.append("autoincrement=True")
        if not isPrimaryKey and not column["nullable"]:
            args.append("nullable=False")

        defaultValue = column.get("default")
        if defaultValue is not None:
            defaultText = str(defaultValue)
            upperDefault = defaultText.upper()
            # MySQL 方言会把 EXTRA 里的 "ON UPDATE CURRENT_TIMESTAMP" 拼进 default
            if " ON UPDATE " in upperDefault:
                onUpdate = True
                defaultText = defaultText[: upperDefault.index(" ON UPDATE ")].strip()
            if defaultText.upper() != "NULL":
                args.append(f"server_default=text({defaultText!r})")

        if onUpdate:
            args.append("onupdate=func.now()")

        line = f"    {attrName} = Column({', '.join(args)})"
        return attrName, line, typeName

    def _renderModelSource(self, tableName, columns, primaryKeys, onUpdateColumns):
        """生成单个模型文件的源码。"""
        className = self._tableToClassName(tableName)
        isSinglePrimaryKey = len(primaryKeys) == 1
        tableOnUpdateColumns = {
            columnName for table, columnName in onUpdateColumns if table == tableName
        }

        lines = [self.header]
        usedTypes = set()
        columnLines = []
        usedAttrs = {}

        for column in columns:
            attrName, line, typeName = self._renderColumn(
                column,
                column["name"] in primaryKeys,
                isSinglePrimaryKey,
                column["name"] in tableOnUpdateColumns,
            )
            if attrName in usedAttrs:
                raise ValueError(
                    f"{tableName}: 列 {usedAttrs[attrName]!r} 与 {column['name']!r} "
                    f"都映射为属性 {attrName!r}"
                )
            usedAttrs[attrName] = column["name"]
            usedTypes.add(typeName)
            columnLines.append(line)

        imports = ["Column", *sorted(usedTypes)]
        if any("server_default=text(" in line for line in columnLines):
            imports.append("text")
        if any("onupdate=func.now()" in line for line in columnLines):
            imports.append("func")

        importNames = sorted(imports)
        importLine = f"from sqlalchemy import {', '.join(importNames)}"

        lines.append("")
        if len(importLine) <= 79:
            lines.append(importLine)
        else:
            lines.append("from sqlalchemy import (")
            lines.extend(f"    {name}," for name in importNames)
            lines.append(")")

        lines.extend(
            [
                f"from {self.baseImport} import Base",
                "",
                "",
                f"class {className}(Base):",
                f'    """{tableName} 表"""',
                "",
                f'    __tablename__ = "{tableName}"',
                "",
                *columnLines,
                "",
            ]
        )
        return className, "\n".join(lines)

if __name__ == "__main__":
    """项目接入点：只有这里包含本项目的具体配置，移植时只改这里。"""
    projectDir = Path(__file__).resolve().parent.parent
    if str(projectDir) not in sys.path:
        sys.path.insert(0, str(projectDir))
    from config.MysqlConfig import mysqlManager
    generator = MysqlModelsGeneratorUtil(
        databaseUrl=mysqlManager.DATABASE_URL,
        outputDir=projectDir / "model",
        baseImport="model.Base",
        baseFile=projectDir / "model" / "Base.py",
    )
    sys.exit(generator.generate())
