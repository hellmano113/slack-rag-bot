# Slack / Web RAG 问答 Bot

员工在 Slack @Bot 或私信提问，Bot 从知识库检索标准答案自动回复；
**解决不了的问题自动转到私密频道 @负责人**，人工在话题串回复后 Bot 转发回员工。
所有问题同步记录到日志频道，区分 Bot 处理 / 转人工 / 人工已处理。
另带一个 Web 聊天入口，与 Slack 共用同一知识库核心。

例：问「我应该如何归还电脑」-> 回「Please contact your local admin.」

## 架构
- `core.py` 知识库核心：关键词 + 双字片段相似度检索，`answer_with_status()` 返回能否解决/答案/置信分
- `knowledge.yaml` 知识库：每条 question / keywords / answer，中英文均可
- `bot.py` Slack 入口（Socket Mode，无需公网地址）：自动回复、转人工、人工回复转发、日志记录、自动创建私密频道
- `web/server.py` Web 入口：单页聊天界面 + `POST /api/ask`
- `channels.json` / `escalations.json` 运行状态（不入库）
- `.env` Slack Token（不入库，参考 `.env.example`）

## 流程
1. 员工 @Bot 或私信提问
2. Bot 能解决 -> 自动回复，日志频道记 🤖 Bot已处理
3. Bot 解决不了 -> 转私密频道 `#it-help-escalations` 并 @负责人，通知员工已转人工，日志记 🆘 转人工
4. 负责人在转交话题串回复 -> Bot 转发回员工原话题，日志记 ✅ 人工已处理

## 在 Slack 后台创建 App（一次性）
1. https://api.slack.com/apps -> Create New App -> From scratch，选工作区
2. Socket Mode -> Enable，生成 App-Level Token（connections:write），记为 `SLACK_APP_TOKEN` (xapp-...)
3. OAuth & Permissions -> Bot Token Scopes：
   app_mentions:read, chat:write, im:history, im:read, im:write,
   channels:manage, channels:read, groups:write, groups:read, groups:history,
   users:read, users:read.email
4. Event Subscriptions -> Enable，Subscribe to bot events：app_mention, message.im, message.groups
5. App Home -> 启用 Messages Tab 并允许用户发消息
6. Install App -> Install to Workspace，得到 Bot User OAuth Token，记为 `SLACK_BOT_TOKEN` (xoxb-...)

## 运行
```bash
pip install -r requirements.txt
cp .env.example .env   # 填入两个 Token
./run.sh               # Slack Bot（自动重启）
python3 web/server.py 8765   # Web 入口（可选）
```
首次启动自动创建私密频道 `#it-help-escalations` 与 `#it-help-log` 并邀请负责人
（负责人邮箱由环境变量 `OWNER_EMAIL` 指定）。

## 扩充知识库
往 `knowledge.yaml` 加条目即可（question / keywords / answer），重启生效。
后续可升级：文档切分 + 向量检索 + LLM 生成式回答（真 RAG），`core.py` 接口已预留。
