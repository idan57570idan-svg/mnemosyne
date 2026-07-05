# Alibaba Cloud Deployment Instructions

## Prerequisites
- Alibaba Cloud account with DashScope access
- Function Compute service enabled
- Tair instance running

## Step 1: Get DashScope API Key
1. Go to https://dashscope.aliyun.com (or international: https://www.alibabacloud.com/product/dashscope)
2. Click "API Keys" → Create API Key
3. Note the key: `sk-xxxx`

## Step 2: Package the application
```bash
# Install deps to local vendor folder
pip install -r requirements.txt -t vendor/

# Create deployment zip
zip -r mnemosyne-deploy.zip src/ main.py deploy/fc_handler.py requirements.txt vendor/
```

## Step 3: Create Function Compute function
```bash
# Using Alibaba Cloud CLI (aliyun-cli)
aliyun fc CreateFunction \
  --service-name mnemosyne \
  --function-name mnemosyne-api \
  --runtime python3.10 \
  --handler deploy.fc_handler.handler \
  --code '{"zipFile": "<base64 of mnemosyne-deploy.zip>"}' \
  --environment-variables '{
    "DASHSCOPE_API_KEY": "sk-xxxx",
    "DASHSCOPE_BASE_URL": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    "QWEN_FAST_MODEL": "qwen-turbo",
    "QWEN_SMART_MODEL": "qwen-plus",
    "QWEN_EMBED_MODEL": "text-embedding-v3",
    "QWEN_REASON_MODEL": "qwq-32b",
    "MNEMOSYNE_DB": "/tmp/mnemosyne.db",
    "TAIR_URL": "redis://your-tair-endpoint:6379"
  }'
```

## Step 4: Create HTTP trigger
```bash
aliyun fc CreateTrigger \
  --service-name mnemosyne \
  --function-name mnemosyne-api \
  --trigger-name http-trigger \
  --trigger-type http \
  --trigger-config '{"authType":"anonymous","methods":["GET","POST"]}'
```

## Step 5: Verify deployment
```bash
# Test health endpoint
curl https://your-fc-endpoint/health

# Test with DashScope proof
DASHSCOPE_API_KEY=sk-xxxx python alibaba_cloud_proof.py --all
```

## Step 6: Record proof video
Screen-record showing:
1. Function Compute console → function running
2. `curl https://your-endpoint/health` → `{"status":"ok"}`
3. DashScope console → API call logs
4. `python alibaba_cloud_proof.py --all` → all green checkmarks

## Quick alternative: Alibaba Cloud ECS + uvicorn
```bash
# On ECS instance
pip install -r requirements.txt
DASHSCOPE_API_KEY=sk-xxxx MOCK_MODE=0 python main.py api
# Server on port 8000, public IP
```
