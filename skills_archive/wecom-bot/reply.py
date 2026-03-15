#!/usr/bin/env python3
"""
企业微信异步回复处理器
从任务队列获取处理结果并回复用户
"""

import json
import sys
import os
import time
from datetime import datetime
from pathlib import Path

# 导入 wecom 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wecom import send_text, send_markdown, load_session, save_session, SESSIONS_DIR

# 配置
REPLY_INTERVAL = 5  # 检查间隔（秒）
MAX_WAIT_TIME = 300  # 最大等待时间（秒）
LOG_FILE = "/var/log/wecom/reply.log"


def log_message(level: str, message: str):
    """记录日志"""
    timestamp = datetime.now().isoformat()
    log_line = f"[{timestamp}] [{level}] {message}\n"
    
    print(log_line, end='')
    
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_line)
    except:
        pass


def find_pending_tasks() -> list:
    """查找待处理的任务"""
    tasks = []
    
    if not os.path.exists(SESSIONS_DIR):
        return tasks
    
    for filename in os.listdir(SESSIONS_DIR):
        if filename.startswith("task_") and filename.endswith(".json"):
            filepath = os.path.join(SESSIONS_DIR, filename)
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    task_data = json.load(f)
                
                # 检查任务状态
                if task_data.get("status") == "pending":
                    tasks.append({
                        "file": filepath,
                        "data": task_data
                    })
            except Exception as e:
                log_message("ERROR", f"读取任务失败：{e}")
    
    return tasks


def check_task_completed(task_data: dict) -> bool:
    """检查任务是否完成（通过会话状态判断）"""
    session_id = task_data.get("session_id")
    if not session_id:
        return False
    
    session_data = load_session(session_id)
    return session_data.get("status") == "completed"


def get_task_result(task_data: dict) -> str:
    """获取任务处理结果"""
    session_id = task_data.get("session_id")
    session_data = load_session(session_id)
    return session_data.get("reply", "")


def process_task(task: dict) -> bool:
    """处理单个任务"""
    task_data = task["data"]
    task_file = task["file"]
    
    session_id = task_data.get("session_id")
    user_id = task_data.get("user_id")
    query = task_data.get("query")
    
    log_message("INFO", f"处理任务：session={session_id}, user={user_id}")
    
    # 检查任务是否完成
    if not check_task_completed(task_data):
        # 检查是否超时
        created_at = task_data.get("timestamp", "")
        if created_at:
            try:
                created_time = datetime.fromisoformat(created_at).timestamp()
                if time.time() - created_time > MAX_WAIT_TIME:
                    log_message("WARN", f"任务超时：{session_id}")
                    # 发送超时通知
                    send_text(user_id, f"抱歉，您的查询 \"{query[:50]}...\" 处理超时，请稍后重试。")
                    # 标记为失败
                    task_data["status"] = "timeout"
                    with open(task_file, 'w', encoding='utf-8') as f:
                        json.dump(task_data, f, ensure_ascii=False, indent=2)
                    return True
            except:
                pass
        return False
    
    # 获取处理结果
    result = get_task_result(task_data)
    if not result:
        log_message("WARN", f"任务结果为空：{session_id}")
        return False
    
    # 发送回复
    try:
        log_message("INFO", f"发送回复给用户 {user_id}: {result[:100]}...")
        send_result = send_text(user_id, result)
        
        if send_result.get("errcode") == 0:
            log_message("INFO", f"回复成功：{session_id}")
            
            # 更新任务状态
            task_data["status"] = "completed"
            task_data["completed_at"] = datetime.now().isoformat()
            task_data["message_id"] = send_result.get("message_id")
            
            with open(task_file, 'w', encoding='utf-8') as f:
                json.dump(task_data, f, ensure_ascii=False, indent=2)
            
            # 移动到已完成目录
            done_dir = os.path.join(SESSIONS_DIR, "done")
            os.makedirs(done_dir, exist_ok=True)
            os.rename(task_file, os.path.join(done_dir, os.path.basename(task_file)))
            
            return True
        else:
            log_message("ERROR", f"发送失败：{send_result}")
            return False
    
    except Exception as e:
        log_message("ERROR", f"回复失败：{e}")
        return False


def run_reply_loop():
    """运行回复循环"""
    log_message("INFO", "启动异步回复处理器")
    
    while True:
        try:
            # 查找待处理任务
            tasks = find_pending_tasks()
            
            if tasks:
                log_message("INFO", f"找到 {len(tasks)} 个待处理任务")
                
                # 处理每个任务
                for task in tasks:
                    process_task(task)
            else:
                log_message("DEBUG", "没有待处理任务")
            
            # 等待下一次检查
            time.sleep(REPLY_INTERVAL)
        
        except KeyboardInterrupt:
            log_message("INFO", "回复处理器停止")
            break
        
        except Exception as e:
            log_message("ERROR", f"处理循环错误：{e}")
            time.sleep(REPLY_INTERVAL)


def reply_once(session_id: str, content: str):
    """单次回复（手动触发）"""
    session_data = load_session(session_id)
    
    if not session_data:
        print(json.dumps({"error": "会话不存在"}, ensure_ascii=False))
        return
    
    user_id = session_data.get("user_id")
    if not user_id:
        print(json.dumps({"error": "会话缺少 user_id"}, ensure_ascii=False))
        return
    
    result = send_text(user_id, content)
    print(json.dumps(result, ensure_ascii=False))


def main():
    import argparse
    parser = argparse.ArgumentParser(description="企业微信异步回复处理器")
    parser.add_argument("--once", action="store_true", help="单次执行（不循环）")
    parser.add_argument("--session", help="会话 ID（与 --once 配合使用）")
    parser.add_argument("--content", help="回复内容（与 --once 配合使用）")
    
    args = parser.parse_args()
    
    if args.once:
        if not args.session or not args.content:
            print("错误：--once 需要 --session 和 --content 参数")
            sys.exit(1)
        reply_once(args.session, args.content)
    else:
        run_reply_loop()


if __name__ == "__main__":
    main()
