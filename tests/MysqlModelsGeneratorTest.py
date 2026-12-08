"""MysqlModelsGeneratorUtil 的端到端测试。

执行：
    python tests/MysqlModelsGeneratorTest.py

流程：
    1. 建测试库 generator_test，建表并写入种子数据
    2. 调用生成器把模型生成到临时目录
    3. 用生成的模型验证类型映射、增删改查、批量操作、约束、事务等
    4. 清理测试库与临时文件，打印测试汇总

覆盖的 MySQL 类型：
    整数族（含 unsigned）、decimal/numeric、float/double/real、bit、bool、year、
    char/varchar、tinytext/text/mediumtext/longtext、
    binary/varbinary、tinyblob/blob/mediumblob/longblob、
    enum、set、date/time/datetime/timestamp、json

整个测试不会写入项目的 model/ 目录，也不影响 fastapi_base 库。
"""

import importlib
import shutil
import socket
import sys
import tempfile
import time
from contextlib import redirect_stdout
from datetime import date, datetime
from datetime import time as timeOnly
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import pymysql  # noqa: E402
from sqlalchemy import create_engine, func  # noqa: E402
from sqlalchemy.dialects import mysql  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from config.MysqlConfig import mysqlManager  # noqa: E402
from util.MysqlModelsGeneratorUtil import MysqlModelsGeneratorUtil  # noqa: E402

TEST_DB = "generator_test"
MODEL_MODULES = [
    "UserAccount",
    "OrderRecord",
    "OrderItem",
    "SysConfig",
    "EventSchedule",
    "AuditLog",
    "TypeMatrix",
]

