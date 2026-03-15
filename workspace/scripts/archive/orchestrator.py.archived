#!/usr/bin/env python3
"""
多 Agent 工作流编排器 v4.1

新增：
- 错误告警机制（钉钉 + 飞书双渠道）
- send_feishu() 函数
- send_alert() 统一告警入口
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
FEISHU_WEBHOOK = _ENV.get("FEISHU_WEBHOOK", "")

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
            error = f"{agent_key} 失败: {result.stderr[:200]}"
            log(f"✗ {error}")
            send_alert(f"{agent_key} Agent 调用失败", error)
            return None
        log(f"✓ {agent_key} 完成 ({len(output)} 字符)")
        return output
    except subprocess.TimeoutExpired:
        error = f"{agent_key} 超时 ({timeout}s)"
        log(f"✗ {error}")
        send_alert(f"{agent_key} Agent 超时", error)
        return None
    except Exception as e:
        error = f"{agent_key} 异常: {e}"
        log(f"✗ {error}")
        send_alert(f"{agent_key} Agent 异常", str(e))
        return None

def call_script(script_path, args="", timeout=60):
    cmd = f"docker exec {CONTAINER} python3 {script_path} {args}"
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0:
            return result.stdout.strip()
        error = f"{script_path} → {result.stderr[:100]}"
        log(f"脚本失败: {error}")
        send_alert(f"脚本执行失败", error)
        return None
    except subprocess.TimeoutExpired:
        error = f"脚本超时: {script_path}"
        log(error)
        send_alert("脚本超时", error)
        return None

def call_tanwei_bot(workflow_name, timeout=600):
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
            error = f"tanwei-bot {workflow_name} 失败: {result.stderr[:200]}"
            log(f"✗ {error}")
            send_alert(f"tanwei-bot 工作流失败", error)
            return False
    except subprocess.TimeoutExpired:
        error = f"tanwei-bot 超时 ({timeout}s): {workflow_name}"
        log(f"✗ {error}")
        send_alert("tanwei-bot 超时", error)
        return False
    except Exception as e:
        error = f"tanwei-bot 异常: {e}"
        log(f"✗ {error}")
        send_alert("tanwei-bot 异常", str(e))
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

def send_feishu(title, content):
    """宿主机直接推送飞书"""
    if not FEISHU_WEBHOOK:
        log("⚠️ 飞书 webhook 未配置，跳过飞书推送")
        return False
    try:
        payload = json.dumps({
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title}
                },
                "elements": [{
                    "tag": "markdown",
                    "content": content
                }]
            }
        }).encode("utf-8")

        req = urllib.request.Request(
            FEISHU_WEBHOOK,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode())

        if result.get("code", 0) == 0:
            log(f"✓ 飞书推送成功: {title}")
            return True
        else:
            log(f"✗ 飞书返回错误: {result}")
            return False
    except Exception as e:
        log(f"✗ 飞书推送异常: {e}")
        return False

def send_alert(title, error_msg):
    """发送错误告警（钉钉必发 + 飞书尝试）"""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    content = f"""**时间**: {timestamp}

**错误信息**:
{error_msg[:500]}

---
*自动告警*
"""
    # 钉钉必发
    send_dingtalk(f"⚠️ {title}", content)
    
    # 飞书告警（调用独立脚本）
    try:
        feishu_script = os.path.expanduser("~/feishu-gateway/send_alert.py")
        feishu_venv = os.path.expanduser("~/feishu-gateway/venv/bin/python3")
        
        if os.path.exists(feishu_script) and os.path.exists(feishu_venv):
            result = subprocess.run(
                [feishu_venv, feishu_script, f"⚠️ {title}", content],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                log("✅ 飞书告警发送成功")
            else:
                log(f"⚠️ 飞书告警失败: {result.stderr[:100]}")
        else:
            log("⚠️ 飞书告警脚本不存在，跳过")
    except Exception as e:
        log(f"⚠️ 飞书告警异常（已忽略）: {e}")

def workflow_news_intel():
    """新闻情报 → 调用 tanwei-bot（RSS源 + 双渠道推送）"""
    log("=== 启动新闻情报工作流（tanwei-bot 引擎）===")
    return call_tanwei_bot("news-intel")

def workflow_daily_report():
    """每日早报 → 调用 tanwei-bot"""
    log("=== 启动每日早报工作流（tanwei-bot 引擎）===")
    return call_tanwei_bot("daily-report")

def workflow_market(session):
    """美股市场工作流"""
    log(f"=== 启动美股市场工作流 ({session}) ===")
    label = "开盘" if session == "am" else "收盘"
    
    market_data = call_script(
        "/root/workspace/skills/situation-report/sitrep.py", "markets"
    )
    if not market_data or len(market_data) < 50:
        error = f"市场数据采集失败或数据过短 ({len(market_data) if market_data else 0} 字符)"
        log(error)
        send_alert("市场数据采集失败", error)
        return False

    analysis = call_agent("zhiwei", f"""请分析以下美股{label}数据，给出简明播报：

