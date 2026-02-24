#!/usr/bin/env python3
"""
多 Agent 工作流编排器 v4.0

变更：
- news/daily 工作流改为调用 tanwei-bot（RSS 源更稳定）
- market/crypto/system 保持原有逻辑
- 钉钉推送在宿主机直推
"""
import subprocess
import json
import datetime
import sys
import os
import time
import hmac
import hashlib
import base64
import urllib.request
import urllib.parse

# ========== 配置 ==========
CONTAINER = "clawdbot"
LOG_FILE = os.path.expanduser("~/logs/orchestrator.log")
TANWEI_BOT_DIR = os.path.expanduser("~/tanwei-bot")
TANWEI_VENV_PYTHON = os.path.join(TANWEI_BOT_DIR, "venv", "bin", "python3")

def _load_env():
    env_file = os.path.join(TANWEI_BOT_DIR, ".env")
    env = {}
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip()
    return env

_ENV = _load_env()
DINGTALK_WEBHOOK = _ENV.get("DINGTALK_WEBHOOK", "")
DINGTALK_SECRET = _ENV.get("DINGTALK_SECRET", "")

AGENTS = {
    "zhiwei":  {"id": "main",         "role": "项目经理"},
    "tanwei":  {"id": "researcher",   "role": "情报分析师"},
    "zhuwei":  {"id": "developer",    "role": "全栈工程师"},
    "tongwei": {"id": "operator",     "role": "客户运营"},
}

# ========== 工具函数 ==========
def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

def call_agent(agent_key, message, timeout=180):
    cfg = AGENTS[agent_key]
    session_id = f"orch-{agent_key}-{int(time.time())}"
    cmd = [
        "docker", "exec", CONTAINER,
        "openclaw", "agent",
        "--agent", cfg["id"],
        "--local",
        "--session-id", session_id,
        "--message", message,
    ]
    log(f"→ 调用 {agent_key}({cfg['role']})")
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        output = result.stdout.strip()
        if result.returncode != 0:
            log(f"✗ {agent_key} 失败: {result.stderr[:200]}")
            return None
        log(f"✓ {agent_key} 完成 ({len(output)} 字符)")
        return output
    except subprocess.TimeoutExpired:
        log(f"✗ {agent_key} 超时 ({timeout}s)")
        return None
    except Exception as e:
        log(f"✗ {agent_key} 异常: {e}")
        return None

def call_script(script_path, args="", timeout=60):
    cmd = f"docker exec {CONTAINER} python3 {script_path} {args}"
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0:
            return result.stdout.strip()
        log(f"脚本失败: {script_path} → {result.stderr[:100]}")
        return None
    except subprocess.TimeoutExpired:
        log(f"脚本超时: {script_path}")
        return None

def call_tanwei_bot(workflow_name, timeout=300):
    """调用 tanwei-bot 执行工作流"""
    cmd = [
        TANWEI_VENV_PYTHON, "-m", "tanwei.cli", "run", workflow_name
    ]
    log(f"→ 调用 tanwei-bot: {workflow_name}")
    try:
        result = subprocess.run(
            cmd,
            capture_output=True, text=True, timeout=timeout,
            cwd=TANWEI_BOT_DIR,
            env={**os.environ, "VIRTUAL_ENV": os.path.join(TANWEI_BOT_DIR, "venv")}
        )
        if result.returncode == 0:
            log(f"✓ tanwei-bot 完成: {workflow_name}")
            return True
        else:
            log(f"✗ tanwei-bot 失败: {result.stderr[:200]}")
            return False
    except subprocess.TimeoutExpired:
        log(f"✗ tanwei-bot 超时 ({timeout}s)")
        return False
    except Exception as e:
        log(f"✗ tanwei-bot 异常: {e}")
        return False

def send_dingtalk(title, content):
    """宿主机直接推送钉钉"""
    if not DINGTALK_WEBHOOK:
        log("✗ 钉钉 webhook 未配置")
        return False
    try:
        url = DINGTALK_WEBHOOK
        if DINGTALK_SECRET:
            timestamp = str(int(time.time() * 1000))
            string_to_sign = f"{timestamp}\n{DINGTALK_SECRET}"
            hmac_code = hmac.new(
                DINGTALK_SECRET.encode("utf-8"),
                string_to_sign.encode("utf-8"),
                digestmod=hashlib.sha256
            ).digest()
            sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
            url = f"{url}&timestamp={timestamp}&sign={sign}"

        payload = json.dumps({
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"## {title}\n\n{content}"
            }
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode())

        if result.get("errcode", 0) == 0:
            log(f"✓ 钉钉推送成功: {title}")
            return True
        else:
            log(f"✗ 钉钉返回错误: {result}")
            return False
    except Exception as e:
        log(f"✗ 钉钉推送异常: {e}")
        return False

# ========== 工作流 ==========

def workflow_news_intel():
    """新闻情报 → 调用 tanwei-bot（RSS源 + 双渠道推送）"""
    log("=== 启动新闻情报工作流（tanwei-bot 引擎）===")
    return call_tanwei_bot("news-intel")

def workflow_daily_report():
    """每日早报 → 调用 tanwei-bot"""
    log("=== 启动每日早报工作流（tanwei-bot 引擎）===")
    return call_tanwei_bot("daily-report")

