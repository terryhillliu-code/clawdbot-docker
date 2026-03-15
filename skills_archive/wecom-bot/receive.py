#!/usr/bin/env python3
"""
企业微信 Webhook 接收处理器
处理企业微信服务器推送的消息
"""

import json
import sys
import os
import time
import http.client
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

# 导入 wecom 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wecom import (
    verify_signature,
    save_session,
    generate_session_id,
    dispatch_to_openclaw,
    SESSIONS_DIR,
    TOKEN
)

# 配置
WEBHOOK_PORT = int(os.environ.get("WECOM_WEBHOOK_PORT", 18789))
LOG_FILE = "/var/log/wecom/receive.log"


def log_message(level: str, message: str):
    """记录日志"""
    timestamp = datetime.now().isoformat()
    log_line = f"[{timestamp}] [{level}] {message}\n"
    
    # 输出到 stdout（Docker 日志）
    print(log_line, end='')
    
    # 输出到文件
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_line)
    except:
        pass


class WebhookHandler(BaseHTTPRequestHandler):
    """Webhook 请求处理器"""
    
    def log_message(self, format, *args):
        """覆盖默认日志"""
        log_message("INFO", f"{self.address_string()} - {format % args}")
    
    def do_GET(self):
        """处理 GET 请求（企业微信验证）"""
        log_message("INFO", f"GET {self.path}")
        
        # 解析查询参数
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        
        # 企业微信验证参数
        msg_signature = params.get('msg_signature', [''])[0]
        timestamp = params.get('timestamp', [''])[0]
        nonce = params.get('nonce', [''])[0]
        echostr = params.get('echostr', [''])[0]
        
        # 验证签名
        if not verify_signature(timestamp, nonce, msg_signature):
            log_message("ERROR", "签名验证失败")
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"Invalid signature")
            return
        
        log_message("INFO", "签名验证成功")
        
        # 返回 echostr 完成验证
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write(echostr.encode('utf-8'))
    
    def do_POST(self):
        """处理 POST 请求（接收消息）"""
        log_message("INFO", f"POST {self.path}")
        
        # 读取请求体
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        
        try:
            # 解析 JSON
            data = json.loads(body.decode('utf-8'))
            log_message("INFO", f"收到消息：{json.dumps(data, ensure_ascii=False)}")
            
            # 提取消息内容
            user_id = data.get("FromUserName", "")
            content = data.get("Content", "")
            msg_type = data.get("MsgType", "text")
            msg_id = data.get("MsgId", "")
            create_time = data.get("CreateTime", int(time.time()))
            
            # 验证必填字段
            if not user_id or not content:
                log_message("ERROR", "消息缺少必填字段")
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing required fields")
                return
            
            # 生成会话 ID
            session_id = generate_session_id(user_id)
            
            # 保存原始消息
            message_data = {
                "user_id": user_id,
                "msg_id": msg_id,
                "msg_type": msg_type,
                "content": content,
                "create_time": create_time,
                "received_at": datetime.now().isoformat(),
                "session_id": session_id,
                "raw": data
            }
            
            # 保存到消息队列
            os.makedirs(SESSIONS_DIR, exist_ok=True)
            message_file = os.path.join(SESSIONS_DIR, f"msg_{session_id}.json")
            with open(message_file, 'w', encoding='utf-8') as f:
                json.dump(message_data, f, ensure_ascii=False, indent=2)
            
            log_message("INFO", f"消息已保存：{message_file}")
            
            # 分发给 OpenClaw 处理
            try:
                dispatch_result = dispatch_to_openclaw(user_id, content, session_id)
                log_message("INFO", f"任务已分发：{dispatch_result}")
            except Exception as e:
                log_message("ERROR", f"任务分发失败：{e}")
            
            # 响应企业微信（必须返回 success）
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = {"status": "success", "session_id": session_id}
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            
        except json.JSONDecodeError as e:
            log_message("ERROR", f"JSON 解析失败：{e}")
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid JSON")
        
        except Exception as e:
            log_message("ERROR", f"处理失败：{e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"Internal server error")


def run_server(port: int):
    """启动 Webhook 服务器"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, WebhookHandler)
    
    log_message("INFO", f"Webhook 服务器启动在端口 {port}")
    log_message("INFO", f"接收地址：http://localhost:{port}/wecom/receive")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log_message("INFO", "服务器停止")
        httpd.shutdown()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="企业微信 Webhook 接收器")
    parser.add_argument("--port", type=int, default=WEBHOOK_PORT, help="监听端口")
    parser.add_argument("--test", action="store_true", help="测试模式")
    
    args = parser.parse_args()
    
    if args.test:
        # 测试模式：模拟接收消息
        log_message("INFO", "测试模式")
        test_data = {
            "ToUserName": "test_corp_id",
            "FromUserName": "test_user",
            "MsgType": "text",
            "Content": "这是一条测试消息",
            "MsgId": "test_msg_id",
            "CreateTime": int(time.time())
        }
        print(json.dumps(test_data, ensure_ascii=False, indent=2))
    else:
        # 启动服务器
        run_server(args.port)


if __name__ == "__main__":
    main()
