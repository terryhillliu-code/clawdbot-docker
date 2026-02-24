import asyncio
import argparse
import json
import re
import sys
import os
import random
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
import html2text
from playwright.async_api import async_playwright, Page

BASE = Path("/root/workspace/wechat_articles")
RAW = BASE / "raw"
COOKIES = BASE / "cookies.json"
LOGF = BASE / "download_log.json"
RAW.mkdir(parents=True, exist_ok=True)


@dataclass
class Meta:
    title: str = ""
    author: str = ""
    account: str = ""
    date: str = ""
    url: str = ""


@dataclass
class Result:
    url: str
    status: str = "failed"
    title: str = ""
    filename: str = ""
    error: str = ""
    ts: str = ""


class CookieMgr:
    @staticmethod
    def save(s):
        cc = []
        for p in s.split(";"):
            p = p.strip()
            if "=" in p:
                n, v = p.split("=", 1)
                cc.append({
                    "name": n.strip(),
                    "value": v.strip(),
                    "domain": ".qq.com",
                    "path": "/"
                })
        COOKIES.parent.mkdir(parents=True, exist_ok=True)
        COOKIES.write_text(json.dumps({
            "cookies": cc,
            "updated": datetime.now().isoformat()
        }, indent=2, ensure_ascii=False))
        print(f"[OK] saved {len(cc)} cookies -> {COOKIES}")

    @staticmethod
    def load():
        if not COOKIES.exists():
            env_cookie = os.environ.get("WECHAT_COOKIES", "")
            if env_cookie:
                print("[cookie] loading from WECHAT_COOKIES env")
                CookieMgr.save(env_cookie)
                return CookieMgr.load()
            print(f"[WARN] no cookies at {COOKIES}")
            return []
        d = json.loads(COOKIES.read_text())
        cc = d.get("cookies", [])
        print(f"[cookie] {len(cc)} loaded, updated {d.get('updated', '?')}")
        return cc

    @staticmethod
    def ok():
        if os.environ.get("WECHAT_COOKIES"):
            return True
        if not COOKIES.exists():
            return False
        return len(json.loads(COOKIES.read_text()).get("cookies", [])) > 0


class DLog:
    @staticmethod
    def load():
        if LOGF.exists():
            return json.loads(LOGF.read_text())
        return {"downloads": [], "stats": {"total": 0, "success": 0}}

    @staticmethod
    def save(d):
        LOGF.write_text(json.dumps(d, indent=2, ensure_ascii=False))

    @staticmethod
    def done(url):
        l = DLog.load()
        return any(
            x["url"] == url and x["status"] == "success"
            for x in l.get("downloads", [])
        )

    @staticmethod
    def add(r):
        l = DLog.load()
        r.ts = datetime.now().isoformat()
        l["downloads"].append(asdict(r))
        l["stats"]["total"] += 1
        if r.status == "success":
            l["stats"]["success"] += 1
        DLog.save(l)


