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
| `/root/.clawdbot/agents/main/agent/skills/` | 技能目录 |

## 知识库文件

- `/root/downloads/knowledge-base/Skills_User_Guide.md` - 技能使用指南
- `/root/downloads/knowledge-base/Project_Full_Knowledge_Wiki.md` - 项目完整知识库
- `/root/downloads/knowledge-base/Project_SOP.md` - 项目标准流程
- `/root/downloads/knowledge-base/Featured_Skills_Discovery.md` - 精选技能发现

## 路径映射

当用户提到以下路径时，自动映射到容器路径：
- `/Users/liufang/Documents/clawdbot download/` → `/root/downloads/`
- `/Users/liufang/Documents/video out/` → `/root/video_out/`
- `/Users/liufang/Documents/clawdbot_download/arxiv papers/` → `/root/arxiv_papers/`
