
---
name: zsxq-pdf-downloader
description: 批量下载知识星球中的 PDF 文件。通过 API 获取文件列表并逐个下载，支持断点续传和防封控。
---

# ZsXq PDF Downloader

## 使用方法

### 设置 Token 和星球 ID

python3 /root/workspace/skills/zsxq-pdf-downloader/scripts/download.py --set-token "sajssdk_2015_cross_new_user=1; sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%2219c509ff4ca1d95-09c4952ce106f4-1b525631-2732424-19c509ff4cb2175%22%2C%22first_id%22%3A%22%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E7%9B%B4%E6%8E%A5%E6%B5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC_%E7%9B%B4%E6%8E%A5%E6%89%93%E5%BC%80%22%2C%22%24latest_referrer%22%3A%22%22%7D%2C%22identities%22%3A%22eyIkaWRlbnRpdHlfY29va2llX2lkIjoiMTljNTA5ZmY0Y2ExZDk1LTA5YzQ5NTJjZTEwNmY0LTFiNTI1NjMxLTI3MzI0MjQtMTljNTA5ZmY0Y2IyMTc1In0%3D%22%2C%22history_login_id%22%3A%7B%22name%22%3A%22%22%2C%22value%22%3A%22%22%7D%7D; zsxq_access_token=158C9EE4-EEA8-41BF-A9D6-E704B23DB5B8_AC04FC0BB9AFE8A9; abtest_env=product" --group "51288222122514"
###下载所有 PDF
python3 /root/workspace/skills/zsxq-pdf-downloader/scripts/download.py
####查看状态
python3 /root/workspace/skills/zsxq-pdf-downloader/scripts/download.py --status
####指定下载目录
python3 /root/workspace/skills/zsxq-pdf-downloader/scripts/download.py --dir /root/workspace/downloads/zsxq
##注意
每个文件下载间隔 2-5 秒，防止封号
自动跳过已下载的文件
Token 从浏览器 Cookie 中的 zsxq_access_token 获取
Group ID 从浏览器 URL 或 API 请求中获取