SCHEMA_SQL = """
CREATE DATABASE IF NOT EXISTS `generator_test`
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE `generator_test`;

DROP TABLE IF EXISTS `order_item`;
DROP TABLE IF EXISTS `order_record`;
DROP TABLE IF EXISTS `user_account`;
DROP TABLE IF EXISTS `sys_config`;
DROP TABLE IF EXISTS `event_schedule`;
DROP TABLE IF EXISTS `audit_log`;
DROP TABLE IF EXISTS `type_matrix`;

CREATE TABLE `user_account` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `user_name` varchar(50) NOT NULL COMMENT '登录名',
  `password` char(64) NOT NULL,
  `email` varchar(128) DEFAULT NULL,
  `age` tinyint NOT NULL DEFAULT 0,
  `balance` decimal(12,2) NOT NULL DEFAULT 0.00,
  `score` float DEFAULT NULL,
  `ratio` double DEFAULT NULL,
  `profile` text,
  `bio` mediumtext,
  `avatar` blob,
  `raw_data` varbinary(255) DEFAULT NULL,
  `is_active` boolean NOT NULL DEFAULT 1,
  `birthday` date DEFAULT NULL,
  `wake_up` time DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_account_user_name` (`user_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `order_record` (
  `order_no` varchar(32) NOT NULL,
  `line_no` int NOT NULL,
  `payload` json DEFAULT NULL,
  `amount` decimal(10,2) NOT NULL DEFAULT 0.00,
  `remark` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`order_no`, `line_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `sys_config` (
  `config_key` varchar(64) NOT NULL,
  `config_value` text NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`config_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `event_schedule` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `title` varchar(100) NOT NULL,
  `start_date` date NOT NULL,
  `start_time` time NOT NULL,
  `start_at` datetime NOT NULL,
  `duration_seconds` int NOT NULL DEFAULT 0,
  `enabled` tinyint(1) NOT NULL DEFAULT 1,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `audit_log` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `operator` varchar(50) DEFAULT NULL,
  `action` varchar(100) NOT NULL,
  `detail` longtext,
  `ip_address` varchar(45) DEFAULT NULL,
  `happened_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `order_item` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_no` varchar(32) NOT NULL,
  `line_no` int NOT NULL,
  `quantity` int NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`),
  KEY `idx_order_item_order` (`order_no`, `line_no`),
  CONSTRAINT `fk_order_item_order` FOREIGN KEY (`order_no`, `line_no`)
    REFERENCES `order_record` (`order_no`, `line_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 覆盖全部受支持的 MySQL 类型
CREATE TABLE `type_matrix` (
  `id` int NOT NULL AUTO_INCREMENT,
  `c_tinyint` tinyint DEFAULT NULL,
  `c_smallint` smallint DEFAULT NULL,
  `c_mediumint` mediumint DEFAULT NULL,
  `c_int` int DEFAULT NULL,
  `c_bigint` bigint DEFAULT NULL,
  `c_utinyint` tinyint unsigned DEFAULT NULL,
  `c_usmallint` smallint unsigned DEFAULT NULL,
  `c_umediumint` mediumint unsigned DEFAULT NULL,
  `c_uint` int unsigned DEFAULT NULL,
  `c_ubigint` bigint unsigned DEFAULT NULL,
  `c_decimal` decimal(18,4) DEFAULT NULL,
  `c_numeric` numeric(10,2) DEFAULT NULL,
  `c_float` float DEFAULT NULL,
  `c_double` double DEFAULT NULL,
  `c_real` real DEFAULT NULL,
  `c_bit` bit(8) DEFAULT NULL,
  `c_bool` boolean DEFAULT NULL,
  `c_year` year DEFAULT NULL,
  `c_char` char(10) DEFAULT NULL,
  `c_varchar` varchar(100) DEFAULT NULL,
  `c_tinytext` tinytext,
  `c_text` text,
  `c_mediumtext` mediumtext,
  `c_longtext` longtext,
  `c_binary` binary(8) DEFAULT NULL,
  `c_varbinary` varbinary(64) DEFAULT NULL,
  `c_tinyblob` tinyblob,
  `c_blob` blob,
  `c_mediumblob` mediumblob,
  `c_longblob` longblob,
  `c_enum` enum('alpha','beta','gamma') DEFAULT NULL,
  `c_set` set('read','write','delete') DEFAULT NULL,
  `c_date` date DEFAULT NULL,
  `c_time` time DEFAULT NULL,
  `c_datetime` datetime DEFAULT NULL,
  `c_timestamp` timestamp NULL DEFAULT CURRENT_TIMESTAMP
    ON UPDATE CURRENT_TIMESTAMP,
  `c_json` json DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `user_account`
  (`user_name`, `password`, `email`, `age`, `balance`, `score`, `ratio`,
   `profile`, `bio`, `avatar`, `raw_data`, `is_active`, `birthday`, `wake_up`)
VALUES
  ('alice', REPEAT('a', 64), 'alice@example.com', 18, 1234.56, 1.5, 2.5,
   'profile-a', 'bio-a', X'00FF', X'01', 1, '2000-01-02', '09:30:00'),
  ('bob', REPEAT('b', 64), NULL, 30, 0.00, NULL, NULL,
   NULL, NULL, NULL, NULL, 0, NULL, NULL),
  ('carol', REPEAT('c', 64), 'carol@example.com', 25, 500.00, 2.0, 3.0,
   'profile-c', 'bio-c', NULL, NULL, 1, '1999-05-06', '18:00:00'),
  ('dave', REPEAT('d', 64), 'dave@example.com', 40, 9999.99, NULL, 4.5,
   'profile-d', NULL, X'ABCD', X'02', 1, '1985-12-31', '23:59:59'),
  ('eve', REPEAT('e', 64), NULL, 17, 10.10, 0.5, NULL,
   NULL, 'bio-e', NULL, NULL, 0, NULL, NULL);

INSERT INTO `order_record` (`order_no`, `line_no`, `payload`, `amount`, `remark`)
VALUES
  ('SO-1001', 1, '{"sku": "A", "qty": 2}', 9.99, 'first line'),
  ('SO-1001', 2, NULL, 0.00, NULL),
  ('SO-1002', 1, '{"sku": "B", "qty": 1, "tags": ["x", "y"]}', 19.90, 'second order'),
  ('SO-1002', 2, '{"sku": "C", "qty": 3}', 5.55, NULL);

INSERT INTO `order_item` (`order_no`, `line_no`, `quantity`)
VALUES
  ('SO-1001', 1, 3),
  ('SO-1001', 2, 1),
  ('SO-1002', 1, 2),
  ('SO-1002', 2, 4);

INSERT INTO `sys_config` (`config_key`, `config_value`, `description`)
VALUES
  ('site.name', 'FastAPI Base', '站点名称'),
  ('site.pageSize', '20', '默认分页大小'),
  ('site.theme', 'light', '主题'),
  ('site.lang', 'zh-CN', '语言');

INSERT INTO `event_schedule`
  (`title`, `start_date`, `start_time`, `start_at`, `duration_seconds`, `enabled`)
VALUES
  ('每日备份', '2026-01-01', '02:00:00', '2026-01-01 02:00:00', 3600, 1),
  ('周报', '2026-01-05', '09:00:00', '2026-01-05 09:00:00', 1800, 0),
  ('月度结算', '2026-02-01', '00:30:00', '2026-02-01 00:30:00', 600, 1);

INSERT INTO `audit_log` (`operator`, `action`, `detail`, `ip_address`)
VALUES
  ('alice', 'login', '用户登录', '127.0.0.1'),
  ('bob', 'export', NULL, NULL),
  ('carol', 'update', '修改配置', '192.168.1.10');
"""


