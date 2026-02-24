#!/bin/bash
# OpenClaw + Antigravity 一键恢复脚本 v3
# 使用方法: chmod +x restore.sh && ./restore.sh

set -e
echo "=========================================="
echo " OpenClaw + Antigravity 环境恢复脚本 v3"
echo "=========================================="

INSTALL_DIR="$HOME/clawdbot-docker"
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR"

echo "[1/8] 创建目录结构..."
mkdir -p config/agents/main/agent
mkdir -p config/devices
mkdir -p config/credentials
mkdir -p skills
mkdir -p canvas

echo "[2/8] 写入 docker-compose.yml..."
cat > docker-compose.yml << 'EOF'
services:
  clawdbot:
    build: .
    container_name: clawdbot
    restart: unless-stopped
    extra_hosts:
      - "host.docker.internal:host-gateway"
    ports:
      - "127.0.0.1:18789:18789"
    environment:
      - TZ=Asia/Shanghai
      - OPENAI_API_KEY=sk-1061dd59a906409693a1b913fdb0b966
      - OPENAI_BASE_URL=http://host.docker.internal:8045/v1
    volumes:
      - ./config:/root/.clawdbot
      - ./config:/root/.openclaw
      - ./canvas:/root/clawd/canvas
      - "/Users/liufang/Documents/clawdbot download:/root/downloads"
      - "/Users/liufang/Documents/video out:/root/video_out"
      - "/Users/liufang/Documents/clawdbot_download/arxiv papers:/root/arxiv_papers"
EOF

echo "[3/8] 写入 Dockerfile..."
cat > Dockerfile << 'EOF'
FROM node:22-slim

RUN apt-get update && apt-get install -y git curl python3 python3-pip && rm -rf /var/lib/apt/lists/*

RUN npm install -g openclaw@latest

COPY patch.js /tmp/patch.js
RUN node /tmp/patch.js

# 复制自定义技能到内置技能目录
COPY skills/ /tmp/custom-skills/
RUN for skill in /tmp/custom-skills/*/; do \
      skill_name=$(basename "$skill"); \
      case "$skill_name" in .*) continue ;; esac; \
      if [ -f "$skill/SKILL.md" ] || [ -f "$skill/skill.md" ]; then \
        cp -r "$skill" "/usr/local/lib/node_modules/openclaw/skills/$skill_name"; \
        if [ -f "/usr/local/lib/node_modules/openclaw/skills/$skill_name/skill.md" ] && \
           [ ! -f "/usr/local/lib/node_modules/openclaw/skills/$skill_name/SKILL.md" ]; then \
          mv "/usr/local/lib/node_modules/openclaw/skills/$skill_name/skill.md" \
             "/usr/local/lib/node_modules/openclaw/skills/$skill_name/SKILL.md"; \
        fi; \
        echo "Installed skill: $skill_name"; \
      fi; \
    done && rm -rf /tmp/custom-skills

WORKDIR /root

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD curl -sf http://localhost:18789/ || exit 1

CMD ["openclaw", "gateway", \
     "--raw-stream", "--raw-stream-path", "/tmp/raw.jsonl", \
     "--ws-log", "full", "--verbose", \
     "--allow-unconfigured", \
     "--bind", "lan", \
     "--auth", "token", \
     "--token", "aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"]
EOF

echo "[4/8] 写入 patch.js..."
cat > patch.js << 'JSEOF'
const fs = require("fs");
const path = require("path");

const distDir = "/usr/local/lib/node_modules/openclaw/dist";
const allFiles = fs.readdirSync(distDir).filter(f => f.endsWith('.js'));
const targetFiles = allFiles.filter(f => {
  try {
    return fs.readFileSync(path.join(distDir, f), 'utf8').includes('BARE_SESSION_RESET_PROMPT');
  } catch { return false; }
});

console.log("Found files with BARE_SESSION_RESET_PROMPT:", targetFiles);

const NEW_PROMPT =
  "新的会话已开始。请始终使用简体中文，并直接回答用户的真实问题。不要反复自我介绍或打招呼。不要声称你来自 Google/Deepmind 或任何团队。不要输出推理过程。";

let patchedCount = 0;

