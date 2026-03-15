"""
ZsXq PDF Downloader - 批量下载知识星球 PDF 文件
用法:
  python3 download.py --set-token "TOKEN" --group "GROUP_ID"
  python3 download.py
  python3 download.py --status
  python3 download.py --dir /custom/path
"""

import argparse
import json
import os
import re
import sys
import time
import random
from pathlib import Path
from datetime import datetime

try:
    import requests
except ImportError:
    os.system("pip3 install requests -q")
    import requests

# ============================================================
# 路径
# ============================================================
BASE = Path("/root/workspace/zsxq_downloads")
CONFIG_FILE = BASE / "config.json"
LOG_FILE = BASE / "download_log.json"

BASE.mkdir(parents=True, exist_ok=True)

# ============================================================
# API 配置
# ============================================================
API_BASE = "https://api.zsxq.com/v2"

HEADERS_TEMPLATE = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://wx.zsxq.com",
    "Referer": "https://wx.zsxq.com/",
    "X-Request-Id": "",
    "X-Signature": "",
    "X-Version": "2.61.0",
}


# ============================================================
# 配置管理
# ============================================================
class Config:
    @staticmethod
    def save(token: str, group_id: str, download_dir: str = None):
        data = {
            "token": token,
            "group_id": group_id,
            "download_dir": download_dir or str(BASE / "pdfs"),
            "updated": datetime.now().isoformat(),
        }
        CONFIG_FILE.write_text(
            json.dumps(data, indent=2, ensure_ascii=False)
        )
        print(f"[OK] 配置已保存 -> {CONFIG_FILE}")
        print(f"     Token: {token[:10]}...{token[-6:]}")
        print(f"     Group: {group_id}")
        print(f"     Dir:   {data['download_dir']}")

    @staticmethod
    def load() -> dict:
        if not CONFIG_FILE.exists():
            return {}
        return json.loads(CONFIG_FILE.read_text())

    @staticmethod
    def is_valid() -> bool:
        cfg = Config.load()
        return bool(cfg.get("token") and cfg.get("group_id"))


# ============================================================
# 下载日志
# ============================================================
class DLog:
    @staticmethod
    def load() -> dict:
        if LOG_FILE.exists():
            return json.loads(LOG_FILE.read_text())
        return {
            "downloads": [],
            "stats": {"total": 0, "success": 0, "skipped": 0, "failed": 0}
        }

    @staticmethod
    def save(data: dict):
        LOG_FILE.write_text(
            json.dumps(data, indent=2, ensure_ascii=False)
        )

    @staticmethod
    def record(filename: str, status: str, file_id: str = ""):
        log = DLog.load()
        log["downloads"].append({
            "filename": filename,
            "file_id": file_id,
            "status": status,
            "time": datetime.now().isoformat(),
        })
        log["stats"]["total"] += 1
        if status == "success":
            log["stats"]["success"] += 1
        elif status == "skipped":
            log["stats"]["skipped"] += 1
        else:
            log["stats"]["failed"] += 1
        DLog.save(log)


# ============================================================
# 文件名清理
# ============================================================
def sanitize_filename(name: str) -> str:
    """移除文件名中的非法字符"""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)
    name = re.sub(r'\s+', ' ', name).strip()
    if len(name) > 200:
        base, ext = os.path.splitext(name)
        name = base[:200] + ext
    return name


