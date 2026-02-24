---
name: project-manager
description: Git/GitHub project management
metadata: { "openclaw": { "emoji": "🏗️" } }
---

# Project Manager

Git ops, GitHub PR/Issue, project stats.

## Commands

    python3 /root/workspace/skills/project-manager/pm.py status --path /root/workspace
    python3 /root/workspace/skills/project-manager/pm.py init --name my-project --path /root/workspace
    python3 /root/workspace/skills/project-manager/pm.py commit --path /root/workspace -m "feat: xxx"
    python3 /root/workspace/skills/project-manager/pm.py branch --path /root/workspace --name feature/xxx
    python3 /root/workspace/skills/project-manager/pm.py log --path /root/workspace -n 10
    python3 /root/workspace/skills/project-manager/pm.py stats --path /root/workspace
    python3 /root/workspace/skills/project-manager/pm.py issues --repo owner/repo
    python3 /root/workspace/skills/project-manager/pm.py issue-create --repo owner/repo --title "Bug" --body "desc"
    python3 /root/workspace/skills/project-manager/pm.py issue-close --repo owner/repo --number 1
    python3 /root/workspace/skills/project-manager/pm.py prs --repo owner/repo
    python3 /root/workspace/skills/project-manager/pm.py pr-create --repo owner/repo --title "feat" --head branch
    python3 /root/workspace/skills/project-manager/pm.py pr-view --repo owner/repo --number 1
    python3 /root/workspace/skills/project-manager/pm.py search -q "keyword"