要求：
1. 主要指数表现（涨跌幅）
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
        error = f"市场分析失败，分析结果过短 ({len(analysis) if analysis else 0} 字符)"
        log(error)
        send_alert("市场分析失败", error)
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
        error = "加密数据采集失败"
        log(error)
        send_alert("加密数据采集失败", error)
        return False

    analysis = call_agent("zhiwei", f"""请分析以下加密货币市场数据，给出简明播报：

要求：
1. 主要币种表现（价格 + 24h涨跌幅）
2. 市场整体判断（2-3 句话）
3. 需要关注的异动
4. 控制在 400 字内
5. 使用 Markdown 列表格式，禁止表格

输出格式：

## 💰 主要币种

- ₿ BTC：$xx,xxx（-x.xx%）
- Ξ ETH：$x,xxx（-x.xx%）
（列出所有币种）

## 🔍 市场研判

2-3 句话的综合分析。

## ⚡ 异动关注

- 异动描述 + 可能原因

---数据---
{crypto_data[:2000]}
""", timeout=120)

    if not analysis or len(analysis) < 50:
        error = f"加密货币分析失败 ({len(analysis) if analysis else 0} 字符)"
        log(error)
        send_alert("加密货币分析失败", error)
        return False

    today = datetime.datetime.now().strftime("%m月%d日 %H:%M")
    title = f"₿ {today} 加密市场速报"
    footer = f"\n\n---\n*AI 自动生成 · {datetime.datetime.now().strftime('%H:%M')}*"
    return send_dingtalk(title, analysis + footer)

def workflow_system_check():
    """系统巡检工作流（宿主机直接检查）"""
    log("=== 启动系统巡检工作流 ===")
    checks = []
    has_warning = False

    # 容器状态
    result = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}: {{.Status}}"],
        capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        checks.append("## 🐳 容器状态\n")
        for line in result.stdout.strip().split('\n'):
            status = "✅" if "Up" in line else "❌"
            if "❌" in status:
                has_warning = True
                send_alert("容器状态异常", line)
            checks.append(f"- {status} {line}")
    checks.append("")

    # 磁盘
    result = subprocess.run(
        ["df", "-h", "/"], capture_output=True, text=True, timeout=10
    )
    if result.returncode == 0:
        checks.append("## 💾 磁盘使用\n")
        checks.append(f"```\n{result.stdout.strip()}\n```")
        # 检查磁盘使用率
        for line in result.stdout.split('\n')[1:]:
            if line.strip():
                parts = line.split()
                if len(parts) >= 5:
                    usage = parts[4].rstrip('%')
                    if usage.isdigit() and int(usage) > 80:
                        has_warning = True
                        send_alert("磁盘使用率过高", f"磁盘使用率: {usage}%")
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
        clawdbot_jobs = [l for l in result.stdout.split('\n') if 'clawdbot' in l or 'feishu' in l]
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
        has_warning = True
        send_alert("tanwei-bot 配置异常", tanwei_check.stderr[:200])

    content = '\n'.join(checks)
    today = datetime.datetime.now().strftime("%m月%d日")
    title = f"🛡️ {today} 系统巡检报告"
    if has_warning:
        title = f"⚠️ {today} 系统巡检报告（有异常）"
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

def is_quiet_hours():
    """23:00 - 08:00 为静默时段，不自动推送"""
    hour = datetime.datetime.now().hour
    return hour >= 23 or hour < 8

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in WORKFLOWS:
        print("用法：python3 orchestrator.py <workflow>")
        print("可用工作流：")
        for k, (_, desc) in WORKFLOWS.items():
            print(f"  {k:<12} — {desc}")
        sys.exit(1)

    wf_name = sys.argv[1]
    wf_func, wf_desc = WORKFLOWS[wf_name]

    # 静默时段检查
    if is_quiet_hours():
        log(f"⏸️ 静默时段（23:00-08:00），跳过工作流: {wf_desc} ({wf_name})")
        sys.exit(0)

    log(f"启动工作流: {wf_desc} ({wf_name})")
    start = time.time()
    success = wf_func()
    elapsed = time.time() - start
    status = "✓ 成功" if success else "✗ 失败"
    log(f"{status} | 工作流: {wf_desc} | 耗时: {elapsed:.1f}s")
    
    # 工作流整体失败也告警
    if not success:
        send_alert(f"工作流失败: {wf_desc}", f"工作流 {wf_name} 执行失败，耗时 {elapsed:.1f}s")
    
    sys.exit(0 if success else 1)
