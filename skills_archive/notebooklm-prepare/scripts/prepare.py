import argparse
import json
import re
import shutil
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field

BASE = Path("/root/workspace/wechat_articles")
RAW = BASE / "raw"
ARCHIVE = BASE / "archive"
ARCHIVE.mkdir(parents=True, exist_ok=True)


@dataclass
class Art:
    filepath: Path = None
    title: str = ""
    author: str = ""
    date: str = ""
    account: str = ""
    url: str = ""
    content: str = ""
    words: int = 0
    images: int = 0
    has_fm: bool = False
    score: float = 0.0
    issues: list = field(default_factory=list)


def parse(fp):
    txt = fp.read_text(encoding="utf-8")
    a = Art(filepath=fp, content=txt)
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', txt, re.DOTALL)
    if m:
        a.has_fm = True
        fm = m.group(1)
        for k, at in [
            ("title", "title"), ("author", "author"),
            ("date", "date"), ("account", "account"),
            ("url", "url")
        ]:
            mm = re.search(
                rf'^{k}:\s*"?([^"\n]+)"?\s*$', fm, re.MULTILINE
            )
            if mm:
                setattr(a, at, mm.group(1).strip())
    body = txt[m.end():] if m else txt
    a.words = (
        len(re.findall(r'[\u4e00-\u9fff]', body))
        + len(re.findall(r'[a-zA-Z]+', body))
    )
    a.images = len(re.findall(r'!\[', body))
    return a


def check(a):
    iss = []
    s = 100.0
    if not a.has_fm:
        iss.append("NO front matter")
        s -= 30
    else:
        if not a.title:
            iss.append("NO title")
            s -= 15
        if not a.date:
            iss.append("NO date (critical for timeline)")
            s -= 15
        elif not re.match(r'\d{4}-\d{2}-\d{2}', a.date):
            iss.append(f"bad date: {a.date}")
            s -= 5
        if not a.author:
            iss.append("no author")
            s -= 5
        if not a.url:
            iss.append("no url")
            s -= 5
    if a.words < 50:
        iss.append(f"too short ({a.words}w)")
        s -= 25
    elif a.words < 200:
        iss.append(f"short ({a.words}w)")
        s -= 10
    broken = re.findall(r'!\[[^\]]*\]\(\s*\)', a.content)
    if broken:
        iss.append(f"{len(broken)} broken images")
        s -= 10
    for kw in [
        "预览时标签不可点", "微信扫一扫",
        "喜欢此内容的人还喜欢"
    ]:
        if kw in a.content:
            iss.append(f"noise: {kw}")
            s -= 3
    a.score = max(0, s)
    a.issues = iss
    return a


class Archiver:
    def load(self, df=None, dt=None, kws=None):
        fs = sorted(RAW.glob("*.md"))
        if not fs:
            print(
                f"[WARN] {RAW} is empty - "
                "download articles first with wechat-download"
            )
            return []
        arts = []
        for f in fs:
            a = check(parse(f))
            if df and a.date and a.date < df:
                continue
            if dt and a.date and a.date > dt:
                continue
            if kws and not any(k in a.content for k in kws):
                continue
            arts.append(a)
        return arts

    def archive(self, arts):
        if not arts:
            print("nothing to archive")
            return None
        n = len(sorted(ARCHIVE.glob("batch_*"))) + 1
        nm = f"batch_{n:03d}"
        bd = ARCHIVE / nm
        bd.mkdir(parents=True)
        print(f"\nCreating: {nm} ({len(arts)} articles)")
        arts.sort(key=lambda a: a.date or "9999")

        items = []
        for i, a in enumerate(arts, 1):
            sf = re.sub(r'[<>:"/\\|?*]', '', a.title)[:40]
            fn = f"{i:03d}_{sf or 'untitled'}.md"
            shutil.copy2(a.filepath, bd / fn)
            items.append({
                "index": i,
                "filename": fn,
                "title": a.title,
                "author": a.author,
                "date": a.date,
                "account": a.account,
                "words": a.words,
                "images": a.images,
                "quality": a.score,
                "issues": a.issues,
                "original": a.filepath.name
            })

        mf = {
            "batch": nm,
            "created": datetime.now().isoformat(),
            "total_articles": len(arts),
            "date_range": {
                "from": arts[0].date,
                "to": arts[-1].date
            },
            "total_words": sum(a.words for a in arts),
            "avg_quality": round(
                sum(a.score for a in arts) / len(arts), 1
            ),
            "articles": items
        }
        (bd / "manifest.json").write_text(
            json.dumps(mf, indent=2, ensure_ascii=False)
        )

        lines = [
            f"# {nm} - NotebookLM Upload Guide", "",
            f"- Articles: {mf['total_articles']}",
            f"- Range: {mf['date_range']['from']} ~ "
            f"{mf['date_range']['to']}",
            f"- Words: {mf['total_words']:,}",
            f"- Quality: {mf['avg_quality']}/100", "",
            "## Upload Steps", "",
            "1. Open NotebookLM",
            "2. Add Source -> Upload",
            "3. Select numbered .md files", "",
            "| # | Title | Date | Words | Q |",
            "|---|-------|------|-------|---|"
        ]
        for it in items:
            q = it["quality"]
            t = "OK" if q >= 80 else "WARN" if q >= 60 else "BAD"
            lines.append(
                f"| {it['index']} "
                f"| {it['title'][:25]} "
                f"| {it['date']} "
                f"| {it['words']} "
                f"| {t} {q:.0f} |"
            )
        iss_all = [
            (it["filename"], i)
            for it in items
            for i in it.get("issues", [])
        ]
        if iss_all:
            lines.extend(["", "## Issues", ""])
            for fn, iss in iss_all:
                lines.append(f"- **{fn}**: {iss}")
        (bd / "README.md").write_text("\n".join(lines))

        if len(arts) <= 20:
            mg = [
                "---",
                f'title: "WeChat Collection"',
                f"date: {datetime.now().strftime('%Y-%m-%d')}",
                f"total: {len(arts)}",
                "---", ""
            ]
            for a in arts:
                mg.extend(["=" * 60, "", a.content, ""])
            (bd / "_MERGED.md").write_text(
                "\n".join(mg), encoding="utf-8"
            )

        print(f"  [OK] {bd}")
        return bd


