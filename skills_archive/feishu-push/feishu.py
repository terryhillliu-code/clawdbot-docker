#!/usr/bin/env python3
"""
飞书机器人推送脚本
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
import requests

# 从环境变量读取配置
WEBHOOK_URL = os.environ.get(
    "FEISHU_WEBHOOK",
    "https://open.feishu.cn/open-apis/bot/v2/hook/3d7e1eec-c66f-4181-8e3e-9d9e5f83e936"
)

# 飞书应用配置（用于发送消息到指定聊天）
APP_ID = os.environ.get("FEISHU_APP_ID", "cli_a917bc583a78dbcc")
APP_SECRET = os.environ.get("FEISHU_APP_SECRET", "n65Xj21PgP4DvtmUYE3kedKGZHOZLdb5")
CHAT_ID = os.environ.get("FEISHU_CHAT_ID", "oc_cba5528a321ac0f77de4190390cecf9f")


def get_tenant_access_token():
    """获取飞书应用的 tenant_access_token"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    payload = {
        "app_id": APP_ID,
        "app_secret": APP_SECRET
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        result = resp.json()
        if result.get("code") == 0:
            return result.get("tenant_access_token")
        else:
            print(f"获取 token 失败：{result}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"请求失败：{e}", file=sys.stderr)
        return None


def send_to_chat(content: str, title: str = "") -> dict:
    """使用应用 API 发送消息到指定聊天"""
    token = get_tenant_access_token()
    if not token:
        return {"error": "无法获取飞书 token"}
    
    url = "https://open.feishu.cn/open-apis/im/v1/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # 构建富文本消息
    rich_text = {
        "elements": []
    }
    
    if title:
        rich_text["elements"].append({
            "tag": "text",
            "text": f"{title}\n\n"
        })
    
    # 解析 markdown 风格的文本
    lines = content.split("\n")
    for line in lines:
        if line.startswith("###"):
            rich_text["elements"].append({
                "tag": "text",
                "text": f"\n{line[3:].strip()}\n",
                "text_style": {"bold": True}
            })
        elif line.startswith("##"):
            rich_text["elements"].append({
                "tag": "text",
                "text": f"\n{line[2:].strip()}\n",
                "text_style": {"bold": True, "underline": True}
            })
        elif line.startswith("#"):
            rich_text["elements"].append({
                "tag": "text",
                "text": f"\n{line[1:].strip()}\n",
                "text_style": {"bold": True, "underline": True}
            })
        elif line.startswith("- ") or line.startswith("* "):
            rich_text["elements"].append({
                "tag": "text",
                "text": f"• {line[2:]}\n"
            })
        elif line.startswith("   "):
            rich_text["elements"].append({
                "tag": "text",
                "text": f"  {line.strip()}\n"
            })
        elif line.strip():
            rich_text["elements"].append({
                "tag": "text",
                "text": f"{line}\n"
            })
        else:
            rich_text["elements"].append({
                "tag": "text",
                "text": "\n"
            })
    
    payload = {
        "receive_id": CHAT_ID,
        "msg_type": "text",
        "content": json.dumps({"text": content}, ensure_ascii=False)
    }
    
    params = {"receive_id_type": "chat_id"}
    
    try:
        resp = requests.post(url, headers=headers, params=params, json=payload, timeout=15)
        result = resp.json()
        return result
    except Exception as e:
        return {"error": str(e)}


def send_webhook(content: str, title: str = "") -> dict:
    """使用 webhook 发送文本消息（简单方式）"""
    payload = {
        "msg_type": "text",
        "content": {
            "text": f"{title}\n\n{content}" if title else content
        }
    }
    
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        parsed = urllib.parse.urlparse(WEBHOOK_URL)
        
        conn = http.client.HTTPSConnection(parsed.hostname, timeout=15)
        conn.request(
            "POST",
            parsed.path + ("?" + parsed.query if parsed.query else ""),
            body=body,
            headers={"Content-Type": "application/json; charset=utf-8"}
        )
        resp = conn.getresponse()
        result = json.loads(resp.read().decode("utf-8"))
        conn.close()
        
        return result
    except Exception as e:
        return {"error": str(e)}


def main():
    if len(sys.argv) < 2:
        print(json.dumps({
            "error": "参数不足",
            "usage": [
                'feishu.py "消息内容"',
                'feishu.py --title "标题" "消息内容"',
            ]
        }, ensure_ascii=False))
        sys.exit(1)
    
    title = ""
    content = ""
    
    if sys.argv[1] == "--title":
        if len(sys.argv) < 4:
            print(json.dumps({"error": "需要标题和内容两个参数"}, ensure_ascii=False))
            sys.exit(1)
        title = sys.argv[2]
        content = sys.argv[3]
    else:
        content = sys.argv[1]
    
    # 优先使用应用 API 发送到指定聊天
    result = send_to_chat(content, title)
    
    if result.get("code") == 0 or "error" not in result:
        print(json.dumps({"status": "success", "result": result}, ensure_ascii=False))
    else:
        # fallback 到 webhook
        print(f"应用 API 失败，尝试 webhook: {result}", file=sys.stderr)
        result = send_webhook(content, title)
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
