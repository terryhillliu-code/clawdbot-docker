# WeChat Download Skill

## Description
该技能用于下载微信公众号文章并保存为高质量的 Markdown 文件，专为 Google NotebookLM 优化。支持 Cookie 管理、批量下载、去重、反爬策略和图片链接代理。

## Capabilities
- 使用 Playwright 无头浏览器访问微信文章，内置深度反检测伪装
- 自动滚动页面处理懒加载，将所有 data-src 转换为标准 src
- 准确提取文章元数据：标题、日期、作者、公众号名称
- 生成包含 YAML Front Matter 的 Markdown 文件，适配 NotebookLM 时间线分析
- 图片链接自动通过 wsrv.nl 代理，解决微信图片 Referer 限制
- 清除广告、投票、小程序等干扰元素
- 内置 Cookie 持久化管理
- 下载去重和日志记录
- 批量下载时每篇间隔 8-15 秒随机延迟

## Workflow

### 场景 1：设置 Cookie（首次使用必须）
用户提供从浏览器复制的 Cookie 字符串。
python3 /root/workspace/skills/wechat-download/scripts/download.py --set-cookie "wxuin=xxx; wxsid=yyy"
场景 2：下载文章
python3 /root/workspace/skills/wechat-download/scripts/download.py "https://mp.weixin.qq.com/s/xxxxx"
多篇（空格分隔）：
python3 /root/workspace/skills/wechat-download/scripts/download.py "URL1" "URL2" "URL3"
场景 3：从文件批量下载
python3 /root/workspace/skills/wechat-download/scripts/download.py --file /root/workspace/urls.txt
场景 4：查看状态
python3 /root/workspace/skills/wechat-download/scripts/download.py --status
输出
Markdown 文件保存在 /root/workspace/wechat_articles/raw/
文件名格式：YYYYMMDD_文章标题.md
Constraints
单线程执行，严禁并发
每篇间隔 8-15 秒随机延迟
图片保留 URL 引用，不下载到本地
下载失败提示 blocked 时需告知用户更新 Cookie
Cookie 文件：/root/workspace/wechat_articles/cookies.json
