#!/bin/bash
# 钉钉消息发送脚本（带签名）

WEBHOOK="https://oapi.dingtalk.com/robot/send?access_token=4c8fe356061c25ee600fa0de144c30e03d0be9bdf13bdad93533d1f7d493e4d2"
SECRET="SECaf7c8abbe1e37ae6037f9f861abf415c5df50d4fe3f086031ad0d9b24fff88ef"

MESSAGE="${1:-测试消息}"

# 生成时间戳（毫秒）
TIMESTAMP=$(python3 -c 'import time; print(int(time.time() * 1000))')

# 生成签名
SIGN=$(python3 -c "
import hmac
import hashlib
import base64
import urllib.parse

secret = '${SECRET}'
timestamp = '${TIMESTAMP}'
string_to_sign = f'{timestamp}\n{secret}'
hmac_code = hmac.new(secret.encode('utf-8'), string_to_sign.encode('utf-8'), digestmod=hashlib.sha256).digest()
sign = urllib.parse.quote_plus(base64.b64encode(hmac_code).decode('utf-8'))
print(sign)
")

# 发送请求
curl -s -X POST "${WEBHOOK}&timestamp=${TIMESTAMP}&sign=${SIGN}" \
  -H "Content-Type: application/json" \
  -d "{\"msgtype\": \"text\", \"text\": {\"content\": \"${MESSAGE}\"}}"

echo ""
