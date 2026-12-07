"""登录 / 退出登录的命令行工具，替代 Postman 做手动验证。

用法：
    python tests/LoginLogoutTest.py --login
    python tests/LoginLogoutTest.py --logout <token>
    python tests/LoginLogoutTest.py --login -u root -p 123456
    python tests/LoginLogoutTest.py --login --base-url http://127.0.0.1:8000
    python tests/LoginLogoutTest.py --logout <token> --base-url http://127.0.0.1:8000

可选参数：
    -u / --username   登录用户名，默认 root
    -p / --password   登录密码，默认 123456
    --base-url        服务地址，默认 http://127.0.0.1:8000，--login 与 --logout 通用，
                      可指向远程服务（token 需来自同一服务）

说明：
    - 需要先启动服务（python main.py 或 uvicorn main:app）；
    - --login 成功时最后一行为 token，可直接这样取：
      TOKEN=$(python tests/LoginLogoutTest.py --login | tail -n 1)
    - 退出码：0 成功，1 失败。
"""

import argparse
import sys

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 10


def parse_args():
    parser = argparse.ArgumentParser(
        description="登录 / 退出登录的命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--login", action="store_true", help="登录并打印 token")
    action.add_argument("--logout", metavar="TOKEN", help="用指定 token 退出登录")

    parser.add_argument("-u", "--username", default="root", help="登录用户名，默认 root")
    parser.add_argument("-p", "--password", default="123456", help="登录密码，默认 123456")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"服务地址，--login 与 --logout 通用，默认 {DEFAULT_BASE_URL}")
    return parser.parse_args()


def request_json(url, **kwargs):
    """发请求并尽量解析 JSON；返回 (response, data)。"""
    resp = httpx.post(url, timeout=TIMEOUT, **kwargs)
    try:
        return resp, resp.json()
    except ValueError:
        return resp, {"success": False, "message": resp.text[:200]}


def do_login(args):
    url = f"{args.base_url.rstrip('/')}/user/login"
    try:
        resp, data = request_json(url, json={"username": args.username, "password": args.password})
    except httpx.HTTPError as exc:
        print(f"请求失败: {exc}", file=sys.stderr)
        print(f"请确认服务已在 {args.base_url} 启动，或用 --base-url 指定地址", file=sys.stderr)
        return 1

    if resp.status_code == 200 and data.get("success"):
        print("登录成功")
        print(data["token"])
        return 0

    print(f"登录失败: {data.get('message', resp.text)}")
    return 1


def do_logout(args):
    url = f"{args.base_url.rstrip('/')}/user/logout"
    try:
        resp, data = request_json(url, headers={"token": args.logout})
    except httpx.HTTPError as exc:
        print(f"请求失败: {exc}", file=sys.stderr)
        print(f"请确认服务已在 {args.base_url} 启动，或用 --base-url 指定地址", file=sys.stderr)
        return 1

    if resp.status_code == 200 and data.get("success"):
        print("退出登录成功")
        return 0

    print(f"退出登录失败: {data.get('message', resp.text)}")
    return 1


def main():
    args = parse_args()
    return do_login(args) if args.login else do_logout(args)


if __name__ == "__main__":
    sys.exit(main())
