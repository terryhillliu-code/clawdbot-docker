FROM node:22-slim

# ============ 系统依赖 + Node 全局包 ============
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl wget jq unzip \
    ffmpeg imagemagick \
    python3 python3-pip python3-venv python3-dev \
    python3-requests python3-bs4 python3-yaml python3-lxml \
    build-essential ca-certificates ripgrep poppler-utils \
    && rm -rf /var/lib/apt/lists/* \
    && printf "[global]\nbreak-system-packages = true\n" > /etc/pip.conf \
    && pip3 install --no-cache-dir numpy pandas matplotlib openpyxl \
    && npm install -g openclaw@2026.2.21 clawhub typescript ts-node \
    && npm cache clean --force \
    && curl -fsSL https://bun.sh/install | bash

# ============ GitHub CLI ============
RUN curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg 2>/dev/null \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update -qq && apt-get install -y -qq gh \
    && rm -rf /var/lib/apt/lists/*

# ============ RAG 依赖（固化到镜像）============
RUN pip3 install --no-cache-dir chromadb sentence-transformers

ENV PATH="/root/.bun/bin:${PATH}"

# ============ OpenClaw 中文化补丁 ============
COPY patch.js /tmp/patch.js
RUN node /tmp/patch.js && rm /tmp/patch.js

# ============ 自定义 Skills ============
COPY skills/ /tmp/custom-skills/
RUN for skill in /tmp/custom-skills/*/; do \
      skill_name=$(basename "$skill"); \
      case "$skill_name" in .*|downloads) continue ;; esac; \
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

# ============ 入口脚本 ============
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

WORKDIR /root

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD curl -sf http://localhost:18789/ || exit 1

CMD ["/usr/local/bin/entrypoint.sh"]