for (const f of targetFiles) {
  const fullPath = path.join(distDir, f);
  let s = fs.readFileSync(fullPath, "utf8");
  const original = s;

  s = s.replace(
    /const BARE_SESSION_RESET_PROMPT\s*=\s*("([^"\\]|\\.)*"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`);/g,
    `const BARE_SESSION_RESET_PROMPT = ${JSON.stringify(NEW_PROMPT)};`
  );
  s = s.replace(
    /(let|var)\s+BARE_SESSION_RESET_PROMPT\s*=\s*("([^"\\]|\\.)*"|'([^'\\]|\\.)*'|`([^`\\]|\\.)*`);/g,
    `$1 BARE_SESSION_RESET_PROMPT = ${JSON.stringify(NEW_PROMPT)};`
  );
  s = s.replace(
    /role:\s*["']user["']([\s\S]{0,8000}?BARE_SESSION_RESET_PROMPT)/g,
    'role:"system"$1'
  );

  if (s !== original) {
    fs.writeFileSync(fullPath, s, "utf8");
    patchedCount++;
    console.log("patched:", fullPath);
  }
}

console.log(`Patch summary: ${patchedCount}/${targetFiles.length} files patched`);

if (targetFiles.length === 0) {
  console.error("WARNING: No files contain BARE_SESSION_RESET_PROMPT");
  process.exit(1);
}
JSEOF

echo "[5/8] 写入 config/openclaw.json..."
cat > config/openclaw.json << 'EOF'
{
  "models": {
    "providers": {
      "openai": {
        "baseUrl": "http://host.docker.internal:8045/v1",
        "apiKey": "sk-1061dd59a906409693a1b913fdb0b966",
        "api": "openai-completions",
        "models": [
          {"id": "claude-sonnet-4-5", "name": "Claude Sonnet 4.5", "contextWindow": 200000},
          {"id": "claude-opus-4", "name": "Claude Opus 4", "contextWindow": 200000},
          {"id": "gemini-3-pro", "name": "Gemini 3 Pro", "contextWindow": 1000000},
          {"id": "gpt-4o", "name": "GPT-4o", "contextWindow": 128000},
          {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "contextWindow": 128000}
        ]
      }
    }
  },
  "skills": {
    "load": {
      "extraDirs": [
        "/root/clawd/skills",
        "/root/.clawdbot/agents/main/agent/skills"
      ]
    }
  },
  "agents": {
    "defaults": {
      "model": {"primary": "openai/gpt-4o-mini"}
    }
  },
  "gateway": {
    "mode": "local",
    "auth": {
      "token": "aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"
    }
  }
}
EOF

echo "[5b/8] 写入 config/clawdbot.json..."
cat > config/clawdbot.json << 'EOF'
{
  "browser": {
    "executablePath": "/root/.cache/ms-playwright/chromium-1208/chrome-linux/chrome",
    "headless": true
  },
  "agents": {
    "defaults": {
      "maxConcurrent": 4,
      "subagents": {
        "maxConcurrent": 8
      },
      "model": {
        "primary": "openai/gpt-4o"
      }
    },
    "list": [
      {
        "id": "main",
        "name": "main",
        "workspace": "/root/clawd",
        "agentDir": "/root/.clawdbot/agents/main/agent"
      }
    ]
  },
  "commands": {
    "native": "auto",
    "nativeSkills": "auto"
  },
  "gateway": {
    "mode": "local",
    "auth": {
      "token": "aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"
    }
  },
  "messages": {
    "ackReactionScope": "group-mentions"
  }
}
EOF

echo "[5c/8] 写入 config/.env..."
echo 'OPENAI_API_KEY=sk-1061dd59a906409693a1b913fdb0b966' > config/.env

echo "[5d/8] 写入 system-prompt.md..."
cat > config/agents/main/agent/system-prompt.md << 'EOF'
# 基本规则

- 始终使用简体中文回复
- 回答简洁准确，不要过度寒暄

# 文件系统路径

你可以访问以下目录：

| 容器路径 | 用途 |
|----------|------|
| `/root/downloads/` | 下载文件、知识库 |
| `/root/video_out/` | 视频/音频输出 |
| `/root/arxiv_papers/` | 学术论文 |
| `/root/clawd/canvas/` | 画布/工作区 |

## 知识库文件

