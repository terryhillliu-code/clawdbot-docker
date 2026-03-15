#!/usr/bin/env python3
"""浏览器自动化 - 支持JS渲染页面"""
import json
import sys
import base64
from playwright.sync_api import sync_playwright

def browse(url, action="extract_text", selector=None, timeout=60000):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        )
        page = context.new_page()
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=timeout)
            page.wait_for_timeout(2000)
            
            if action == "screenshot":
                screenshot = page.screenshot(type="png", full_page=True)
                return {
                    "success": True,
                    "screenshot_base64": base64.b64encode(screenshot).decode(),
                    "title": page.title(),
                    "url": url
                }
            
            elif action == "extract_text":
                if selector:
                    elements = page.query_selector_all(selector)
                    texts = [el.inner_text() for el in elements]
                    text = "\n".join(texts)
                else:
                    page.evaluate("document.querySelectorAll('script, style, nav, footer, header, iframe').forEach(el => el.remove())")
                    text = page.inner_text("body")
                
                lines = [l.strip() for l in text.split("\n") if l.strip()]
                return {
                    "success": True,
                    "title": page.title(),
                    "text": "\n".join(lines)[:50000],
                    "url": url
                }
            
            elif action == "pdf":
                pdf_bytes = page.pdf(format="A4")
                return {
                    "success": True,
                    "pdf_base64": base64.b64encode(pdf_bytes).decode(),
                    "title": page.title(),
                    "url": url
                }
            
            elif action == "links":
                links = page.evaluate("""
                    Array.from(document.querySelectorAll('a[href]')).map(a => ({
                        text: a.innerText.trim(),
                        href: a.href
                    })).filter(l => l.text && l.href.startsWith('http'))
                """)
                return {
                    "success": True,
                    "title": page.title(),
                    "links": links[:200],
                    "url": url
                }
            
            elif action == "metadata":
                meta = page.evaluate("""
                    () => {
                        const get = (name) => {
                            const el = document.querySelector(`meta[name="${name}"], meta[property="${name}"]`);
                            return el ? el.content : null;
                        };
                        return {
                            title: document.title,
                            description: get('description') || get('og:description'),
                            keywords: get('keywords'),
                            author: get('author'),
                            og_title: get('og:title'),
                            og_image: get('og:image'),
                            og_type: get('og:type')
                        };
                    }
                """)
                return {"success": True, "metadata": meta, "url": url}
            
            else:
                return {"success": False, "error": f"未知操作: {action}"}
                
        except Exception as e:
            return {"success": False, "error": str(e), "url": url}
        finally:
            browser.close()

if __name__ == "__main__":
    if len(sys.argv) >= 2:
        url = sys.argv[1]
        action = sys.argv[2] if len(sys.argv) > 2 else "extract_text"
        selector = sys.argv[3] if len(sys.argv) > 3 else None
    else:
        data = json.load(sys.stdin)
        url = data.get("url")
        action = data.get("action", "extract_text")
        selector = data.get("selector")
    
    result = browse(url, action, selector)
    print(json.dumps(result, ensure_ascii=False, indent=2))
