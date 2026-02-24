#!/usr/bin/env python3
"""
企业微信机器人 - 双向通信
支持发送消息、接收消息、任务分发和异步回复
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
import uuid
from datetime import datetime

# ============ 配置 ============
CORP_ID = os.environ.get("WECOM_CORP_ID", "")
AGENT_ID = os.environ.get("WECOM_AGENT_ID", "")
SECRET = os.environ.get("WECOM_SECRET", "")
TOKEN = os.environ.get("WECOM_TOKEN", "")
ENCODING_AES_KEY = os.environ.get("WECOM_ENCODING_AES_KEY", "")

# API 端点
API_BASE = "https://qyapi.weixin.qq.com/cgi-bin"
GET_TOKEN_URL = f"{API_BASE}/gettoken"
SEND_MESSAGE_URL = f"{API_BASE}/message/send"

# 会话存储（生产环境应使用 Redis/数据库）
SESSIONS_DIR = "/root/downloads/wecom-sessions"


def ensure_dirs():
    """确保目录存在"""
    os.makedirs(SESSIONS_DIR, exist_ok=True)


def get_access_token() -> str:
    """获取访问 Token（带缓存）"""
    token_file = os.path.join(SESSIONS_DIR, "access_token.json")
    
    # 检查缓存
    if os.path.exists(token_file):
        with open(token_file, 'r') as f:
            data = json.load(f)
            # Token 有效期 7200 秒，提前 100 秒刷新
            if time.time() < data.get("expires_at", 0) - 100:
                return data["access_token"]
    
    # 获取新 Token
    url = f"{GET_TOKEN_URL}?corpid={CORP_ID}&corpsecret={SECRET}"
    parsed = urllib.parse.urlparse(url)
    
    conn = http.client.HTTPSConnection(parsed.hostname, timeout=10)
    conn.request("GET", f"{parsed.path}?{parsed.query}")
    resp = conn.getresponse()
    result = json.loads(resp.read().decode("utf-8"))
    conn.close()
    
    if "access_token" not in result:
        raise Exception(f"获取 Token 失败：{result}")
    
    # 缓存 Token
    with open(token_file, 'w') as f:
        json.dump({
            "access_token": result["access_token"],
            "expires_at": time.time() + result.get("expires_in", 7200)
        }, f)
    
    return result["access_token"]


def send_text(user_id: str, content: str, agent_id: str = None) -> dict:
    """发送文本消息"""
    token = get_access_token()
    
    payload = {
        "touser": user_id,
        "msgtype": "text",
        "agentid": int(agent_id or AGENT_ID),
        "text": {
            "content": content
        },
        "safe": 0
    }
    
    url = f"{SEND_MESSAGE_URL}?access_token={token}"
    parsed = urllib.parse.urlparse(url)
    
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    
    conn = http.client.HTTPSConnection(parsed.hostname, timeout=10)
    conn.request(
        "POST",
        f"{parsed.path}?{parsed.query}",
        body=body,
        headers={"Content-Type": "application/json; charset=utf-8"}
    )
    resp = conn.getresponse()
    result = json.loads(resp.read().decode("utf-8"))
    conn.close()
    
    return result


def send_markdown(user_id: str, title: str, content: str, agent_id: str = None) -> dict:
    """发送 Markdown 消息"""
    token = get_access_token()
    
    # 企业微信 Markdown 格式
    markdown_text = f"### {title}\n\n{content}"
    
    payload = {
        "touser": user_id,
        "msgtype": "markdown",
        "agentid": int(agent_id or AGENT_ID),
        "markdown": {
            "content": markdown_text
        }
    }
    
    url = f"{SEND_MESSAGE_URL}?access_token={token}"
    parsed = urllib.parse.urlparse(url)
    
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    
    conn = http.client.HTTPSConnection(parsed.hostname, timeout=10)
    conn.request(
        "POST",
        f"{parsed.path}?{parsed.query}",
        body=body,
        headers={"Content-Type": "application/json; charset=utf-8"}
    )
    resp = conn.getresponse()
    result = json.loads(resp.read().decode("utf-8"))
    conn.close()
    
    return result


def send_taskcard(user_id: str, title: str, description: str, url: str, agent_id: str = None) -> dict:
    """发送任务卡片消息"""
    token = get_access_token()
    
    payload = {
        "touser": user_id,
        "msgtype": "taskcard",
        "agentid": int(agent_id or AGENT_ID),
        "taskcard": {
            "title": title,
            "description": description,
            "url": url,
            "task_id": str(uuid.uuid4()),
            "btn": [
                {
                    "key": "view",
                    "name": "查看详情",
                    "replace_name": "查看",
                    "replace_url": url,
                    "type": "view"
                }
            ]
        }
    }
    
    url = f"{SEND_MESSAGE_URL}?access_token={token}"
    parsed = urllib.parse.urlparse(url)
    
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    
    conn = http.client.HTTPSConnection(parsed.hostname, timeout=10)
    conn.request(
        "POST",
        f"{parsed.path}?{parsed.query}",
        body=body,
        headers={"Content-Type": "application/json; charset=utf-8"}
    )
    resp = conn.getresponse()
    result = json.loads(resp.read().decode("utf-8"))
    conn.close()
    
    return result


def save_session(session_id: str, data: dict):
    """保存会话上下文"""
    ensure_dirs()
    session_file = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    
    data["updated_at"] = datetime.now().isoformat()
    
    with open(session_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_session(session_id: str) -> dict:
    """加载会话上下文"""
    ensure_dirs()
    session_file = os.path.join(SESSIONS_DIR, f"{session_id}.json")
    
    if not os.path.exists(session_file):
        return {}
    
    with open(session_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_session_id(user_id: str) -> str:
    """生成会话 ID"""
    timestamp = int(time.time())
    return f"wecom_{user_id}_{timestamp}"


def dispatch_to_openclaw(user_id: str, query: str, session_id: str = None) -> dict:
    """将用户问题分发到 OpenClaw 任务系统"""
    if not session_id:
        session_id = generate_session_id(user_id)
    
    # 保存会话上下文
    save_session(session_id, {
        "user_id": user_id,
        "query": query,
        "status": "processing",
        "created_at": datetime.now().isoformat()
    })
    
    # 调用 OpenClaw 任务系统（示例：通过 sessions_send）
    # 实际部署时需要集成到 OpenClaw 内部
    task_data = {
        "session_id": session_id,
        "user_id": user_id,
        "query": query,
        "source": "wecom",
        "timestamp": datetime.now().isoformat()
    }
    
    # 保存到任务队列（生产环境应使用 Redis/RabbitMQ）
    ensure_dirs()
    task_file = os.path.join(SESSIONS_DIR, f"task_{session_id}.json")
    with open(task_file, 'w', encoding='utf-8') as f:
        json.dump(task_data, f, ensure_ascii=False, indent=2)
    
    return {
        "status": "dispatched",
        "session_id": session_id,
        "task_file": task_file
    }


def verify_signature(timestamp: str, nonce: str, msg_signature: str) -> bool:
    """验证企业微信签名"""
    if not TOKEN:
        return True  # 未配置 Token 时跳过验证
    
    # 排序参数
    tmp_list = sorted([TOKEN, timestamp, nonce])
    # 拼接字符串
    tmp_str = "".join(tmp_list)
    # SHA1 哈希
    hash_value = hashlib.sha1(tmp_str.encode("utf-8")).hexdigest()
    
    return hash_value == msg_signature


def decrypt_message(encrypted_msg: str) -> str:
    """解密消息（AES）"""
    # TODO: 实现 AES 解密
    # 企业微信使用 AES-256-CBC
    # 需要 WXBizMsgCrypt 库
    return encrypted_msg


def main():
    import argparse
    parser = argparse.ArgumentParser(description="企业微信机器人")
    sub = parser.add_subparsers(dest="command")

    # text - 发送文本消息
    p_text = sub.add_parser("text", help="发送文本消息")
    p_text.add_argument("--user", required=True, help="用户 UserID")
    p_text.add_argument("--content", required=True, help="消息内容")
    p_text.add_argument("--agent", help="AgentID（可选）")

    # markdown - 发送 Markdown 消息
    p_markdown = sub.add_parser("markdown", help="发送 Markdown 消息")
    p_markdown.add_argument("--user", required=True, help="用户 UserID")
    p_markdown.add_argument("--title", required=True, help="消息标题")
    p_markdown.add_argument("--content", required=True, help="Markdown 内容")
    p_markdown.add_argument("--agent", help="AgentID（可选）")

    # taskcard - 发送任务卡片
    p_taskcard = sub.add_parser("taskcard", help="发送任务卡片")
    p_taskcard.add_argument("--user", required=True, help="用户 UserID")
    p_taskcard.add_argument("--title", required=True, help="卡片标题")
    p_taskcard.add_argument("--description", required=True, help="卡片描述")
    p_taskcard.add_argument("--url", required=True, help="点击跳转 URL")
    p_taskcard.add_argument("--agent", help="AgentID（可选）")

    # reply - 异步回复
    p_reply = sub.add_parser("reply", help="异步回复用户")
    p_reply.add_argument("--session", required=True, help="会话 ID")
    p_reply.add_argument("--content", required=True, help="回复内容")
    p_reply.add_argument("--type", choices=["text", "markdown"], default="text")

    # dispatch - 任务分发
    p_dispatch = sub.add_parser("dispatch", help="分发任务到 OpenClaw")
    p_dispatch.add_argument("--user", required=True, help="用户 UserID")
    p_dispatch.add_argument("--query", required=True, help="用户问题")
    p_dispatch.add_argument("--session", help="会话 ID（可选）")

    # context - 会话上下文
    p_context = sub.add_parser("context", help="会话上下文管理")
    p_context.add_argument("--save", action="store_true", help="保存上下文")
    p_context.add_argument("--get", action="store_true", help="获取上下文")
    p_context.add_argument("--session", required=True, help="会话 ID")
    p_context.add_argument("--data", help="上下文数据（JSON）")

    # verify - 验证签名
    p_verify = sub.add_parser("verify", help="验证签名")
    p_verify.add_argument("--timestamp", required=True)
    p_verify.add_argument("--nonce", required=True)
    p_verify.add_argument("--signature", required=True)

    # token - Token 管理
    p_token = sub.add_parser("token", help="Token 管理")
    p_token.add_argument("--check", action="store_true", help="检查 Token")
    p_token.add_argument("--refresh", action="store_true", help="刷新 Token")

    args = parser.parse_args()

    try:
        if args.command == "text":
            result = send_text(args.user, args.content, args.agent)
            print(json.dumps(result, ensure_ascii=False))

        elif args.command == "markdown":
            result = send_markdown(args.user, args.title, args.content, args.agent)
            print(json.dumps(result, ensure_ascii=False))

        elif args.command == "taskcard":
            result = send_taskcard(args.user, args.title, args.description, args.url, args.agent)
            print(json.dumps(result, ensure_ascii=False))

        elif args.command == "reply":
            # 加载会话
            session_data = load_session(args.session)
            user_id = session_data.get("user_id")
            
            if not user_id:
                print(json.dumps({"error": "会话不存在"}, ensure_ascii=False))
                sys.exit(1)
            
            # 发送回复
            if args.type == "text":
                result = send_text(user_id, args.content)
            else:
                result = send_markdown(user_id, "回复", args.content)
            
            # 更新会话状态
            session_data["status"] = "completed"
            session_data["reply"] = args.content
            save_session(args.session, session_data)
            
            print(json.dumps(result, ensure_ascii=False))

        elif args.command == "dispatch":
            result = dispatch_to_openclaw(args.user, args.query, args.session)
            print(json.dumps(result, ensure_ascii=False))

        elif args.command == "context":
            if args.save:
                data = json.loads(args.data) if args.data else {}
                save_session(args.session, data)
                print(json.dumps({"status": "saved", "session_id": args.session}, ensure_ascii=False))
            elif args.get:
                data = load_session(args.session)
                print(json.dumps({"session_id": args.session, "data": data}, ensure_ascii=False))
            else:
                parser.print_help()

        elif args.command == "verify":
            valid = verify_signature(args.timestamp, args.nonce, args.signature)
            print(json.dumps({
                "valid": valid,
                "timestamp": args.timestamp,
                "nonce": args.nonce
            }, ensure_ascii=False))

        elif args.command == "token":
            if args.check:
                token_file = os.path.join(SESSIONS_DIR, "access_token.json")
                if os.path.exists(token_file):
                    with open(token_file, 'r') as f:
                        data = json.load(f)
                    print(json.dumps({
                        "has_token": True,
                        "expires_at": data.get("expires_at", 0),
                        "expired": time.time() >= data.get("expires_at", 0)
                    }, ensure_ascii=False))
                else:
                    print(json.dumps({"has_token": False}, ensure_ascii=False))
            elif args.refresh:
                # 删除缓存
                token_file = os.path.join(SESSIONS_DIR, "access_token.json")
                if os.path.exists(token_file):
                    os.remove(token_file)
                token = get_access_token()
                print(json.dumps({"status": "refreshed", "token": token[:20] + "..."}, ensure_ascii=False))
            else:
                parser.print_help()

        else:
            parser.print_help()

    except Exception as e:
        print(json.dumps({
            "error": str(e),
            "command": args.command
        }, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