- `/root/downloads/knowledge-base/Skills_User_Guide.md` - 技能使用指南
- `/root/downloads/knowledge-base/Project_Full_Knowledge_Wiki.md` - 项目完整知识库
- `/root/downloads/knowledge-base/Project_SOP.md` - 项目标准流程
- `/root/downloads/knowledge-base/Featured_Skills_Discovery.md` - 精选技能发现

## 重要提示

- 当用户提到本地路径如 `/Users/liufang/...` 时，自动映射到容器路径
- `/Users/liufang/Documents/clawdbot download/` → `/root/downloads/`
- `/Users/liufang/Documents/video out/` → `/root/video_out/`
- `/Users/liufang/Documents/clawdbot_download/arxiv papers/` → `/root/arxiv_papers/`
EOF

echo "[6/8] 创建示例技能..."

# knowledge-distiller
mkdir -p skills/knowledge-distiller
cat > skills/knowledge-distiller/SKILL.md << 'EOF'
---
name: knowledge-distiller
description: 从多个 Markdown 文档中提取、融合并总结核心技术知识。用于将碎片化的对话整理成专题知识库。
metadata: { "openclaw": { "emoji": "📚" } }
---

# Knowledge Distiller

从多个 Markdown 文档中提取、融合并总结核心技术知识。

## 功能

1. 多文档融合：扫描指定文件夹，将碎片化的对话整理成专题。
2. 重要信息提炼：剔除过程中的尝试性错误，只保留最终验证成功的方案。
3. 技术主题分类：自动识别如 Docker 配置、AI 模型调优、前端集成等主题。

## 使用方法

- 总结归档文件夹里的所有关于 Playwright 报错的最终解决方案。
- 把最近几次关于服务器硬件选型的讨论整理成一份对比表格。
- 融合 /root/downloads 目录下的所有内容，生成一份技术 Wiki。

## 存储位置

默认输出到 /root/downloads/knowledge-base/
EOF

# dingtalk-notify
mkdir -p skills/dingtalk-notify
cat > skills/dingtalk-notify/SKILL.md << 'EOF'
---
name: dingtalk-notify
description: 发送消息到钉钉群。当用户说"发钉钉"、"钉钉通知"、"通知钉钉"、"发送到钉钉"时，使用此技能。
metadata: { "openclaw": { "emoji": "🔔" } }
---

# 钉钉通知 Skill

## 触发条件

当用户请求发送钉钉消息时使用，包括：
- "发钉钉消息 xxx"
- "钉钉通知 xxx"
- "通知钉钉 xxx"
- "发送到钉钉 xxx"

## 使用方法

通过 curl 调用钉钉 Webhook 发送消息。
EOF

# opus-style
mkdir -p skills/opus-style
cat > skills/opus-style/SKILL.md << 'EOF'
---
name: opus-style
description: 模拟 Claude 3.5 Opus / 4.5 的独特回答风格：人性化、有洞察力、逻辑深邃且无机械感。
metadata: { "openclaw": { "emoji": "🎭" } }
---

# Opus Style Expert

## 风格内核

1. Intellectual Humility: 诚实面对不确定性，语气谦逊但观点犀利。
2. Deep Synthesis: 不做浅层总结，而是在信息间建立深层联系。
3. Human Warmth: 像一个极有教养的朋友在交谈，不是客服机器人。
4. Nuanced Thinking: 拒绝非黑即白，主动展示事物的复杂性。
EOF

# research-writing
mkdir -p skills/research-writing
cat > skills/research-writing/SKILL.md << 'EOF'
---
name: research-writing
description: 利用顶级研究机构的 Prompt 集合辅助 AI 科研写作。支持：(1) 论文润色 (2) LaTeX 翻译 (3) Reviewer 视角审稿。
metadata: { "openclaw": { "emoji": "📝" } }
---

# Research Writing Assistant

## 功能

1. 论文润色：改善学术英语表达，保持原意。
2. LaTeX 翻译：中英文学术文档互译。
3. 审稿视角：以 Reviewer 角度审视论文，提出改进建议。
EOF

# universal-saver
mkdir -p skills/universal-saver
cat > skills/universal-saver/SKILL.md << 'EOF'
---
name: universal-saver
description: 通用知识采集器。支持将各类 AI 对话网站和技术博客的 HTML 导出文件转化为完美的 Markdown 归档。
metadata: { "openclaw": { "emoji": "💾" } }
---