def main():
    pa = argparse.ArgumentParser(
        description="Prepare articles for NotebookLM"
    )
    pa.add_argument(
        "--list", "-l", action="store_true",
        help="List downloaded articles"
    )
    pa.add_argument(
        "--check", "-c", action="store_true",
        help="Quality check"
    )
    pa.add_argument(
        "--archive", "-a", action="store_true",
        help="Create archive batch"
    )
    pa.add_argument(
        "--batches", "-b", action="store_true",
        help="List existing batches"
    )
    pa.add_argument("--from", dest="df", help="Start date")
    pa.add_argument("--to", dest="dt", help="End date")
    pa.add_argument(
        "--keyword", "-k", nargs="+",
        help="Keyword filter"
    )
    a = pa.parse_args()
    ar = Archiver()

    if a.list:
        arts = ar.load(a.df, a.dt, a.keyword)
        if not arts:
            print("No articles found")
            return
        print(f"\n  Articles: {len(arts)}\n")
        print(
            f"  {'#':>4}  {'Date':<12} "
            f"{'Words':>6}  {'Imgs':>4}  Title"
        )
        print(
            f"  {'---':>4}  {'---':<12} "
            f"{'---':>6}  {'---':>4}  ---"
        )
        for i, x in enumerate(arts, 1):
            print(
                f"  {i:>4}  "
                f"{x.date or '????-??-??':<12} "
                f"{x.words:>6}  {x.images:>4}  "
                f"{x.title[:35]}"
            )
        total_w = sum(x.words for x in arts)
        total_i = sum(x.images for x in arts)
        print(f"\n  Total: {total_w:,} words, {total_i} images")
        return

    if a.check:
        arts = ar.load()
        if not arts:
            return
        print(f"\n  Quality: {len(arts)} articles\n")
        g = w = b = 0
        for x in arts:
            if x.score >= 80:
                t = "GOOD"; g += 1
            elif x.score >= 60:
                t = "WARN"; w += 1
            else:
                t = " BAD"; b += 1
            print(f"  [{t} {x.score:3.0f}] {x.title[:35]}")
            for iss in x.issues:
                print(f"            -> {iss}")
        print(f"\n  GOOD={g}  WARN={w}  BAD={b}")
        return

    if a.batches:
        bs = sorted(ARCHIVE.glob("batch_*"))
        if not bs:
            print("No batches yet")
            return
        print(f"\n  Batches: {len(bs)}\n")
        for b in bs:
            mp = b / "manifest.json"
            if mp.exists():
                m = json.loads(mp.read_text())
                print(
                    f"  {b.name}: "
                    f"{m['total_articles']} articles, "
                    f"{m['date_range']['from']}~"
                    f"{m['date_range']['to']}, "
                    f"q={m['avg_quality']}"
                )
            else:
                cnt = len(list(b.glob('*.md')))
                print(f"  {b.name}: {cnt} files")
        return

    if a.archive:
        arts = ar.load(a.df, a.dt, a.keyword)
        if not arts:
            return
        bd = ar.archive(arts)
        if bd:
            print(f"\n  Done. Upload .md files from:")
            print(f"  {bd}")
        return

    pa.print_help()


if __name__ == "__main__":
    main()