class Fetcher:
    STEALTH = """() => {
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins', {
            get: () => {
                const p=[
                    {name:'Chrome PDF Plugin',length:1},
                    {name:'Chrome PDF Viewer',length:1},
                    {name:'Native Client',length:2}
                ];
                p.__proto__=PluginArray.prototype;
                return p;
            }
        });
        Object.defineProperty(navigator, 'languages', {
            get: () => ['zh-CN','zh','en-US','en']
        });
        Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
        Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
        Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });
        window.chrome = { runtime: { connect:()=>{}, sendMessage:()=>{} } };
        const gp=WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter=function(p){
            if(p===37445)return'Intel Inc.';
            if(p===37446)return'Intel Iris OpenGL Engine';
            return gp.call(this,p);
        };
    }"""

    def __init__(self, delay=8.0):
        self.delay = delay

    async def get(self, url):
        r = Result(url=url)
        if DLog.done(url):
            print(f"  [skip] already downloaded")
            r.status = "skipped"
            return r

        async with async_playwright() as p:
            br = await p.chromium.launch(
                headless=True,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--lang=zh-CN",
                    "--disable-features=IsolateOrigins,site-per-process"
                ]
            )
            ctx = await br.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1920, "height": 1080},
                locale="zh-CN",
                timezone_id="Asia/Shanghai"
            )
            await ctx.add_init_script(self.STEALTH)
            cc = CookieMgr.load()
            if cc:
                await ctx.add_cookies(cc)
            pg = await ctx.new_page()

            try:
                print(f"  [1/5] loading...")
                rsp = await pg.goto(
                    url, wait_until="domcontentloaded", timeout=30000
                )
                if not rsp or rsp.status != 200:
                    r.error = f"HTTP {rsp.status if rsp else '?'}"
                    raise RuntimeError(r.error)

                txt = await pg.text_content("body") or ""
                for kw in [
                    "请输入验证码", "访问过于频繁",
                    "环境异常", "操作频繁"
                ]:
                    if kw in txt:
                        r.error = f"blocked: {kw}"
                        raise RuntimeError(r.error)

                try:
                    await pg.wait_for_selector(
                        "#js_content", timeout=10000
                    )
                except Exception:
                    try:
                        await pg.wait_for_selector(
                            ".rich_media_content", timeout=5000
                        )
                    except Exception:
                        r.error = "content area not found"
                        raise RuntimeError(r.error)

                print(f"  [2/5] scrolling for lazy images...")
                await pg.evaluate("""async()=>{
                    const t=document.body.scrollHeight;
                    const s=window.innerHeight*0.6;
                    let p=0;
                    while(p<t){
                        window.scrollTo(0,p);
                        p+=s;
                        await new Promise(r=>setTimeout(r,250));
                    }
                    window.scrollTo(0,t);
                    await new Promise(r=>setTimeout(r,800));
                    window.scrollTo(0,0);
                }""")

                print(f"  [3/5] fixing image src...")
                await pg.evaluate("""()=>{
                    document.querySelectorAll('img').forEach(i=>{
                        const d=i.getAttribute('data-src')
                            ||i.getAttribute('data-croporisrc');
                        if(d){i.src=d;i.removeAttribute('data-src');}
                    });
                }""")

                print(f"  [4/5] extracting...")
                raw = await pg.evaluate("""()=>{
                    const gm=p=>{
                        const e=document.querySelector(
                            'meta[property="'+p+'"]'
                        )||document.querySelector(
                            'meta[name="'+p+'"]'
                        );
                        return e?e.getAttribute('content'):'';
                    };
                    let dt='';
                    for(const s of document.querySelectorAll('script')){
                        const t=s.textContent||'';
                        const m=t.match(
                            /publish_time\\s*=\\s*["'](\\d{4}-\\d{2}-\\d{2})["']/
                        )||t.match(
                            /create_time\\s*=\\s*["'](\\d+)["']/
                        );
                        if(m){
                            dt=m[1];
                            if(/^\\d{10,}$/.test(dt))
                                dt=new Date(
                                    parseInt(dt)*1000
                                ).toISOString().split('T')[0];
                            break;
                        }
                    }
                    if(!dt){
                        const el=document.querySelector('#publish_time')
                            ||document.querySelector('.publish_time');
                        if(el){
                            const dm=el.textContent.match(
                                /\\d{4}[-\\/]\\d{2}[-\\/]\\d{2}/
                            );
                            if(dm) dt=dm[0].replace(/\\//g,'-');
                        }
                    }
                    return{
                        title:gm('og:title')
                            ||(document.querySelector(
                                '#activity-name'
                            )||{}).textContent||'',
                        author:(document.querySelector(
                            '#js_author_name'
                        )||{}).textContent||gm('author')||'',
                        account:(document.querySelector(
                            '#js_name'
                        )||{}).textContent||(document.querySelector(
                            '.profile_nickname'
                        )||{}).textContent||'',
                        date:dt,
                        desc:gm('og:description')||''
                    };
                }""")

                meta = Meta(
                    title=(raw.get("title") or "").strip(),
                    author=(raw.get("author") or "").strip(),
                    account=(raw.get("account") or "").strip(),
                    date=(
                        (raw.get("date") or "").strip()
                        or datetime.now().strftime("%Y-%m-%d")
                    ),
                    url=url
                )
                if not meta.author:
                    meta.author = meta.account

                html = await pg.evaluate("""()=>{
                    const el=document.querySelector('#js_content')
                        ||document.querySelector('.rich_media_content');
                    if(!el) return '';
                    const c=el.cloneNode(true);
                    [
                        '.advertisement','.ad_area',
                        '.reward_area','.reward_qrcode_area',
                        '.vote_area','mp-miniprogram',
                        'mp-common-product','mpprofile',
                        'mpvoice','mp-common-videosnap',
                        'iframe','.qr_code_pc',
                        '.rich_media_tool_area',
                        '[data-role="ad"]',
                        '.js_share_wechat','.js_toobar',
                        '.reader_tips','.appmsg_private_edit'
                    ].forEach(
                        s=>c.querySelectorAll(s).forEach(e=>e.remove())
                    );
                    c.querySelectorAll('[style]').forEach(e=>{
                        const st=e.getAttribute('style')||'';
                        if(st.includes('display: none')
                            ||st.includes('display:none')
                            ||st.includes('visibility: hidden'))
                            e.remove();
                    });
                    return c.innerHTML;
                }""")

                print(f"  [5/5] generating markdown...")
                md_text = self._md(meta, html)
                fn = self._fn(meta)
                fp = RAW / fn
                fp.write_text(md_text, encoding="utf-8")
                r.status = "success"
                r.title = meta.title
                r.filename = fn
                print(f"  [OK] {fp}")

            except Exception as e:
                r.error = str(e)
                print(f"  [FAIL] {e}")
                dbg = BASE / "debug"
                dbg.mkdir(exist_ok=True)
                try:
                    ts = datetime.now().strftime('%H%M%S')
                    await pg.screenshot(
                        path=str(dbg / f"err_{ts}.png"),
                        full_page=True
                    )
                except Exception:
                    pass
            finally:
                await br.close()
        DLog.add(r)
        return r

    def _md(self, m, html):
        esc = lambda s: (
            s.replace('"', '\\"').replace("\n", " ").strip()
            if s else ""
        )
        fm = [
            "---",
            f'title: "{esc(m.title)}"',
            f'author: "{esc(m.author)}"',
            f"date: {m.date}",
            "source: wechat"
        ]
        if m.account:
            fm.append(f'account: "{esc(m.account)}"')
        fm.extend([f"url: {m.url}", "---"])

        h = html2text.HTML2Text()
        h.body_width = 0
        h.unicode_snob = True
        h.images_to_alt = False
        h.ignore_links = False
        h.ignore_images = False
        h.skip_internal_links = True
        h.inline_links = True
        h.protect_links = True
        h.wrap_links = False
        h.single_line_break = False
        body = h.handle(html)

        noise = [
            r'预览时标签不可点',
            r'微信扫一扫关注该公众号',
            r'轻触阅读原文',
            r'\[阅读原文\]\(javascript:.*?\)',
            r'喜欢此内容的人还喜欢',
            r'分享收藏赞在看',
            r'收录于话题\s*#.*',
            r'写留言'
        ]
        for p in noise:
            body = re.sub(p, '', body, flags=re.IGNORECASE)
        body = re.sub(r'\n{4,}', '\n\n\n', body)

        lines = body.split('\n')
        out = []
        for line in lines:
            if re.match(r'^# [^#]', line):
                line = '#' + line
            out.append(line)
        body = '\n'.join(out).strip()

        body = re.sub(
            r'!\[([^\]]*)\]\((https?://mmbiz\.qpic\.cn[^)]+)\)',
            r'![\1](https://wsrv.nl/?url=\2)',
            body
        )

        parts = [
            "\n".join(fm), "",
            f"# {m.title}", "",
            f"> **author**: {m.author}  "
        ]
        if m.account and m.account != m.author:
            parts.append(f"> **account**: {m.account}  ")
        parts.extend([
            f"> **date**: {m.date}  ",
            f"> **source**: [link]({m.url})",
            "", "---", "", body
        ])
        return "\n".join(parts)

    def _fn(self, m):
        s = re.sub(r'[<>:"/\\|?*\n]', '', m.title)
        s = re.sub(r'\s+', '_', s)[:60]
        return f"{m.date.replace('-', '')}_{s or 'untitled'}.md"


