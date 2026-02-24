#!/usr/bin/env python3
"""数据分析工具"""
import argparse
import json
import sys
from pathlib import Path

def load_data(file_path):
    """加载数据文件"""
    path = Path(file_path)
    if not path.exists():
        print(f"❌ 文件不存在: {file_path}")
        sys.exit(1)
    
    suffix = path.suffix.lower()
    try:
        import pandas as pd
        if suffix == ".csv":
            return pd.read_csv(path)
        elif suffix == ".json":
            return pd.read_json(path)
        elif suffix in [".xlsx", ".xls"]:
            return pd.read_excel(path)
        elif suffix == ".parquet":
            return pd.read_parquet(path)
        else:
            return pd.read_csv(path)
    except ImportError:
        print("❌ 需要安装 pandas: pip install pandas")
        sys.exit(1)

def cmd_info(args):
    """文件基本信息"""
    df = load_data(args.file)
    print(f"📄 文件: {args.file}")
    print(f"   行数: {len(df):,}")
    print(f"   列数: {len(df.columns)}")
    print(f"   大小: {Path(args.file).stat().st_size / 1024:.1f} KB")
    print()
    print("📋 列信息:")
    for col in df.columns:
        dtype = str(df[col].dtype)
        nulls = df[col].isnull().sum()
        print(f"   {col:20s} {dtype:12s} (空值: {nulls})")

def cmd_head(args):
    """查看前N行"""
    df = load_data(args.file)
    print(df.head(args.n).to_string())

def cmd_stats(args):
    """统计摘要"""
    df = load_data(args.file)
    print("📊 统计摘要:")
    print(df.describe().to_string())

def cmd_query(args):
    """SQL查询"""
    try:
        import pandasql as ps
    except ImportError:
        print("❌ 需要安装 pandasql: pip install pandasql")
        return
    df = load_data(args.file)
    result = ps.sqldf(args.sql, {"df": df})
    print(result.to_string())
    print(f"\n({len(result)} 行)")

def cmd_plot(args):
    """绑制图表"""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("❌ 需要安装 matplotlib: pip install matplotlib")
        return
    
    df = load_data(args.file)
    plt.figure(figsize=(10, 6))
    
    if args.type == "line":
        plt.plot(df[args.x], df[args.y])
    elif args.type == "bar":
        plt.bar(df[args.x], df[args.y])
    elif args.type == "scatter":
        plt.scatter(df[args.x], df[args.y])
    elif args.type == "hist":
        plt.hist(df[args.x], bins=30)
    elif args.type == "pie":
        plt.pie(df[args.y], labels=df[args.x], autopct="%1.1f%%")
    
    plt.xlabel(args.x)
    plt.ylabel(args.y if args.y else "")
    plt.title(f"{args.type.capitalize()}: {args.x} vs {args.y or ''}")
    plt.tight_layout()
    plt.savefig(args.output, dpi=150)
    print(f"✅ 图表已保存: {args.output}")

def cmd_convert(args):
    """格式转换"""
    df = load_data(args.input)
    out = Path(args.output)
    suffix = out.suffix.lower()
    
    if suffix == ".csv":
        df.to_csv(out, index=False)
    elif suffix == ".json":
        df.to_json(out, orient="records", force_ascii=False, indent=2)
    elif suffix == ".xlsx":
        df.to_excel(out, index=False)
    elif suffix == ".parquet":
        df.to_parquet(out, index=False)
    
    print(f"✅ 转换完成: {args.input} → {args.output}")

def cmd_merge(args):
    """合并文件"""
    import pandas as pd
    dfs = [load_data(f) for f in args.files]
    
    if args.on:
        result = dfs[0]
        for df in dfs[1:]:
            result = pd.merge(result, df, on=args.on, how=args.how)
    else:
        result = pd.concat(dfs, ignore_index=True)
    
    result.to_csv(args.output, index=False)
    print(f"✅ 合并完成: {len(result)} 行 → {args.output}")

def cmd_pivot(args):
    """透视表"""
    df = load_data(args.file)
    pivot = df.pivot_table(
        index=args.index,
        columns=args.columns if args.columns else None,
        values=args.values,
        aggfunc=args.aggfunc
    )
    print(pivot.to_string())

def cmd_describe(args):
    """单列详细分析"""
    df = load_data(args.file)
    col = args.column
    
    if col not in df.columns:
        print(f"❌ 列不存在: {col}")
        return
    
    s = df[col]
    print(f"📊 列分析: {col}")
    print(f"   类型: {s.dtype}")
    print(f"   非空: {s.count():,}")
    print(f"   空值: {s.isnull().sum()}")
    print(f"   唯一: {s.nunique()}")
    
    if s.dtype in ["int64", "float64"]:
        print(f"   最小: {s.min()}")
        print(f"   最大: {s.max()}")
        print(f"   均值: {s.mean():.2f}")
        print(f"   中位: {s.median():.2f}")
        print(f"   标准差: {s.std():.2f}")
    else:
        print(f"   最常见:")
        for val, cnt in s.value_counts().head(5).items():
            print(f"     {val}: {cnt}")

def main():
    parser = argparse.ArgumentParser(description="数据分析工具")
    sub = parser.add_subparsers(dest="cmd")
    
    p = sub.add_parser("info")
    p.add_argument("--file", "-f", required=True)
    
    p = sub.add_parser("head")
    p.add_argument("--file", "-f", required=True)
    p.add_argument("-n", type=int, default=10)
    
    p = sub.add_parser("stats")
    p.add_argument("--file", "-f", required=True)
    
    p = sub.add_parser("query")
    p.add_argument("--file", "-f", required=True)
    p.add_argument("--sql", "-s", required=True)
    
    p = sub.add_parser("plot")
    p.add_argument("--file", "-f", required=True)
    p.add_argument("--x", required=True)
    p.add_argument("--y", default="")
    p.add_argument("--type", "-t", default="line", choices=["line","bar","scatter","hist","pie"])
    p.add_argument("--output", "-o", default="/root/downloads/chart.png")
    
    p = sub.add_parser("convert")
    p.add_argument("--input", "-i", required=True)
    p.add_argument("--output", "-o", required=True)
    
    p = sub.add_parser("merge")
    p.add_argument("--files", nargs="+", required=True)
    p.add_argument("--output", "-o", required=True)
    p.add_argument("--on", default="")
    p.add_argument("--how", default="outer", choices=["inner","outer","left","right"])
    
    p = sub.add_parser("pivot")
    p.add_argument("--file", "-f", required=True)
    p.add_argument("--index", required=True)
    p.add_argument("--columns", default="")
    p.add_argument("--values", required=True)
    p.add_argument("--aggfunc", default="sum")
    
    p = sub.add_parser("describe")
    p.add_argument("--file", "-f", required=True)
    p.add_argument("--column", "-c", required=True)
    
    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        return
    
    cmds = {
        "info": cmd_info, "head": cmd_head, "stats": cmd_stats,
        "query": cmd_query, "plot": cmd_plot, "convert": cmd_convert,
        "merge": cmd_merge, "pivot": cmd_pivot, "describe": cmd_describe,
    }
    cmds[args.cmd](args)

if __name__ == "__main__":
    main()
