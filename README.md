# Slack RAG 问答 Bot

员工 @Bot 或私信提问，Bot 从 `knowledge.yaml` 检索标准答案回复；无命中给兜底回复。
例：问「我应该如何归还电脑」-> 回「Please contact your local admin.」

## 在 Slack 后台创建 App（一次性，约 3 分钟）
1. 打开 https://api.slack.com/apps -> Create New App -> From scratch，选工作区 Hao's Workspace
2. Socket Mode -> Enable，生成 App-Level Token（connections:write），记为 SLACK_APP_TOKEN (xapp-...)
3. OAuth & Permissions -> Bot Token Scopes 加：app_mentions:read, chat:write, im:history, im:read, im:write
4. Event Subscriptions -> Enable，Subscribe to bot events 加：app_mention, message.im
5. Install App -> Install to Workspace，得到 Bot User OAuth Token，记为 SLACK_BOT_TOKEN (xoxb-...)
6. 在频道里 /invite @你的Bot，或直接私信 Bot 提问

## 运行
pip install -r requirements.txt
SLACK_BOT_TOKEN=xoxb-... SLACK_APP_TOKEN=xapp-... python bot.py

## 扩充知识库
往 knowledge.yaml 加条目即可（question / keywords / answer），重启生效。
后续可升级：文档切分 + 向量检索 + LLM 生成式回答（真 RAG），retrieve() 接口已预留。
