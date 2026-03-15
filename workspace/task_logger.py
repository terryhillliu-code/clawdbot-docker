import os
from datetime import datetime

class TaskLogger:
    """任务完成日志 - 不靠LLM记忆，靠文件记录"""

    LOG_FILE = os.path.expanduser("~/logs/tasks_done.md")

    @classmethod
    def log_task(cls, task_name, result, details=""):
        """记录完成的任务"""
        # 确保目录存在
        os.makedirs(os.path.dirname(cls.LOG_FILE), exist_ok=True)
        
        with open(cls.LOG_FILE, 'a') as f:
            f.write(f"\n## {datetime.now().strftime('%Y-%m-%d %H:%M')} - {task_name}\n")
            f.write(f"- 结果: {result}\n")
            if details:
                f.write(f"- 详情: {details}\n")

    @classmethod
    def get_recent(cls, n=10):
        """获取最近N条任务记录"""
        if not os.path.exists(cls.LOG_FILE):
            return []
            
        with open(cls.LOG_FILE, 'r') as f:
            content = f.read()
        
        # 按 ## 分割，跳过第一个空元素
        sections = content.split('## ')[1:]
        
        # 获取最近的n条
        recent_sections = sections[-n:] if len(sections) >= n else sections
        
        # 重新加上分割符
        recent_content = ['## ' + section for section in recent_sections]
        
        return recent_content

    @classmethod
    def search_tasks(cls, keyword):
        """按关键词搜索任务"""
        if not os.path.exists(cls.LOG_FILE):
            return []
            
        with open(cls.LOG_FILE, 'r') as f:
            content = f.read()
        
        # 按 ## 分割，检查每个section是否包含关键词
        sections = content.split('## ')[1:]
        matching_sections = []
        
        for section in sections:
            if keyword.lower() in section.lower():
                matching_sections.append('## ' + section)
        
        return matching_sections

    @classmethod
    def get_tasks_by_date(cls, date_str):
        """获取指定日期的任务 (date_str format: YYYY-MM-DD)"""
        if not os.path.exists(cls.LOG_FILE):
            return []
            
        with open(cls.LOG_FILE, 'r') as f:
            content = f.read()
        
        sections = content.split('## ')[1:]
        matching_sections = []
        
        for section in sections:
            # 检查日期是否匹配
            first_line = section.split('\n')[0] if '\n' in section else section
            if date_str in first_line:
                matching_sections.append('## ' + section)
        
        return matching_sections