# ============================================================
# 核心下载器
# ============================================================
class ZsxqDownloader:
    def __init__(self, token: str, group_id: str, download_dir: str):
        self.token = token
        self.group_id = group_id
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update(HEADERS_TEMPLATE)
        self.session.cookies.set(
            "zsxq_access_token", token,
            domain=".zsxq.com"
        )

    def get_file_list(self) -> list:
        """获取所有 PDF 文件列表（处理分页）"""
        all_files = []
        page = 1
        end_time = ""

        print(f"\n[1] 获取文件列表...")

        while True:
            url = (
                f"{API_BASE}/groups/{self.group_id}/files"
                f"?count=20&sort=create_time"
            )
            if end_time:
                url += f"&end_time={end_time}"

            print(f"  [page {page}] 请求中...")

            try:
                resp = self.session.get(url, timeout=15)
                if resp.status_code == 401:
                    print("  [ERROR] Token 无效或已过期，请重新设置")
                    return []
                if resp.status_code != 200:
                    print(f"  [ERROR] HTTP {resp.status_code}")
                    break

                data = resp.json()

                if not data.get("succeeded"):
                    error_msg = data.get("resp_data", {}).get(
                        "error_msg", "未知错误"
                    )
                    print(f"  [ERROR] API 返回失败: {error_msg}")
                    break

                resp_data = data.get("resp_data", {})
                files = resp_data.get("files", [])

                if not files:
                    print(f"  [page {page}] 没有更多文件")
                    break

                # 筛选 PDF
                for f in files:
                    file_info = f.get("file", f)
                    name = file_info.get("name", "")
                    if name.lower().endswith(".pdf"):
                        all_files.append({
                            "file_id": str(
                                file_info.get("file_id", "")
                            ),
                            "name": name,
                            "size": file_info.get("size", 0),
                            "create_time": f.get("create_time", ""),
                        })

                total_in_page = len(files)
                pdf_in_page = sum(
                    1 for f in files
                    if (f.get("file", f).get("name", ""))
                    .lower().endswith(".pdf")
                )
                print(
                    f"  [page {page}] "
                    f"获取 {total_in_page} 个文件, "
                    f"其中 {pdf_in_page} 个 PDF"
                )

                # 分页：取最后一个文件的时间
                if total_in_page < 20:
                    break

                last_time = files[-1].get("create_time", "")
                if last_time and last_time != end_time:
                    end_time = last_time
                else:
                    break

                page += 1
                time.sleep(random.uniform(1, 2))

            except requests.exceptions.Timeout:
                print(f"  [WARN] page {page} 超时，重试...")
                time.sleep(3)
                continue
            except Exception as e:
                print(f"  [ERROR] {e}")
                break

        print(f"\n  共找到 {len(all_files)} 个 PDF 文件")
        return all_files

    def get_download_url(self, file_id: str) -> str:
        """获取文件的真实下载链接"""
        url = f"{API_BASE}/files/{file_id}/download_url"

        try:
            resp = self.session.get(url, timeout=15)
            if resp.status_code != 200:
                print(f"    [ERROR] 获取下载链接失败: HTTP {resp.status_code}")
                return ""

            data = resp.json()
            if data.get("succeeded"):
                return data.get("resp_data", {}).get("download_url", "")
            else:
                error = data.get("resp_data", {}).get(
                    "error_msg", "未知"
                )
                print(f"    [ERROR] {error}")
                return ""

        except Exception as e:
            print(f"    [ERROR] {e}")
            return ""

    def download_file(self, download_url: str, filename: str) -> bool:
        """下载文件到本地"""
        filepath = self.download_dir / filename

        try:
            resp = self.session.get(
                download_url, stream=True, timeout=120
            )
            if resp.status_code != 200:
                print(
                    f"    [ERROR] 下载失败: HTTP {resp.status_code}"
                )
                return False

            total_size = int(resp.headers.get("content-length", 0))
            downloaded = 0

            with open(filepath, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

            if total_size > 0 and downloaded < total_size * 0.9:
                print(
                    f"    [WARN] 文件不完整: "
                    f"{downloaded}/{total_size} bytes"
                )
                filepath.unlink(missing_ok=True)
                return False

            size_mb = downloaded / 1024 / 1024
            print(f"    [OK] {size_mb:.1f} MB")
            return True

        except Exception as e:
            print(f"    [ERROR] {e}")
            filepath.unlink(missing_ok=True)
            return False

    def run(self):
        """执行完整下载流程"""
        print("=" * 55)
        print("  ZsXq PDF Downloader")
        print(f"  Group: {self.group_id}")
        print(f"  Dir:   {self.download_dir}")
        print("=" * 55)

        # Step 1: 获取文件列表
        files = self.get_file_list()
        if not files:
            print("\n没有找到 PDF 文件，请检查 Token 和 Group ID")
            return

        # Step 2: 逐个下载
        print(f"\n[2] 开始下载 {len(files)} 个 PDF 文件...\n")

        success = 0
        skipped = 0
        failed = 0

        for i, f in enumerate(files, 1):
            name = sanitize_filename(f["name"])
            file_id = f["file_id"]
            filepath = self.download_dir / name

            print(f"[{i}/{len(files)}] {name}")

            # 跳过已存在
            if filepath.exists():
                size_mb = filepath.stat().st_size / 1024 / 1024
                print(f"    [SKIP] 已存在 ({size_mb:.1f} MB)")
                skipped += 1
                DLog.record(name, "skipped", file_id)
                continue

            # 获取下载链接
            print(f"    获取下载链接...")
            download_url = self.get_download_url(file_id)
            if not download_url:
                failed += 1
                DLog.record(name, "failed", file_id)
                continue

            # 下载
            print(f"    下载中...")
            if self.download_file(download_url, name):
                success += 1
                DLog.record(name, "success", file_id)
            else:
                failed += 1
                DLog.record(name, "failed", file_id)

            # 防封：随机等待
            if i < len(files):
                wait = random.uniform(2, 5)
                print(f"    等待 {wait:.0f}s...")
                time.sleep(wait)

        # Step 3: 汇总
        print(f"\n{'=' * 55}")
        print(f"  完成！")
        print(f"  成功: {success}")
        print(f"  跳过: {skipped}")
        print(f"  失败: {failed}")
        print(f"  保存: {self.download_dir}")
        print(f"{'=' * 55}")


# ============================================================
# CLI
# ============================================================
def main():
    parser = argparse.ArgumentParser(
        description="ZsXq PDF Downloader"
    )
    parser.add_argument(
        "--set-token", dest="token",
        help="设置 zsxq_access_token"
    )
    parser.add_argument(
        "--group",
        help="设置 group_id"
    )
    parser.add_argument(
        "--dir",
        help="下载目录 (默认 /root/workspace/zsxq_downloads/pdfs)"
    )
    parser.add_argument(
        "--status", action="store_true",
        help="查看下载状态"
    )

    args = parser.parse_args()

    # 设置配置
    if args.token or args.group:
        cfg = Config.load()
        token = args.token or cfg.get("token", "")
        group = args.group or cfg.get("group_id", "")
        dl_dir = args.dir or cfg.get(
            "download_dir", str(BASE / "pdfs")
        )

        if not token:
            print("[ERROR] 缺少 token，请使用 --set-token")
            sys.exit(1)
        if not group:
            print("[ERROR] 缺少 group_id，请使用 --group")
            sys.exit(1)

        Config.save(token, group, dl_dir)
        return

    # 查看状态
    if args.status:
        cfg = Config.load()
        log = DLog.load()
        stats = log.get("stats", {})

        print(f"\n=== ZsXq Download Status ===")
        print(
            f"  token:   "
            f"{'YES' if cfg.get('token') else 'NOT SET'}"
        )
        print(
            f"  group:   "
            f"{cfg.get('group_id', 'NOT SET')}"
        )
        print(
            f"  dir:     "
            f"{cfg.get('download_dir', 'NOT SET')}"
        )
        print(f"  total:   {stats.get('total', 0)}")
        print(f"  success: {stats.get('success', 0)}")
        print(f"  skipped: {stats.get('skipped', 0)}")
        print(f"  failed:  {stats.get('failed', 0)}")

        dl_dir = Path(cfg.get("download_dir", ""))
        if dl_dir.exists():
            pdfs = list(dl_dir.glob("*.pdf"))
            print(f"  files:   {len(pdfs)} PDFs on disk")

        downloads = log.get("downloads", [])
        if downloads:
            print(f"\n  Recent:")
            for d in downloads[-5:]:
                icon = (
                    "OK" if d["status"] == "success"
                    else "SKIP" if d["status"] == "skipped"
                    else "FAIL"
                )
                print(f"    [{icon}] {d['filename']}")
        return

    # 执行下载
    if not Config.is_valid():
        print("=" * 55)
        print("[ERROR] 未配置 Token 和 Group ID")
        print("")
        print("  设置方法：")
        print(
            "  python3 download.py "
            '--set-token "YOUR_TOKEN" '
            '--group "YOUR_GROUP_ID"'
        )
        print("")
        print("  获取方法：")
        print("  1. 打开 https://wx.zsxq.com/ 并登录")
        print("  2. F12 -> Network -> 找 api.zsxq.com 请求")
        print(
            "  3. Cookie 中的 zsxq_access_token 就是 TOKEN"
        )
        print("  4. URL 中的 groups/NNNNN 就是 GROUP_ID")
        print("=" * 55)
        sys.exit(1)

    cfg = Config.load()
    dl_dir = args.dir or cfg.get(
        "download_dir", str(BASE / "pdfs")
    )

    downloader = ZsxqDownloader(
        token=cfg["token"],
        group_id=cfg["group_id"],
        download_dir=dl_dir,
    )
    downloader.run()


if __name__ == "__main__":
    main()
