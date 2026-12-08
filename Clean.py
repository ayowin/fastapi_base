import os
import shutil
from pathlib import Path

# 项目清理脚本

def cleanProject():
    """
    删除项目中的所有 __pycache__ 目录和根目录下的 logs 目录
    """
    projectRoot = Path(__file__).parent
    print(f"开始清理项目目录: {projectRoot}")

    # 删除所有 __pycache__ 目录
    pycacheCount = 0
    for pycacheDir in projectRoot.rglob("__pycache__"):
        if pycacheDir.is_dir():
            try:
                shutil.rmtree(pycacheDir)
                print(f"已删除 __pycache__ 目录: {pycacheDir}")
                pycacheCount += 1
            except Exception as e:
                print(f"删除 {pycacheDir} 时出错: {e}")

    # 删除根目录下的 logs 目录
    logsDir = projectRoot / "logs"
    if logsDir.is_dir():
        try:
            shutil.rmtree(logsDir)
            print(f"已删除 logs 目录: {logsDir}")
        except Exception as e:
            print(f"删除 {logsDir} 时出错: {e}")

    print(f"\n清理完成!")
    print(f"删除了 {pycacheCount} 个 __pycache__ 目录")
    if logsDir.is_dir():
        print("logs 目录不存在或已被删除")
    else:
        print("已删除 logs 目录")


if __name__ == "__main__":
    cleanProject()