async def async_main():
    pa = argparse.ArgumentParser(
        description="Download WeChat articles to Markdown"
    )
    pa.add_argument("urls", nargs="*", help="Article URLs")
    pa.add_argument("--file", "-f", help="File with URLs")
    pa.add_argument(
        "--set-cookie", dest="cookie",
        help="Set cookie string from browser"
    )
    pa.add_argument(
        "--delay", type=float, default=8.0,
        help="Delay between requests (default 8s)"
    )
    pa.add_argument(
        "--status", action="store_true",
        help="Show download status"
    )
    a = pa.parse_args()

    if a.cookie:
        CookieMgr.save(a.cookie)
        return

    if a.status:
        l = DLog.load()
        s = l.get("stats", {})
        print(f"\n=== WeChat Download Status ===")
        print(f"  total:   {s.get('total', 0)}")
        print(f"  success: {s.get('success', 0)}")
        print(f"  cookie:  {'YES' if CookieMgr.ok() else 'NO'}")
        print(f"  dir:     {RAW}")
        print(f"  files:   {len(list(RAW.glob('*.md')))}")
        for d in l.get("downloads", [])[-5:]:
            ic = (
                "OK" if d["status"] == "success"
                else "SKIP" if d["status"] == "skipped"
                else "FAIL"
            )
            print(
                f"  [{ic}] "
                f"{d.get('title') or d['url'][:60]}"
            )
        return

    urls = list(a.urls)
    if a.file:
        fp = Path(a.file)
        if fp.exists():
            urls.extend(
                x.strip()
                for x in fp.read_text().splitlines()
                if x.strip() and not x.startswith("#")
            )
        else:
            print(f"[FAIL] file not found: {a.file}")
            sys.exit(1)

    if not urls:
        pa.print_help()
        sys.exit(0)

    urls = list(dict.fromkeys(urls))

    if not CookieMgr.ok():
        print("=" * 55)
        print("[WARN] No cookie. Download will likely fail.")
        print("  Set cookie first:")
        print(
            "  python3 /root/workspace/skills/"
            "wechat-download/scripts/download.py "
            '--set-cookie "your_cookie"'
        )
        print("=" * 55)

    f = Fetcher(delay=a.delay)
    results = []
    print(f"\n  Downloading {len(urls)} article(s) -> {RAW}\n")
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url[:70]}")
        r = await f.get(url)
        results.append(r)
        if i < len(urls):
            w = a.delay + random.random() * 5
            print(f"  waiting {w:.0f}s...")
            await asyncio.sleep(w)

    ok = sum(1 for r in results if r.status == "success")
    sk = sum(1 for r in results if r.status == "skipped")
    fa = sum(1 for r in results if r.status == "failed")
    print(f"\n{'=' * 40}")
    print(f"  Result: OK={ok}  SKIP={sk}  FAIL={fa}")
    print(f"  Files at: {RAW}")
    print(f"{'=' * 40}")
    if fa:
        print("\n  Failed:")
        for r in results:
            if r.status == "failed":
                print(f"    {r.url[:60]}")
                print(f"    reason: {r.error}")


def main():
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
