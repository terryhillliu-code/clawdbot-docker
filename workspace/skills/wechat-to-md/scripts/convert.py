import requests
from bs4 import BeautifulSoup
import html2text
import os
import re
import sys

def wechat_to_md(url, output_dir="."):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')

        # 提取标题
        title_el = soup.find('h1', id='activity-name')
        if not title_el:
            print("❌ 无法提取标题，请检查是否是有效的微信文章链接")
            return
        
        title = title_el.get_text(strip=True)
        clean_title = re.sub(r'[\\/*?:"<>|]', '', title)

        # 提取并修复内容
        content_area = soup.find('div', id='js_content')
        for img in content_area.find_all('img'):
            if img.get('data-src'):
                img['src'] = img['data-src']

        # 转换为 Markdown
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.body_width = 0
        markdown = h.handle(str(content_area))

        os.makedirs(output_dir, exist_ok=True)
        filename = f"{clean_title}.md"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# {title}\n\n")
            f.write(f"**原文链接**: {url}\n\n")
            f.write(markdown)
        
        print(f"✅ 成功转换: {filepath}")
        return filepath
    except Exception as e:
        print(f"❌ 转换失败: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 convert.py <url>")
    else:
        wechat_to_md(sys.argv[1])
