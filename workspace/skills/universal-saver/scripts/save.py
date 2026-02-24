import sys
import os
import re
from datetime import datetime

def clean_noise(text):
    """清除 Arena 页面上的按钮、菜单和投票选项等噪声"""
    # 1. 过滤常见的 UI 关键词行
    noise_patterns = [
        r'Chatbot Arena.*',
        r'Side-by-side.*',
        r'Direct Chat.*',
        r'Leaderboard.*',
        r'Terms of Use.*',
        r'Privacy Policy.*',
        r'Flag.*',
        r'Regenerate.*',
        r'Clear History.*',
        r'Share to.*',
        r'Vote.*',
        r'A is better.*',
        r'B is better.*',
        r'Tie.*',
        r'Both are bad.*',
        r'Send.*',
        r'Type a message.*'
    ]
    
    lines = text.split('\n')
    cleaned_lines = []
    
    # 2. 状态机提取：只保留 Model A/B 和 User 之间的对话块
    for line in lines:
        stripped = line.strip()
        if not stripped: continue
        
        # 简单过滤噪声行
        is_noise = any(re.match(p, stripped, re.IGNORECASE) for p in noise_patterns)
        if not is_noise:
            cleaned_lines.append(stripped)
            
    return "\n\n".join(cleaned_lines)

def process_arena(raw_text, base_dir):
    # 提取模型名称
    model_match = re.findall(r'Model [A|B]: (.*?)(?:\n|$)', raw_text)
    m_a = model_match[0] if len(model_match) > 0 else "ModelA"
    m_b = model_match[1] if len(model_match) > 1 else "ModelB"
    
    # 清洗文本
    pure_content = clean_noise(raw_text)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"Arena_{m_a}_vs_{m_b}_{timestamp}.md"
    
    out_path = os.path.join(base_dir, "arena")
    os.makedirs(out_path, exist_ok=True)
    filepath = os.path.join(out_path, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# Chatbot Arena 对话存档\n\n")
        f.write(f"- **日期**: {datetime.now().strftime('%Y-%m-%d')}\n")
        f.write(f"- **对决**: {m_a} vs {m_b}\n\n")
        f.write(f"---\n\n")
        f.write(pure_content)
        
    print(f"✅ 纯净版 Arena 对话已保存: {filepath}")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    # 输入为用户粘贴的原始内容
    process_arena(sys.argv[1], "/root/downloads")
