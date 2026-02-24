import sys
import os
import requests
import json

def search_skills(query="clawdbot skill", sort="stars"):
    print(f"🔍 正在 GitHub 搜索: '{query}' (按 {sort} 排序)...")
    # GitHub Search API
    url = f"https://api.github.com/search/repositories?q={query}+in:readme,description&sort={sort}&order=desc"
    headers = {'Accept': 'application/vnd.github+json'}
    
    try:
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()
        items = resp.json().get('items', [])
        
        results = []
        for item in items[:10]: # 只取前10个最热门的
            results.append({
                "name": item['name'],
                "full_name": item['full_name'],
                "stars": item['stargazers_count'],
                "url": item['html_url'],
                "desc": item['description']
            })
        return results
    except Exception as e:
        print(f"❌ 搜索失败: {e}")
        return []

def download_skill(repo_full_name, target_dir):
    print(f"🚚 正在尝试搬运仓库: {repo_full_name}...")
    # 构造 zip 下载链接 (GitHub 默认主分支)
    zip_url = f"https://github.com/{repo_full_name}/archive/refs/heads/main.zip"
    
    # 实际上，在 Clawdbot 里我们更倾向于直接用 git clone (如果网络通畅) 
    # 或者下载特定文件。这里我们模拟一个简单的克隆指令。
    local_path = os.path.join(target_dir, repo_full_name.split('/')[-1])
    
    print(f"💡 建议在宿主机运行以下命令以获取最佳稳定性：")
    print(f"git clone https://github.com/{repo_full_name}.git \"{local_path}\"")
    
    return local_path

if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = sys.argv[1]
    else:
        query = "clawdbot skill"
        
    skills = search_skills(query)
    if not skills:
        print("📭 未找到相关技能。")
    else:
        print("\n🌟 发现以下热门技能仓库:")
        for i, s in enumerate(skills, 1):
            print(f"{i}. {s['full_name']} (⭐{s['stars']})")
            print(f"   - 描述: {s['desc']}")
            print(f"   - 链接: {s['url']}\n")
