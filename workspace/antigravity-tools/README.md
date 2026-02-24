# Antigravity Tools - 构建与部署指南

## 📋 解决的三大核心问题

### 1. ✅ 镜像固化
**问题：** 容器启动后拉取模型导致启动慢、依赖网络  
**方案：** 
- 在 Docker Build 阶段预下载 `paraphrase-multilingual-MiniLM-L12-v2` 模型
- 设置离线模式环境变量 (`SENTENCE_TRANSFORMERS_OFFLINE=1`)
- 运行时完全离线，秒级启动

**关键文件：**
- `Dockerfile` - 包含模型预下载步骤
- `scripts/download_models.py` - 模型下载脚本（带重试）

### 2. ✅ 自动重试机制
**问题：** 网络不稳导致构建失败  
**方案：**
- `build.sh` 内置指数退避重试逻辑
- `pip install` 自动重试 3 次
- 模型下载自动重试 3 次
- 每次重试延迟递增（5s → 10s → 20s）

**关键文件：**
- `build.sh` - 主构建脚本
- `scripts/download_models.py` - 下载重试逻辑

### 3. ✅ macOS 自启动配置
**问题：** 系统重启后需手动启动服务  
**方案：**
- LaunchAgent 实现登录自启
- 自动检查 8045 端口状态
- 端口不可用时自动启动容器
- 提供 AppleScript 快捷方式

**关键文件：**
- `scripts/macos-startup.sh` - 启动检查脚本
- `config/com.antigravity.tools.startup.plist` - LaunchAgent 配置
- `scripts/install-macos-autostart.sh` - 安装脚本
- `scripts/AntigravityStartup.scpt` - AppleScript

---

## 🚀 快速开始

### 构建镜像

```bash
cd /path/to/antigravity-tools

# 方式 1：使用构建脚本（推荐，带重试）
chmod +x build.sh
./build.sh

# 方式 2：直接 docker build
docker build -t antigravity-tools:latest .
```

### 运行容器

```bash
docker run -d \
  --name antigravity-tools \
  -p 8045:8045 \
  --restart unless-stopped \
  antigravity-tools:latest
```

### 验证服务

```bash
# 检查端口
lsof -i :8045

# 健康检查
curl http://localhost:8045/health

# 查看日志
docker logs antigravity-tools
```

---

## 🍎 macOS 自启动配置

### 自动安装（推荐）

```bash
cd /path/to/antigravity-tools

# 设置执行权限
chmod +x scripts/install-macos-autostart.sh

# 运行安装脚本
./scripts/install-macos-autostart.sh
```

### 手动配置

1. **编辑 plist 文件**
   ```bash
   # 替换实际路径
   sed -i '' "s|/path/to/antigravity-tools|$PWD|g" \
     config/com.antigravity.tools.startup.plist
   ```

2. **复制到 LaunchAgents**
   ```bash
   cp config/com.antigravity.tools.startup.plist \
      ~/Library/LaunchAgents/
   ```

3. **加载 LaunchAgent**
   ```bash
   launchctl load ~/Library/LaunchAgents/com.antigravity.tools.startup.plist
   ```

### 管理命令

```bash
# 查看状态
launchctl list | grep antigravity

# 卸载
launchctl unload ~/Library/LaunchAgents/com.antigravity.tools.startup.plist

# 重新加载
launchctl load ~/Library/LaunchAgents/com.antigravity.tools.startup.plist
```

### 日志查看

```bash
# 启动日志
tail -f /tmp/antigravity-startup.out

# 错误日志
tail -f /tmp/antigravity-startup.err

# 服务日志
docker logs antigravity-tools
```

---

## 📁 目录结构

```
antigravity-tools/
├── Dockerfile                          # Docker 镜像定义
├── build.sh                            # 构建脚本（带重试）
├── requirements.txt                    # Python 依赖
├── config/
│   └── com.antigravity.tools.startup.plist  # macOS LaunchAgent
├── scripts/
│   ├── download_models.py              # 模型预下载脚本
│   ├── macos-startup.sh                # macOS 启动检查
│   ├── install-macos-autostart.sh      # 自启动安装
│   └── AntigravityStartup.scpt         # AppleScript
└── src/
    └── main.py                         # 应用主入口
```

---

## 🔧 故障排查

### 构建失败

```bash
# 查看详细日志
docker build --progress=plain -t antigravity-tools:latest .

# 清理缓存重试
docker builder prune -f
./build.sh
```

### 模型下载失败

```bash
# 手动测试下载
docker run --rm -it python:3.11-slim bash
pip install sentence-transformers
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
```

### 端口不可用

```bash
# 检查端口占用
lsof -i :8045

# 杀死占用进程
kill -9 $(lsof -t -i :8045)

# 重启容器
docker restart antigravity-tools
```

### 自启动不工作

```bash
# 检查 LaunchAgent 状态
launchctl list | grep antigravity

# 手动运行启动脚本
/path/to/antigravity-tools/scripts/macos-startup.sh

# 查看系统日志
log show --predicate 'process == "launchd"' --last 1h | grep antigravity
```

---

## 📊 镜像信息

- **基础镜像：** python:3.11-slim-bookworm
- **模型大小：** ~500MB (paraphrase-multilingual-MiniLM-L12-v2)
- **总镜像大小：** ~3-4GB
- **启动时间：** < 5 秒（离线模式）
- **端口：** 8045

---

## 📝 版本历史

- **v1.0.0** - 初始版本
  - ✅ 镜像固化（Build 阶段预下载模型）
  - ✅ 自动重试机制（指数退避）
  - ✅ macOS 自启动配置
