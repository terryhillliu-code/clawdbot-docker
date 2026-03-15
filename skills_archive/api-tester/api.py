#!/usr/bin/env python3
"""API测试工具"""
import argparse
import json
import sys
import time
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

CONFIG_FILE = Path.home() / ".api-tester.json"

def load_config():
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text())
    return {"apis": {}}

def save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))

def make_request(method, url, data=None, headers=None):
    """发送HTTP请求"""
    hdrs = {"Content-Type": "application/json", "User-Agent": "api-tester/1.0"}
    if headers:
        hdrs.update(headers)
    
    body = None
    if data:
        body = json.dumps(data).encode() if isinstance(data, dict) else data.encode()
    
    req = Request(url, data=body, headers=hdrs, method=method.upper())
    
    start = time.time()
    try:
        with urlopen(req, timeout=30) as resp:
            elapsed = time.time() - start
            content = resp.read().decode()
            return {
                "status": resp.status,
                "headers": dict(resp.headers),
                "body": content,
                "elapsed": elapsed,
                "success": True
            }
    except HTTPError as e:
        elapsed = time.time() - start
        return {
            "status": e.code,
            "headers": dict(e.headers) if e.headers else {},
            "body": e.read().decode() if e.fp else "",
            "elapsed": elapsed,
            "success": False,
            "error": str(e)
        }
    except URLError as e:
        return {"success": False, "error": str(e.reason), "elapsed": time.time() - start}
    except Exception as e:
        return {"success": False, "error": str(e), "elapsed": time.time() - start}

def print_response(resp, verbose=False):
    """打印响应"""
    status = resp.get("status", "N/A")
    elapsed = resp.get("elapsed", 0)
    icon = "✅" if resp.get("success") else "❌"
    
    print(f"{icon} {status} ({elapsed*1000:.0f}ms)")
    
    if resp.get("error"):
        print(f"   Error: {resp['error']}")
        return
    
    if verbose and resp.get("headers"):
        print("   Headers:")
        for k, v in list(resp["headers"].items())[:5]:
            print(f"     {k}: {v}")
    
    body = resp.get("body", "")
    try:
        data = json.loads(body)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    except:
        if len(body) > 500:
            print(body[:500] + "...")
        else:
            print(body)

def cmd_request(args, method):
    """通用请求"""
    headers = {}
    if args.headers:
        headers = json.loads(args.headers)
    if args.token:
        headers["Authorization"] = f"Bearer {args.token}"
    
    data = None
    if hasattr(args, "data") and args.data:
        data = json.loads(args.data)
    
    print(f"🔌 {method.upper()} {args.url}")
    resp = make_request(method, args.url, data, headers)
    print_response(resp, args.verbose)

def cmd_get(args):
    cmd_request(args, "GET")

def cmd_post(args):
    cmd_request(args, "POST")

def cmd_put(args):
    cmd_request(args, "PUT")

def cmd_delete(args):
    cmd_request(args, "DELETE")

def cmd_test(args):
    """运行测试套件"""
    import yaml
    suite_path = Path(args.suite)
    if not suite_path.exists():
        print(f"❌ 文件不存在: {args.suite}")
        return
    
    with open(suite_path) as f:
        suite = yaml.safe_load(f)
    
    tests = suite.get("tests", [])
    base_url = suite.get("base_url", "")
    default_headers = suite.get("headers", {})
    
    passed = 0
    failed = 0
    
    print(f"🧪 运行测试套件: {suite_path.name}")
    print(f"   {len(tests)} 个测试")
    print()
    
    for i, test in enumerate(tests, 1):
        name = test.get("name", f"Test {i}")
        method = test.get("method", "GET")
        url = base_url + test.get("path", test.get("url", ""))
        data = test.get("data")
        headers = {**default_headers, **test.get("headers", {})}
        expect_status = test.get("expect_status", 200)
        expect_contains = test.get("expect_contains", [])
        
        resp = make_request(method, url, data, headers)
        
        status_ok = resp.get("status") == expect_status
        content_ok = all(s in resp.get("body", "") for s in expect_contains)
        
        if status_ok and content_ok:
            print(f"  ✅ {name}")
            passed += 1
        else:
            print(f"  ❌ {name}")
            if not status_ok:
                print(f"     期望状态 {expect_status}, 实际 {resp.get('status')}")
            if not content_ok:
                print(f"     响应不包含期望内容")
            failed += 1
    
    print()
    print(f"📊 结果: {passed} 通过, {failed} 失败")

def cmd_save(args):
    """保存API配置"""
    cfg = load_config()
    cfg["apis"][args.name] = {
        "url": args.url,
        "headers": json.loads(args.headers) if args.headers else {}
    }
    save_config(cfg)
    print(f"✅ 已保存: {args.name}")

def cmd_list(args):
    """列出保存的API"""
    cfg = load_config()
    apis = cfg.get("apis", {})
    if not apis:
        print("📋 没有保存的API")
        return
    print("📋 已保存的API:")
    for name, info in apis.items():
        print(f"  {name}: {info.get('url', 'N/A')}")

def cmd_curl(args):
    """生成curl命令"""
    cmd = f"curl -X GET '{args.url}'"
    if args.headers:
        for k, v in json.loads(args.headers).items():
            cmd += f" -H '{k}: {v}'"
    if args.data:
        cmd += f" -d '{args.data}'"
    print(cmd)

def main():
    parser = argparse.ArgumentParser(description="API测试工具")
    sub = parser.add_subparsers(dest="cmd")
    
    for method in ["get", "post", "put", "delete"]:
        p = sub.add_parser(method)
        p.add_argument("--url", "-u", required=True)
        p.add_argument("--headers", "-H", default="")
        p.add_argument("--token", "-t", default="")
        p.add_argument("--verbose", "-v", action="store_true")
        if method in ["post", "put"]:
            p.add_argument("--data", "-d", default="")
    
    p = sub.add_parser("test")
    p.add_argument("--suite", "-s", required=True)
    
    p = sub.add_parser("save")
    p.add_argument("--name", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--headers", default="")
    
    p = sub.add_parser("list")
    
    p = sub.add_parser("curl")
    p.add_argument("--url", "-u", required=True)
    p.add_argument("--headers", "-H", default="")
    p.add_argument("--data", "-d", default="")
    
    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        return
    
    cmds = {
        "get": cmd_get, "post": cmd_post, "put": cmd_put, "delete": cmd_delete,
        "test": cmd_test, "save": cmd_save, "list": cmd_list, "curl": cmd_curl,
    }
    cmds[args.cmd](args)

if __name__ == "__main__":
    main()