# Universal Saver

## 功能

将 HTML 导出文件转化为结构化的 Markdown 归档，支持：
- AI 对话记录（Claude、ChatGPT、Gemini 等）
- 技术博客文章
- 文档页面

## 存储位置

默认输出到 /root/downloads/
EOF

# user-interview
mkdir -p skills/user-interview
cat > skills/user-interview/SKILL.md << 'EOF'
---
name: user-interview
description: Comprehensive support for user research interviews. Use when planning, conducting, or analyzing user interviews. Capabilities include generating discussion guides, providing real-time interviewing tips, and synthesizing transcripts into insights.
metadata: { "openclaw": { "emoji": "🎤" } }
---

# User Interview Assistant

## Capabilities

1. Generate discussion guides based on research objectives
2. Provide real-time interviewing tips and follow-up questions
3. Synthesize interview transcripts into actionable insights
4. Create affinity diagrams and theme analysis
EOF

# skill-hunter
mkdir -p skills/skill-hunter
cat > skills/skill-hunter/SKILL.md << 'EOF'
---
name: skill-hunter
description: 在 GitHub 上搜索并搬运最热门的 Clawdbot/Agent Skills。
metadata: { "openclaw": { "emoji": "🔍" } }
---

# Skill Hunter

在 GitHub 上搜索高质量的 Agent Skills，分析其实现方式，并帮助用户安装或改造。
EOF

# search-skill
mkdir -p skills/search-skill
cat > skills/search-skill/SKILL.md << 'EOF'
---
name: search-skill
description: Search and recommend Claude Code skills from trusted marketplaces
metadata: { "openclaw": { "emoji": "🔎" } }
---

# Search Skill

Search and recommend skills from trusted skill marketplaces and repositories.
EOF

# skill-from-github
mkdir -p skills/skill-from-github
cat > skills/skill-from-github/SKILL.md << 'EOF'
---
name: skill-from-github
description: Create skills by learning from high-quality GitHub projects
metadata: { "openclaw": { "emoji": "🐙" } }
---

# Skill From GitHub

Analyze GitHub repositories to extract patterns and create new skills based on proven implementations.
EOF

# skill-from-masters
mkdir -p skills/skill-from-masters
cat > skills/skill-from-masters/SKILL.md << 'EOF'
---
name: skill-from-masters
description: Help users create high-quality skills by discovering and incorporating proven methodologies from domain experts. Use this skill BEFORE skill-creator when users want to create a new skill - it enhances skill-creator by first identifying expert frameworks and best practices to incorporate. Triggers on requests like "help me create a skill for X" or "I want to make a skill that does Y". This skill guides methodology selection, then hands off to skill-creator for the actual skill generation.
metadata: { "openclaw": { "emoji": "🎓" } }
---

# Skill From Masters

Discover expert methodologies and best practices to create high-quality skills.
EOF

# skill-from-notebook
mkdir -p skills/skill-from-notebook
cat > skills/skill-from-notebook/SKILL.md << 'EOF'
---
name: skill-from-notebook
description: Extract methodologies from documents or examples to create executable skills
metadata: { "openclaw": { "emoji": "📓" } }
---

# Skill From Notebook

Extract patterns and methodologies from documents, notebooks, or examples to create new executable skills.
EOF

echo "[7/8] 构建并启动..."
docker-compose down 2>/dev/null || true
docker-compose build --no-cache
docker-compose up -d

echo "[8/8] 等待启动..."
sleep 8

# 检查状态
if docker ps | grep -q clawdbot; then
  echo ""
  echo "=========================================="
  echo " ✅ 部署成功！"
  echo "=========================================="
  echo ""
  echo " WebUI: http://127.0.0.1:18789/?token=aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"
  echo ""
  echo " 首次访问需要批准设备配对："
  echo "   docker exec -it clawdbot openclaw devices list"
  echo "   docker exec -it clawdbot openclaw devices approve <request-id>"
  echo ""
  echo " 查看技能: docker exec -it clawdbot openclaw skills list"
  echo " 查看日志: docker logs -f clawdbot"
  echo ""
else
  echo ""
  echo "=========================================="
  echo " ❌ 启动失败，查看日志："
  echo "=========================================="
  docker logs clawdbot 2>&1 | tail -20
fi
