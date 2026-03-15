import json
import os
from datetime import datetime

class MemoryManager:
    def __init__(self, user_id, max_working_rounds=6):
        self.user_id = user_id
        self.max_working_rounds = max_working_rounds
        self.memory_dir = os.path.expanduser("~/logs/memory")
        os.makedirs(self.memory_dir, exist_ok=True)

        # 三层记忆
        self.working_memory = []      # 最近N轮完整对话
        self.summary = ""             # 压缩摘要
        self.persistent_file = os.path.join(
            self.memory_dir, f"{user_id}_persistent.json"
        )

    def add_turn(self, user_msg, assistant_msg):
        """添加一轮对话"""
        self.working_memory.append({
            "user": user_msg,
            "assistant": assistant_msg,
            "time": datetime.now().isoformat()
        })

        # 超过限制 → 压缩旧对话到摘要
        if len(self.working_memory) > self.max_working_rounds:
            self._compress_oldest()

    def _compress_oldest(self):
        """将最旧的对话压缩到摘要中"""
        # 取出最旧的2轮
        old_turns = self.working_memory[:2]
        self.working_memory = self.working_memory[2:]

        # 构建压缩请求（用便宜的模型做）
        compress_prompt = f"""请将以下对话压缩为简洁摘要，保留关键信息和结论：

之前的摘要：{self.summary or '无'}

新的对话：
{self._format_turns(old_turns)}

要求：
- 只保留关键事实、决策、结论
- 去掉寒暄和重复内容  
- 控制在200字以内
- 用「用户做了X，得出Y结论」的格式"""

        # 调用LLM压缩（异步，用最便宜的模型）
        self.summary = self._call_compress_llm(compress_prompt)

    def _format_turns(self, turns):
        """格式化对话轮次"""
        formatted = []
        for turn in turns:
            formatted.append(f"用户: {turn['user']}")
            formatted.append(f"助手: {turn['assistant']}")
        return "\n".join(formatted)

    def _call_compress_llm(self, prompt):
        """调用压缩模型（模拟实现）"""
        # 这里应该调用实际的LLM API
        # 为了演示，返回一个模拟的摘要
        return f"对话摘要: 用户和助手就某些话题进行了交流，得出了相关结论。"

    def build_context(self):
        """构建发给LLM的上下文"""
        messages = []

        # 摘要作为系统信息的一部分
        if self.summary:
            messages.append({
                "role": "system",
                "content": f"[对话历史摘要] {self.summary}"
            })

        # 最近N轮完整对话
        for turn in self.working_memory:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["assistant"]})

        return messages

    def save_persistent(self, key, value):
        """保存持久记忆（任务完成、用户偏好等）"""
        data = self._load_persistent()
        data[key] = {
            "value": value,
            "time": datetime.now().isoformat()
        }
        with open(self.persistent_file, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_persistent(self, key=None):
        """读取持久记忆"""
        data = self._load_persistent()
        if key:
            return data.get(key, {}).get("value")
        return data

    def _load_persistent(self):
        """加载持久记忆"""
        if os.path.exists(self.persistent_file):
            try:
                with open(self.persistent_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                return {}
        return {}