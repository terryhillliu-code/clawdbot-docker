---
name: devops
description: Docker/server management, deployment, monitoring
metadata: { "openclaw": { "emoji": "🚀" } }
---

# DevOps

Docker and server management.

## Commands

    python3 /root/workspace/skills/devops/ops.py docker-ps
    python3 /root/workspace/skills/devops/ops.py docker-logs --name container_name -n 50
    python3 /root/workspace/skills/devops/ops.py docker-stats
    python3 /root/workspace/skills/devops/ops.py docker-compose --path /path --action up
    python3 /root/workspace/skills/devops/ops.py system-info
    python3 /root/workspace/skills/devops/ops.py disk-usage --path /
    python3 /root/workspace/skills/devops/ops.py port-check --port 8080
    python3 /root/workspace/skills/devops/ops.py process-list --filter python
    python3 /root/workspace/skills/devops/ops.py backup --source /data --dest /backup
