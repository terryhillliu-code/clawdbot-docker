import sys
import os
import re
import time
import requests
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright

# 强制输出到挂载目录
BASE_OUTPUT_DIR = Path("/data")

def clean_filename(s):
    # 清理文件名中的非法字符
    return re.sub(r'[\\/*?:"<>|]', "", s).strip()[:100]

def download_image(url, save_path, referer):
    try:
        headers = {"User-Agent": "Mozilla/5.0", "Referer": referer}
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code == 200:
            with open(save_path, "wb") as f:
                f.write(resp.content)
            return True
    except:
        pass
    return False

def handle_wechat(page, url):
    page.goto(url)
    try:
        page.wait_for_selector("#js_content", timeout=15000)
    except:
        print("Error: #js_content not found")
        return None
    
    title = page.locator("#activity-name").inner_text().strip()
    author = page.locator("#js_name").inner_text().strip()
    
    # 提取时间
    date_str = datetime.now().strftime("%Y-%m-%d")
    try:
        ts = page.evaluate("typeof publish_time !== 'undefined' ? publish_time : ''")
        if ts: date_str = ts.split(" ")[0]
    except: pass

    # 滚动加载
    for _ in range(5):
        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        time.sleep(1)
        
    # 还原图片 src
    page.evaluate("""
        document.querySelectorAll('img').forEach(img => {
            if (img.getAttribute('data-src')) img.src = img.getAttribute('data-src');
        })
    """)
    
    return title, author, date_str, page.locator("#js_content").inner_html(), "WeChat"

def handle_zhihu(page, url):
    page.goto(url)
    try: page.click(".Modal-closeButton", timeout=2000)
    except: pass
        
    if "zhuanlan" in url:
        container, title_sel = ".Post-RichText", ".Post-Title"
    else:
        container, title_sel = ".RichContent-inner", ".QuestionHeader-title"
        
    try:
        page.wait_for_selector(container, timeout=15000)
    except:
        print("Error: Content container not found")
        return None

    title = page.locator(title_sel).inner_text().strip()
    author = "ZhihuUser" 
    date_str = datetime.now().strftime("%Y-%m-%d")

    for _ in range(5):
        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        time.sleep(1)
        
    return title, author, date_str, page.locator(container).inner_html(), "Zhihu"

def html_to_markdown(html, assets_dir, referer):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    md_lines = []
    
    for tag in soup.recursiveChildGenerator():
        if tag.name == 'p':
            t = tag.get_text().strip()
            if t: md_lines.append(f"\n{t}\n")
        elif tag.name in ['h1','h2','h3']:
            t = tag.get_text().strip()
            if t: md_lines.append(f"\n## {t}\n")
        elif tag.name == 'img':
            src = tag.get('src') or tag.get('data-src')
            if src and not src.startswith("data:"):
                # 下载图片
                ext = "png" if "png" in src else "jpg"
                # 使用随机名避免冲突
                img_name = f"{int(time.time()*1000)}_{os.urandom(2).hex()}.{ext}"
                if download_image(src, assets_dir / img_name, referer):
                    md_lines.append(f"\n![img](assets/{img_name})\n")
    return "".join(md_lines)

def main():
    if len(sys.argv) < 2: 
        print("Usage: python universal_collector.py <URL>")
        return
    url = sys.argv[1]
    
    with sync_playwright() as p:
        # 在 Docker 里必须加 --no-sandbox
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        
        data = None
        if "mp.weixin.qq.com" in url: data = handle_wechat(page, url)
        elif "zhihu.com" in url: data = handle_zhihu(page, url)
        
        browser.close()
        
        if not data:
            print("❌ Capture failed or unknown URL")
            return

        title, author, date, html, platform = data
        
        # 准备目录：/data/Platform/Author/
        safe_title = clean_filename(title)
        safe_author = clean_filename(author)
        
        save_dir = BASE_OUTPUT_DIR / platform / safe_author
        save_dir.mkdir(parents=True, exist_ok=True)
        
        assets_dir = save_dir / "assets"
        assets_dir.mkdir(exist_ok=True)
        
        # 转换
        md = html_to_markdown(html, assets_dir, url)
        final = f"---\ntitle: {title}\nauthor: {author}\ndate: {date}\nsource: {url}\n---\n\n**发布时间：{date}**\n\n# {title}\n{md}"
        
        out_file = save_dir / f"{date}_{safe_title}.md"
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(final)
            
        print(f"✅ Saved to: {out_file}")

if __name__ == "__main__":
    main()