def portOpen(host, port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def testDatabaseUrl():
    return (
        f"mysql+pymysql://{mysqlManager.DB_USER}:{mysqlManager.DB_PASSWORD}"
        f"@{mysqlManager.DB_HOST}:{mysqlManager.DB_PORT}/{TEST_DB}?charset=utf8mb4"
    )


def createDatabase():
    connection = pymysql.connect(
        host=mysqlManager.DB_HOST,
        port=int(mysqlManager.DB_PORT),
        user=mysqlManager.DB_USER,
        password=mysqlManager.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{TEST_DB}`")
            for statement in SCHEMA_SQL.split(";"):
                chunk = statement.strip()
                if chunk:
                    cursor.execute(chunk)
    finally:
        connection.close()


def dropDatabase():
    connection = pymysql.connect(
        host=mysqlManager.DB_HOST,
        port=int(mysqlManager.DB_PORT),
        user=mysqlManager.DB_USER,
        password=mysqlManager.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{TEST_DB}`")
    finally:
        connection.close()


class TestRunner:
    def __init__(self):
        self.results = []

    def check(self, name, func):
        try:
            func()
        except Exception as exc:
            self.results.append((name, False, f"{type(exc).__name__}: {exc}"))
        else:
            self.results.append((name, True, ""))

    def report(self, elapsed):
        passed = sum(1 for _, ok, _ in self.results if ok)
        failed = len(self.results) - passed
        print()
        for name, ok, detail in self.results:
            status = "PASS" if ok else "FAIL"
            suffix = f" | {detail}" if detail else ""
            print(f"[{status}] {name}{suffix}")
        print()
        print(f"共 {len(self.results)} 项，通过 {passed}，失败 {failed}，耗时 {elapsed:.2f}s")
        return failed == 0


def main():
    runner = TestRunner()
    started = time.perf_counter()
    engine = None
    session = None
    models = {}
    importedNames = []

    if not portOpen(mysqlManager.DB_HOST, int(mysqlManager.DB_PORT)):
        print("MySQL 未启动，无法执行测试")
        return 1

    outputDir = Path(tempfile.mkdtemp(prefix="modelsGen_"))

    try:
        createDatabase()
        shutil.copy(BASE_DIR / "model" / "Base.py", outputDir / "Base.py")

        generator = MysqlModelsGeneratorUtil(
            databaseUrl=testDatabaseUrl(),
            outputDir=outputDir,
            baseImport="Base",
            baseFile=outputDir / "Base.py",
        )
        with patch("builtins.input", return_value="y"), redirect_stdout(StringIO()):
            exitCode = generator.generate()

        sys.path.insert(0, str(outputDir))
        for moduleName in MODEL_MODULES:
            models[moduleName] = importlib.import_module(moduleName)
            importedNames.append(moduleName)
        importedNames.append("Base")

        engine = create_engine(testDatabaseUrl())
        session = sessionmaker(bind=engine)()

        UserAccount = models["UserAccount"].UserAccount
        OrderRecord = models["OrderRecord"].OrderRecord
        OrderItem = models["OrderItem"].OrderItem
        SysConfig = models["SysConfig"].SysConfig
        EventSchedule = models["EventSchedule"].EventSchedule
        AuditLog = models["AuditLog"].AuditLog
        TypeMatrix = models["TypeMatrix"].TypeMatrix

        def checkNumericMapping():
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.TINYINT()
            ) == ("Integer", "Integer")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.SMALLINT()
            ) == ("SmallInteger", "SmallInteger")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.MEDIUMINT()
            ) == ("Integer", "Integer")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.INTEGER()
            ) == ("Integer", "Integer")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.BIGINT()
            ) == ("BigInteger", "BigInteger")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.DECIMAL(10, 2)
            ) == ("Numeric(10, 2)", "Numeric")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.NUMERIC(8, 3)
            ) == ("Numeric(8, 3)", "Numeric")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.FLOAT()
            ) == ("Float", "Float")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.DOUBLE()
            ) == ("Float", "Float")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.REAL()
            ) == ("Float", "Float")

        def checkStringMapping():
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.CHAR(10)
            ) == ("String(10)", "String")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.VARCHAR(100)
            ) == ("String(100)", "String")
            for columnType in (
                mysql.TINYTEXT(),
                mysql.TEXT(),
                mysql.MEDIUMTEXT(),
                mysql.LONGTEXT(),
            ):
                assert MysqlModelsGeneratorUtil._renderColumnType(
                    columnType
                ) == ("Text", "Text")

        def checkBinaryMapping():
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.BINARY(8)
            ) == ("LargeBinary", "LargeBinary")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.VARBINARY(64)
            ) == ("LargeBinary", "LargeBinary")
            for columnType in (
                mysql.TINYBLOB(),
                mysql.BLOB(),
                mysql.MEDIUMBLOB(),
                mysql.LONGBLOB(),
            ):
                assert MysqlModelsGeneratorUtil._renderColumnType(
                    columnType
                ) == ("LargeBinary", "LargeBinary")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.BIT()
            ) == ("LargeBinary", "LargeBinary")

        def checkTemporalMapping():
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.DATE()
            ) == ("Date", "Date")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.TIME()
            ) == ("Time", "Time")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.DATETIME()
            ) == ("DateTime", "DateTime")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.TIMESTAMP()
            ) == ("DateTime", "DateTime")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.JSON()
            ) == ("JSON", "JSON")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.YEAR()
            ) == ("Integer", "Integer")

        def checkSpecialMapping():
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.ENUM("a", "b")
            ) == ("Enum('a', 'b')", "Enum")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.SET("read", "write")
            ) == ("Text", "Text")
            assert MysqlModelsGeneratorUtil._renderColumnType(
                mysql.BOOLEAN()
            ) == ("Boolean", "Boolean")

        def checkNaming():
            assert MysqlModelsGeneratorUtil._tableToClassName("order_item") == "OrderItem"
            assert MysqlModelsGeneratorUtil._tableToClassName("type_matrix") == "TypeMatrix"
            assert MysqlModelsGeneratorUtil._columnToAttrName("created_at") == "createdAt"
            assert MysqlModelsGeneratorUtil._columnToAttrName("c_ubigint") == "cUbigint"
            try:
                MysqlModelsGeneratorUtil._columnToAttrName("metadata")
            except ValueError:
                pass
            else:
                raise AssertionError("metadata 应该被拒绝")

        def checkGeneration():
            assert exitCode == 0, f"生成器返回 {exitCode}"
            names = {path.name for path in outputDir.glob("*.py")} - {"Base.py"}
            expected = {f"{name}.py" for name in MODEL_MODULES}
            assert names == expected, names

        def checkGeneratedTypes():
            matrix = (outputDir / "TypeMatrix.py").read_text(encoding="utf-8")
            assert "cEnum = Column(\"c_enum\", Enum('alpha', 'beta', 'gamma'))" in matrix
            assert 'cSet = Column("c_set", Text)' in matrix
            assert 'cBit = Column("c_bit", LargeBinary)' in matrix
            assert 'cYear = Column("c_year", Integer)' in matrix
            assert 'cTinyblob = Column("c_tinyblob", LargeBinary)' in matrix

            userAccount = (outputDir / "UserAccount.py").read_text(encoding="utf-8")
            assert "from Base import Base" in userAccount
            assert "score = Column(Float)" in userAccount
            assert "bio = Column(Text)" in userAccount
            assert "onupdate=func.now()" in userAccount

            orderRecord = (outputDir / "OrderRecord.py").read_text(encoding="utf-8")
            assert orderRecord.count("primary_key=True") == 2
            assert "autoincrement=True" not in orderRecord

        def checkCompile():
            for path in outputDir.glob("*.py"):
                compile(path.read_text(encoding="utf-8"), str(path), "exec")

        def checkSeedData():
            assert session.query(UserAccount).count() == 5
            assert session.query(OrderRecord).count() == 4
            assert session.query(SysConfig).count() == 4
            config = session.get(SysConfig, "site.name")
            assert config.configValue == "FastAPI Base"
            order = session.get(OrderRecord, ("SO-1001", 1))
            assert order.payload == {"sku": "A", "qty": 2}

        def checkQueries():
            names = [
                user.userName
                for user in session.query(UserAccount)
                .order_by(UserAccount.id)
                .limit(2)
                .offset(1)
                .all()
            ]
            assert names == ["bob", "carol"], names

            adults = session.query(UserAccount).filter(UserAccount.age >= 30).count()
            assert adults == 2, adults

            total = session.query(func.sum(UserAccount.balance)).scalar()
            assert total == Decimal("11744.65"), total

            average = session.query(func.avg(UserAccount.age)).scalar()
            assert 20 < float(average) < 30, average

        def checkBulkInsertAndUpdate():
            session.add_all(
                [
                    UserAccount(userName=f"bulk_{index}", password="x" * 64)
                    for index in range(3)
                ]
            )
            session.commit()
            assert session.query(UserAccount).count() == 8

            updated = (
                session.query(UserAccount)
                .filter(UserAccount.userName.like("bulk_%"))
                .update({UserAccount.age: 99}, synchronize_session=False)
            )
            session.commit()
            assert updated == 3
            assert session.query(UserAccount).filter(UserAccount.age == 99).count() == 3

        def checkBulkDelete():
            deleted = (
                session.query(UserAccount)
                .filter(UserAccount.userName.like("bulk_%"))
                .delete(synchronize_session=False)
            )
            session.commit()
            assert deleted == 3
            assert session.query(UserAccount).count() == 5

        def checkTypeMatrixInsert():
            row = TypeMatrix(
                cTinyint=127,
                cSmallint=32767,
                cMediumint=8388607,
                cInt=2147483647,
                cBigint=9223372036854775807,
                cUtinyint=255,
                cUsmallint=65535,
                cUmediumint=16777215,
                cUint=4294967295,
                cUbigint=18446744073709551615,
                cDecimal=Decimal("12345678901234.5678"),
                cNumeric=Decimal("12345678.90"),
                cFloat=1.5,
                cDouble=2.25,
                cReal=3.125,
                cBit=b"\xa5",
                cBool=1,
                cYear=2026,
                cChar="char",
                cVarchar="varchar 中文 😀",
                cTinytext="tiny",
                cText="text 中文",
                cMediumtext="medium 😀",
                cLongtext="long " * 10,
                cBinary=b"ABCDEFGH",
                cVarbinary=b"\x00\x01\x02",
                cTinyblob=b"tb",
                cBlob=b"blob",
                cMediumblob=b"mb",
                cLongblob=b"lb",
                cEnum="beta",
                cSet="read,write",
                cDate=date(2026, 1, 2),
                cTime=timeOnly(12, 34, 56),
                cDatetime=datetime(2026, 1, 2, 12, 34, 56),
                cJson={"a": [1, 2], "b": {"c": True}, "中文": "值"},
            )
            session.add(row)
            session.commit()
            session.refresh(row)

            assert row.id is not None
            assert row.cTinyint == 127
            assert row.cSmallint == 32767
            assert row.cMediumint == 8388607
            assert row.cInt == 2147483647
            assert row.cBigint == 9223372036854775807
            assert row.cUtinyint == 255
            assert row.cUsmallint == 65535
            assert row.cUmediumint == 16777215
            assert row.cUint == 4294967295
            assert row.cUbigint == 18446744073709551615
            assert row.cDecimal == Decimal("12345678901234.5678")
            assert row.cNumeric == Decimal("12345678.90")
            assert abs(row.cFloat - 1.5) < 1e-6
            assert abs(row.cDouble - 2.25) < 1e-6
            assert abs(row.cReal - 3.125) < 1e-6
            assert row.cBit == b"\xa5"
            assert row.cBool == 1
            assert row.cYear == 2026
            assert row.cChar == "char"
            assert row.cVarchar == "varchar 中文 😀"
            assert row.cTinytext == "tiny"
            assert row.cText == "text 中文"
            assert row.cMediumtext == "medium 😀"
            assert row.cLongtext == "long " * 10
            assert row.cBinary == b"ABCDEFGH"
            assert row.cVarbinary == b"\x00\x01\x02"
            assert row.cTinyblob == b"tb"
            assert row.cBlob == b"blob"
            assert row.cMediumblob == b"mb"
            assert row.cLongblob == b"lb"
            assert row.cEnum == "beta"
            assert row.cSet == "read,write"
            assert row.cDate == date(2026, 1, 2)
            assert row.cTime == timeOnly(12, 34, 56)
            assert row.cDatetime == datetime(2026, 1, 2, 12, 34, 56)
            assert row.cTimestamp is not None
            assert row.cJson == {"a": [1, 2], "b": {"c": True}, "中文": "值"}

            rowId = row.id
            row.cInt = 42
            row.cVarchar = "updated 😀"
            row.cSet = "delete"
            row.cJson = {"nested": {"value": [1, 2, 3]}}
            session.commit()
            session.refresh(row)
            assert row.cInt == 42
            assert row.cVarchar == "updated 😀"
            assert row.cSet == "delete"
            assert row.cJson == {"nested": {"value": [1, 2, 3]}}

            session.delete(row)
            session.commit()
            assert session.get(TypeMatrix, rowId) is None

        def checkUserAccountCrud():
            row = UserAccount(
                userName="crud_alice",
                password="p" * 64,
                email="crud@example.com",
                age=18,
                balance=Decimal("12.34"),
                score=1.5,
                ratio=2.5,
                profile="profile",
                bio="bio",
                avatar=b"\x00\x01",
                rawData=b"\xff\xfe",
                isActive=1,
                birthday=date(2000, 1, 2),
                wakeUp=timeOnly(9, 30),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            assert row.id is not None
            assert row.createdAt is not None and row.updatedAt is not None
            assert row.balance == Decimal("12.34")
            assert row.avatar == b"\x00\x01"
            assert row.birthday == date(2000, 1, 2)
            assert row.wakeUp == timeOnly(9, 30)

            row.age = 19
            session.commit()
            session.refresh(row)
            assert row.age == 19

            rowId = row.id
            session.delete(row)
            session.commit()
            assert session.get(UserAccount, rowId) is None

        def checkOrderRecordCrud():
            session.add(
                OrderRecord(
                    orderNo="CRUD-SO-1",
                    lineNo=1,
                    payload={"sku": "B", "qty": 5},
                    amount=Decimal("8.88"),
                    remark="test",
                )
            )
            session.commit()
            row = session.get(OrderRecord, ("CRUD-SO-1", 1))
            assert row is not None
            assert row.payload == {"sku": "B", "qty": 5}
            assert row.amount == Decimal("8.88")

            row.remark = "updated"
            session.commit()
            assert session.get(OrderRecord, ("CRUD-SO-1", 1)).remark == "updated"

            session.delete(row)
            session.commit()
            assert session.get(OrderRecord, ("CRUD-SO-1", 1)) is None

        def checkSysConfigCrud():
            session.add(
                SysConfig(configKey="crud.key", configValue="v1", description="test")
            )
            session.commit()
            row = session.get(SysConfig, "crud.key")
            assert row.configValue == "v1"
            row.configValue = "v2"
            session.commit()
            assert session.get(SysConfig, "crud.key").configValue == "v2"
            session.delete(row)
            session.commit()

        def checkDefaults():
            row = EventSchedule(
                title="crud_event",
                startDate=date(2026, 1, 1),
                startTime=timeOnly(10, 0),
                startAt=datetime(2026, 1, 1, 10, 0),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            assert row.durationSeconds == 0
            assert row.enabled == 1
            assert row.createdAt is not None
            session.delete(row)
            session.commit()

        def checkOnUpdate():
            row = AuditLog(operator="crud", action="create")
            session.add(row)
            session.commit()
            session.refresh(row)
            firstUpdatedAt = row.updatedAt
            assert firstUpdatedAt is not None

            time.sleep(1.1)
            row.action = "update"
            session.commit()
            session.refresh(row)
            assert row.updatedAt > firstUpdatedAt
            session.delete(row)
            session.commit()

        def checkOrderItem():
            session.add(OrderRecord(orderNo="CRUD-SO-2", lineNo=1))
            session.commit()

            item = OrderItem(orderNo="CRUD-SO-2", lineNo=1, quantity=3)
            session.add(item)
            session.commit()
            session.refresh(item)
            assert item.quantity == 3

            session.delete(item)
            session.commit()
            session.query(OrderRecord).filter_by(orderNo="CRUD-SO-2").delete()
            session.commit()

        def checkUniqueViolation():
            countBefore = session.query(UserAccount).count()
            try:
                session.add(UserAccount(userName="alice", password="x" * 64))
                session.commit()
            except IntegrityError:
                session.rollback()
            else:
                raise AssertionError("重复用户名应该被拒绝")
            assert session.query(UserAccount).count() == countBefore

        def checkForeignKeyViolation():
            try:
                session.add(OrderItem(orderNo="NOT-EXIST", lineNo=1, quantity=1))
                session.commit()
            except IntegrityError:
                session.rollback()
            else:
                raise AssertionError("外键不存在的记录应该被拒绝")

        def checkRollback():
            session.add(SysConfig(configKey="crud.rollback", configValue="x"))
            session.flush()
            session.rollback()
            assert session.get(SysConfig, "crud.rollback") is None

        runner.check("类型映射：整数与小数", checkNumericMapping)
        runner.check("类型映射：字符串与文本", checkStringMapping)
        runner.check("类型映射：二进制与 BLOB", checkBinaryMapping)
        runner.check("类型映射：日期时间 / JSON / YEAR", checkTemporalMapping)
        runner.check("类型映射：ENUM / SET / BOOLEAN", checkSpecialMapping)
        runner.check("命名转换与保留名", checkNaming)
        runner.check("生成：成功且文件齐全", checkGeneration)
        runner.check("生成：关键类型表达式", checkGeneratedTypes)
        runner.check("生成：全部可编译", checkCompile)
        runner.check("读取：种子数据", checkSeedData)
        runner.check("读取：排序 / 分页 / 条件 / 聚合", checkQueries)
        runner.check("写入：批量插入与批量更新", checkBulkInsertAndUpdate)
        runner.check("删除：批量删除", checkBulkDelete)
        runner.check("类型矩阵：写入并读回全部类型", checkTypeMatrixInsert)
        runner.check("增删改查：UserAccount 全类型", checkUserAccountCrud)
        runner.check("增删改查：OrderRecord 复合主键", checkOrderRecordCrud)
        runner.check("增删改查：SysConfig 字符串主键", checkSysConfigCrud)
        runner.check("默认值：EventSchedule", checkDefaults)
        runner.check("ON UPDATE：AuditLog", checkOnUpdate)
        runner.check("外键：OrderItem 正常插入", checkOrderItem)
        runner.check("约束：唯一索引冲突", checkUniqueViolation)
        runner.check("约束：外键冲突", checkForeignKeyViolation)
        runner.check("事务回滚", checkRollback)

        elapsed = time.perf_counter() - started
        return 0 if runner.report(elapsed) else 1
    finally:
        if session is not None:
            session.close()
        if engine is not None:
            engine.dispose()
        dropDatabase()
        shutil.rmtree(outputDir, ignore_errors=True)
        for name in importedNames:
            sys.modules.pop(name, None)
        if str(outputDir) in sys.path:
            sys.path.remove(str(outputDir))


if __name__ == "__main__":
    sys.exit(main())
