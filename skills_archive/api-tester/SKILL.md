---
name: api-tester
description: HTTP API testing and debugging
metadata: { "openclaw": { "emoji": "🔌" } }
---

# API Tester

HTTP API debugging and automated testing.

## Commands

    python3 /root/workspace/skills/api-tester/api.py get --url URL
    python3 /root/workspace/skills/api-tester/api.py post --url URL --data JSON
    python3 /root/workspace/skills/api-tester/api.py put --url URL --data JSON
    python3 /root/workspace/skills/api-tester/api.py delete --url URL
    python3 /root/workspace/skills/api-tester/api.py test --suite tests.yaml
    python3 /root/workspace/skills/api-tester/api.py save --name myapi --url URL --headers JSON
    python3 /root/workspace/skills/api-tester/api.py list
    python3 /root/workspace/skills/api-tester/api.py curl --url URL
