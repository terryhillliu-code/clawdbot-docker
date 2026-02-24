import sys
import os
import requests
from bs4 import BeautifulSoup
import html2text
import re
from datetime import datetime

def clean_name(name):
    if not name: return "Unknown"
    return re.sub(r'[\\/*?:"<>|]', '', name).strip()

def save_md(title, author, date_str, html_content, url, platform_name, base_dir):
    # 建立 平台/作者 文件夹结构
    platform_dir = os.path.join(base_dir, platform_name)
    author_dir = os.path.join(platform_dir, clean_name(author))
    os.makedirs(author_dir, exist_ok=True)
    
    h = html2text.HTML2Text()
    h.body_width = 0
    h.ignore_links = False
    markdown = h.handle(str(html_content))
    
    filename = f"{clean_name(title)}.md"
    filepath = os.path.join(author_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# {title}\n\n")
        f.write(f"- **作者**: {author}\n")
        f.write(f"- **平台**: {platform_name}\n")
        f.write(f"- **发布时间**: {date_str}\n")
        f.write(f"- **原文链接**: {url}\n\n")
        f.write(f"---\n\n")
        f.write(markdown)
    print(f"✅ 已成功保存: {filepath}")

def get_soup(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.encoding = resp.apparent_encoding
    return BeautifulSoup(resp.text, 'html.parser'), resp.text

def process_wechat(url, base_dir):
    soup, raw_text = get_soup(url)
    title = soup.find('h1', id='activity-name').get_text(strip=True)
    author = soup.find('a', id='js_name').get_text(strip=True) if soup.find('a', id='js_name') else "微信公众号"
    date_match = re.search(r'publish_time = \"(.*?)\"', raw_text)
    date_str = date_match.group(1) if date_match else "Unknown"
    content = soup.find('div', id='js_content')
    for img in content.find_all('img'):
        if img.get('data-src'): img['src'] = img['data-src']
    save_md(title, author, date_str, content, url, "wechat", base_dir)

def process_zhihu(url, base_dir):
    soup, _ = get_soup(url)
    title = soup.find('h1', class_='Post-Title').get_text(strip=True) if soup.find('h1', class_='Post-Title') else "知乎文章"
    author = soup.find('meta', {'itemprop': 'name'})['content'] if soup.find('meta', {'itemprop': 'name'}) else "知乎作者"
    date = soup.find('meta', {'itemprop': 'datePublished'})['content'] if soup.find('meta', {'itemprop': 'datePublished'}) else "Unknown"
    content = soup.find('div', class_='Post-RichTextContainer')
    save_md(title, author, date, content, url, "zhihu", base_dir)

def process_csdn(url, base_dir):
    soup, _ = get_soup(url)
    title = soup.find('h1', id='articleContentId').get_text(strip=True)
    author = soup.find('a', class_='user-name').get_text(strip=True) if soup.find('a', class_='user-name') else "CSDN作者"
    date = soup.find('span', class_='time').get_text(strip=True) if soup.find('span', class_='time') else "Unknown"
    content = soup.find('div', id='article_content')
    save_md(title, author, date, content, url, "csdn", base_dir)

def process_juejin(url, base_dir):
    soup, _ = get_soup(url)
    title = soup.find('h1', class_='article-title').get_text(strip=True)
    author = soup.find('span', class_='name').get_text(strip=True) if soup.find('span', class_='name') else "掘金作者"
    date = soup.find('time')['datetime'] if soup.find('time') else "Unknown"
    content = soup.find('div', class_='article-content')
    save_md(title, author, date, content, url, "juejin", base_dir)

def process_generic(url, base_dir):
    soup, _ = get_soup(url)
    title = soup.title.string if soup.title else "Untitled"
    author = "Others"
    date = datetime.now().strftime("%Y-%m-%d")
    content = soup.body
    save_md(title, author, date, content, url, "others", base_dir)

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    url = sys.argv[1]
    base_dir = "/root/downloads"
    
    if "mp.weixin.qq.com" in url: process_wechat(url, base_dir)
    elif "zhihu.com" in url: process_zhihu(url, base_dir)
    elif "csdn.net" in url: process_csdn(url, base_dir)
    elif "juejin.cn" in url: process_juejin(url, base_dir)
    else: process_generic(url, base_dir)
