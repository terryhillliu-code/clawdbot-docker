#!/usr/bin/env python3
"""
钉钉机器人推送 skill
"""

import json
import time
import hmac
import hashlib
import base64
import urllib.parse
import sys
import os
import http.client

# ============ 改成你自己的实际值 ============
WEBHOOK_URL = os.environ.get(
    "DINGTALK_WEBHOOK",
    "https://oapi.dingtalk.com/robot/send?access_token=6a671d42464224cfe0b40a2183ea94fd433274e5054d1aa1db84490012d1a772"
)
SECRET = os.environ.get(
    "DINGTALK_SECRET",
    "SECa28c2e8ed7cb542316e19155dc8183012ad73a9b123061f4a378eb043b044e00"
)
# ==========================================


def _send(payload: dict) -> dict:
    """用 http.client 发送，避免 urllib 的 ASCII 编码问题"""

    # 签名
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{SECRET}"
    hmac_code = hmac.new(
        SECRET.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod=hashlib.sha256
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code).decode("utf-8"))

    # 解析 webhook url
    parsed = urllib.parse.urlparse(WEBHOOK_URL)
    path_with_query = f"{parsed.path}?{parsed.query}&timestamp={timestamp}&sign={sign}"

    # 发送
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    conn = http.client.HTTPSConnection(parsed.hostname, timeout=15)
    conn.request(
        "POST",
        path_with_query,
        body=body,
        headers={"Content-Type": "application/json; charset=utf-8"}
    )
    resp = conn.getresponse()
    result = json.loads(resp.read().decode("utf-8"))
    conn.close()

    return result


def send_text(content: str) -> dict:
    return _send({
        "msgtype": "text",
        "text": {"content": content}
    })


def send_markdown(title: str, text: str) -> dict:
    return _send({
        "msgtype": "markdown",
        "markdown": {"title": title, "text": text}
    })


def main():
    if len(sys.argv) < 3:
        print(json.dumps({
            "error": "参数不足",
            "usage": [
                'dingtalk.py text "消息内容"',
                'dingtalk.py markdown "标题" "Markdown正文"',
            ]
        }, ensure_ascii=False))
        sys.exit(1)

    msg_type = sys.argv[1]

    if msg_type == "text":
        result = send_text(sys.argv[2])

    elif msg_type == "markdown":
        if len(sys.argv) < 4:
            print(json.dumps({"error": "markdown 需要: 标题 正文"}, ensure_ascii=False))
            sys.exit(1)
        title = sys.argv[2]
        text = sys.argv[3].replace("\\n", "\n")
        result = send_markdown(title, text)

    else:
        print(json.dumps({"error": f"不支持: {msg_type}，用 text 或 markdown"}, ensure_ascii=False))
        sys.exit(1)

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
