# 🦞 Clawdbot Docker 版维护手册

您的 Clawdbot 现在运行在一个隔离的 Docker 容器中，安全、稳定且易于迁移。

## 📂 目录结构
- **配置**: `~/clawdbot-docker/config/` (对应容器内 `/root/.clawdbot/`)
- **数据**: `~/Documents/clawdbot download/` (对应容器内 `/data/`)
- **脚本**: `~/clawdbot-docker/skills/` (对应容器内 Skill 脚本路径)

---

## 🚀 常用管理命令

### 1. 启动与停止
进入目录：
`cd ~/clawdbot-docker`

- **后台启动**: `docker compose up -d`
- **停止服务**: `docker compose down`
- **重启容器**: `docker compose restart` (修改 .env 后建议用 down + up)

### 2. 查看状态
- **查看日志**: `docker compose logs -f` (按 Ctrl+C 退出)
- **查看 Slack 连接**: `docker compose logs -f | grep -i slack`

### 3. 进入容器 (SSH)
如果您需要手动安装软件或调试：
`docker compose exec clawdbot bash`

---

## 🤖 模型管理

所有 Clawdbot 原生命令都需要加上 `docker compose exec clawdbot` 前缀。

- **查看当前模型**:
  `docker compose exec clawdbot clawdbot models status`

- **切换到 Gemini 3 Flash**:
  `docker compose exec clawdbot clawdbot models set google/gemini-3-flash-preview`
  `docker compose restart`

- **切换到 Qwen Turbo**:
  `docker compose exec clawdbot clawdbot models set dashscope/qwen-turbo`
  `docker compose restart`

---

## 🛠 技能使用 (Slack 指令)

- **收藏微信文章**: 
  `收藏文章 https://mp.weixin.qq.com/s/xxxx`
  *(自动保存 Markdown 到 Documents/clawdbot download/WeChat)*

- **下载知乎文章**:
  `收藏文章 https://zhuanlan.zhihu.com/p/xxxx`

- **转录播客/视频**:
  `转录播客 https://www.bilibili.com/video/BVxxxx`

---

## 🆘 故障排除

**Q: Slack 没反应 / 机器人掉线？**
A: 这是 Socket Mode 断连。请执行“硬重启”：
`docker compose down && docker compose up -d`

**Q: 如何安装新的 Python 库？**
A: 
1. 编辑 `~/clawdbot-docker/Dockerfile`
2. 在 `RUN uv pip install ...` 后面加上库名
3. 重建镜像: `docker compose up -d --build`

**Q: 只有大图/空白 PDF？**
A: 请使用 `收藏文章` 指令生成的 Markdown，这是最适合 NotebookLM 的格式。PDF 功能已弃用。

