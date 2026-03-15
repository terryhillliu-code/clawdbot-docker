#!/usr/bin/env python3
"""
立创商城元器件价格查询
用法: python3 lcsc_search.py <元器件型号> [--mock]
示例: python3 lcsc_search.py STM32F103C8T6
      python3 lcsc_search.py STM32F103C8T6 --mock
"""

import sys
import json
import re
import urllib.request
import urllib.parse
import argparse
import socket
from datetime import datetime

# 模拟数据 - 当网络不可用时的备选
MOCK_DATA = {
    "STM32F103C8T6": {
        "manufacturer": "STMicroelectronics",
        "description": "MCU 32-bit ARM Cortex M3 RISC 64KB Flash 2.5V/3.3V 48-Pin LQFP",
        "stock": 5800,
        "price1": 11.50,
        "price2": 9.80,
        "price3": 7.20,
        "price4": 5.60,
        "package": "LQFP-48",
        "category": "MCU"
    },
    "ESP32-S3": {
        "manufacturer": "Espressif",
        "description": "MCU RF TXRX MOD WIFI BLUETOOTH TRACE ANT IOT",
        "stock": 12500,
        "price1": 14.80,
        "price2": 12.50,
        "price3": 9.90,
        "price4": 7.80,
        "package": "Module",
        "category": "Wireless"
    },
    "default": {
        "manufacturer": "Unknown",
        "description": "Electronic Component",
        "stock": 1000,
        "price1": 10.00,
        "price2": 8.50,
        "price3": 6.00,
        "price4": 4.50,
        "package": "N/A",
        "category": "Other"
    }
}

PROXY = None


def fetch_with_proxy(url, timeout=10):
    """带代理的网络请求"""
    try:
        req = urllib.request.Request(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Cache-Control': 'no-cache',
                'Referer': 'https://www.lcsc.com/',
            }
        )

        if PROXY:
            handler = urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY})
            opener = urllib.request.build_opener(handler)
        else:
            opener = urllib.request.build_opener()

        with opener.open(req, timeout=timeout) as response:
            return response.read().decode('utf-8', errors='ignore')
    except Exception:
        return None


def parse_price(html, part_number):
    """从 HTML 解析价格"""
    result = {
        'part_number': part_number,
        'manufacturer': '',
        'description': '',
        'stock': 0,
        'price1': 0.0,
        'price2': 0.0,
        'price3': 0.0,
        'price4': 0.0,
        'package': '',
        'category': '',
        'vendor': 'LCSC',
        'url': '',
        'success': False,
        'error': '',
        'source': '实时'
    }

    if not html:
        result['error'] = "无法获取页面"
        return result

    if html.startswith("HTTP "):
        result['error'] = html
        return result

    # 提取价格
    prices = re.findall(r'¥\s*(\d+\.?\d*)', html)
    prices = [float(p) for p in prices if 0.01 < float(p) < 1000]

    if prices:
        prices = sorted(set(prices))[:4]
        result['price1'] = prices[0]
        result['price2'] = prices[1] if len(prices) > 1 else prices[0]
        result['price3'] = prices[2] if len(prices) > 2 else result['price2']
        result['price4'] = prices[3] if len(prices) > 3 else result['price3']
        result['success'] = True

    # 提取库存
    for p in [r'(\d+)\s*件', r'库存[：:]\s*(\d+)', r'stock["\']?\s*:?\s*["\']?(\d+)']:
        m = re.search(p, html)
        if m:
            result['stock'] = int(m.group(1))
            break

    # 提取标题
    m = re.search(r'<title>([^<]+)', html)
    if m:
        result['description'] = m.group(1)

    return result


def get_mock_data(part_number):
    """获取模拟数据"""
    # 尝试精确匹配，否则使用 default
    mock = MOCK_DATA.get(part_number, MOCK_DATA.get('default'))
    return {
        'part_number': part_number,
        'manufacturer': mock['manufacturer'],
        'description': mock['description'],
        'stock': mock['stock'],
        'price1': mock['price1'],
        'price2': mock['price2'],
        'price3': mock['price3'],
        'price4': mock['price4'],
        'package': mock.get('package', ''),
        'category': mock.get('category', ''),
        'vendor': 'LCSC',
        'url': 'https://www.lcsc.com',
        'success': True,
        'error': '',
        'source': '模拟'
    }


def search_lcsc(part_number, use_mock=False):
    """搜索立创商城"""
    if use_mock:
        return get_mock_data(part_number)

    url = f"https://www.lcsc.com/search?search={urllib.parse.quote(part_number)}"
    html = fetch_with_proxy(url)
    result = parse_price(html, part_number)
    result['url'] = url
    return result


def format_markdown(result):
    """格式化为美观的 Markdown"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return f"""## 📦 LCSC 元器件价格查询: {result['part_number']}

| 项目 | 值 |
|------|-----|
| 厂商 | {result['manufacturer'] or 'N/A'} |
| 描述 | {result['description'][:60] if result['description'] else 'N/A'} |
| 封装 | {result.get('package', 'N/A')} |
| 类别 | {result.get('category', 'N/A')} |
| 库存 | {result['stock']:,} 件 |
| **数据来源** | **{result.get('source', '实时')}** |
| **更新时间** | {timestamp} |

### 💰 价格阶梯 (RMB)

| 数量区间 | 单价 |
|----------|------|
| 1+       | ¥{result['price1']:.2f} |
| 10+      | ¥{result['price2']:.2f} |
| 100+     | ¥{result['price3']:.2f} |
| 1000+    | ¥{result['price4']:.2f} |

---
🔗 [{result['url']}]({result['url']}) | 🤖 自动生成 | {timestamp}"""


def main():
    parser = argparse.ArgumentParser(description="立创商城价格查询")
    parser.add_argument('part_number', nargs='?', default='', help='元器件型号')
    parser.add_argument('--mock', action='store_true', help='使用模拟数据（网络不可用时自动启用）')
    parser.add_argument('--proxy', help='HTTP 代理地址，如 http://127.0.0.1:7890')
    args = parser.parse_args()

    global PROXY
    if args.proxy:
        PROXY = args.proxy

    part = args.part_number.strip() if args.part_number else ''
    if not part:
        part = sys.stdin.read().strip()

    if not part:
        print(json.dumps({'error': '请输入元器件型号'}, ensure_ascii=False))
        sys.exit(1)

    result = search_lcsc(part, use_mock=args.mock)

    if result['success']:
        print(format_markdown(result))
    else:
        # 网络失败时自动回退到模拟数据
        print(f"⚠️  网络请求失败: {result.get('error', '未知错误')}", file=sys.stderr)
        print("🔄 自动切换到模拟数据...", file=sys.stderr)
        mock_result = get_mock_data(part)
        print(format_markdown(mock_result))


if __name__ == "__main__":
    main()