def workflow_market(session="am"):
    """市场行情工作流"""
    log(f"=== 启动市场行情工作流 ({session}) ===")
    label = "开盘" if session == "am" else "收盘"

    market_data = call_script(
        "/root/workspace/skills/situation-report/sitrep.py", "markets"
    )
    if not market_data:
        log("市场数据采集失败")
        return False

    analysis = call_agent("zhiwei", f"""
请对以下市场数据生成{label}播报。

要求：
1. 主要指数涨跌一览（用列表格式）
2. 行情综合判断（2-3 句话）
3. 需要关注的异动和原因分析
4. 如有相关新闻链接，用 [标题](URL) 格式附上
5. 控制在 500 字内
6. 使用 Markdown 列表格式，禁止表格

输出格式：

## 📊 主要指数

- 📈 上证指数：xxxx（+x.xx%）
- 📉 深证成指：xxxx（-x.xx%）
（列出所有可用指数）

## 🔍 行情研判

2-3 句话的综合分析。

## ⚡ 异动关注

- 异动一：描述 + 可能原因
- 异动二：描述 + 可能原因

## 📌 后市关注

- 关注点一
- 关注点二

---数据---
{market_data[:2000]}
""", timeout=120)

    if not analysis or len(analysis) < 50:
        log("分析失败，跳过市场播报")
        return False

    today = datetime.datetime.now().strftime("%m月%d日")
    emoji = "🔔" if session == "am" else "🔕"
    title = f"{emoji} {today} 美股{label}播报"
    footer = f"\n\n---\n*AI 自动生成 · {datetime.datetime.now().strftime('%H:%M')}*"
    return send_dingtalk(title, analysis + footer)

def workflow_crypto():
    """加密货币工作流"""
    log("=== 启动加密货币工作流 ===")
    crypto_data = call_script(
        "/root/workspace/skills/situation-report/sitrep.py", "crypto"
    )
    if not crypto_data:
        log("加密数据采集失败")
        return False

    today = datetime.datetime.now().strftime("%m月%d日 %H:%M")
    title = f"₿ {today} 加密市场速报"
    footer = f"\n\n---\n*AI 自动生成*"
    return send_dingtalk(title, crypto_data + footer)

def workflow_system_check():
    """系统巡检工作流（宿主机直接检查）"""
    log("=== 启动系统巡检工作流 ===")
    checks = []

    # 容器状态
    result = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}: {{.Status}}"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        checks.append("## 🐳 容器状态\n")
        for line in result.stdout.strip().split('\n'):
            status = "✅" if "Up" in line else "❌"
            checks.append(f"- {status} {line}")
    checks.append("")

    # 磁盘
    result = subprocess.run(
        ["df", "-h", "/"], capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        checks.append("## 💾 磁盘使用\n")
        checks.append(f"```\n{result.stdout.strip()}\n```")
    checks.append("")

    # Docker 磁盘
    result = subprocess.run(
        ["docker", "system", "df"], capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        checks.append("## 🐋 Docker 磁盘\n")
        checks.append(f"```\n{result.stdout.strip()}\n```")
    checks.append("")

    # 定时任务
    result = subprocess.run(
        ["launchctl", "list"], capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        clawdbot_jobs = [l for l in result.stdout.split('\n') if 'clawdbot' in l]
        checks.append("## ⏰ 定时任务\n")
        checks.append(f"- 已注册: {len(clawdbot_jobs)} 个")
        running = sum(1 for j in clawdbot_jobs if j.split('\t')[0] != '-')
        checks.append(f"- 运行中: {running} 个")
    checks.append("")

    # tanwei-bot 状态
    tanwei_check = subprocess.run(
        [TANWEI_VENV_PYTHON, "-m", "tanwei.cli", "check"],
        capture_output=True, text=True, timeout=10,
        cwd=TANWEI_BOT_DIR
    )
    checks.append("## 🤖 tanwei-bot 状态\n")
    if tanwei_check.returncode == 0:
        checks.append("- ✅ 配置正常")
    else:
        checks.append(f"- ❌ 配置异常: {tanwei_check.stderr[:100]}")

    content = '\n'.join(checks)
    today = datetime.datetime.now().strftime("%m月%d日")
    title = f"🛡️ {today} 系统巡检报告"
    footer = f"\n\n---\n*自动巡检 · {datetime.datetime.now().strftime('%H:%M')}*"
    return send_dingtalk(title, content + footer)

# ========== 入口 ==========
WORKFLOWS = {
    "news":      (workflow_news_intel,   "新闻情报"),
    "daily":     (workflow_daily_report, "每日早报"),
    "market-am": (lambda: workflow_market("am"), "市场开盘"),
    "market-pm": (lambda: workflow_market("pm"), "市场收盘"),
    "crypto":    (workflow_crypto,       "加密货币"),
    "system":    (workflow_system_check, "系统巡检"),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in WORKFLOWS:
        print("用法：python3 orchestrator.py <workflow>")
        print("可用工作流：")
        for k, (_, desc) in WORKFLOWS.items():
            print(f"  {k:<12} — {desc}")
        sys.exit(1)

    wf_name = sys.argv[1]
    wf_func, wf_desc = WORKFLOWS[wf_name]

    log(f"启动工作流: {wf_desc} ({wf_name})")
    start = time.time()
    success = wf_func()
    elapsed = time.time() - start
    status = "✓ 成功" if success else "✗ 失败"
    log(f"{status} | 工作流: {wf_desc} | 耗时: {elapsed:.1f}s")
    sys.exit(0 if success else 1)
