# 项目搭建全记录（从注册 Slack 到新建 Channel）

本文记录本项目从零到上线的所有实际操作步骤，包括账号注册、Bot App 创建、
权限管理、代码搭建、转人工流程升级与频道创建。Token 等敏感信息不记录在此。

日期：2026-12-15
工作区：Hao's Workspace（haosworkspaceco.slack.com）
Bot：IT Help Bot（App ID: A0CSMDHSU05，Bot 用户名 it_help_bot）
GitHub：https://github.com/hellmano113/slack-rag-bot（公开仓库）

---

## 1. 注册 Slack 账号与创建工作区

1. 打开 Slack 注册页，选择「新建工作区」路线（非加入已有工作区）
2. 填写注册邮箱 danny.luk.mo@gmail.com，通过 reCAPTCHA 验证
3. Slack 向邮箱发送验证码，填入验证码完成邮箱验证
4. 设置显示名：Hao
5. 设置工作区名称：Hao's Workspace，系统分配地址 haosworkspaceco.slack.com
6. 选择免费版，未邀请其他成员，未付费升级
7. 登录方式：邮箱验证码登录，未设置密码（Slack 现行注册流程默认无密码）

## 2. 搭建 Bot 程序（服务器端）

在服务器 `~/workspace/slack-rag-bot/` 下创建项目：

| 文件 | 作用 |
|---|---|
| `knowledge.yaml` | 知识库：每条含 question / keywords / answer |
| `core.py` | 知识库核心：关键词命中加分 + 双字片段相似度检索 |
| `bot.py` | Slack 入口：Socket Mode 长连接监听事件并回复 |
| `web/server.py` | Web 入口：单页聊天界面 + `POST /api/ask` |
| `requirements.txt` | 依赖：slack_bolt、pyyaml |
| `.env` | 存放两个 Slack Token，文件权限 600，不进 Git |
| `.env.example` | Token 占位说明（进 Git） |
| `run.sh` | 启动脚本（后升级为自动重启循环） |

知识库初始 3 条：归还电脑、VPN 连不上、忘记密码。
例：问「我应该如何归还电脑」→ 回「Please contact your local admin.」

检索逻辑：问题与每条记录算分（关键词命中加分、关键词越长权重越高；
双字片段重合率计相似度），总分 ≥ 阈值才算命中，否则走兜底/转人工。

## 3. 在 Slack 后台创建 Bot App

入口：https://api.slack.com/apps

1. Create New App → From scratch
2. App Name：`IT Help Bot`，选择工作区 Hao's Workspace
3. 创建向导要求先安装授权，点击 Allow 完成首次安装

## 4. 权限管理（第一版）

### 4.1 Socket Mode
- Socket Mode 页面 → Enable Socket Mode
- 生成 App-Level Token：名称 `socket`，scope `connections:write`
- 得到 xapp- 开头的 Token，写入服务器 `.env` 的 `SLACK_APP_TOKEN`
- 作用：Bot 主动与 Slack 建立 WebSocket 长连接收事件，无需公网 IP/域名/端口

### 4.2 Bot Token Scopes（第一版 5 项）
OAuth & Permissions → Bot Token Scopes 添加：
- `app_mentions:read` 读取 @提及
- `chat:write` 发送消息
- `im:history` 读取私信历史
- `im:read` 查看私信频道
- `im:write` 发起私信

### 4.3 Event Subscriptions（第一版）
- Enable Events 开启
- Subscribe to bot events 添加：`app_mention`、`message.im`
- Save Changes 保存

### 4.4 App Home
- 启用 Messages Tab
- 勾选「Allow users to send Slash commands and messages from the messages tab」
- 作用：员工可直接私信 Bot 提问

### 4.5 安装
- Install App → Install to Workspace → Allow
- 得到 Bot User OAuth Token（xoxb- 开头），写入 `.env` 的 `SLACK_BOT_TOKEN`
- 验证：`auth.test` 返回 team=Hao's Workspace、user=it_help_bot

### 4.6 上线踩坑
- 服务器出网走代理，Bot 首次连接 Slack 失败
- 修复：SocketModeHandler 传入 `proxy` 参数（读取环境变量 https_proxy）
- 之后连接正常，Bot 进程常驻运行

## 5. Web 入口

- `web/server.py`：Python 标准库 HTTP 服务，零额外依赖
- `GET /` 聊天页面（手机/电脑自适应），`POST /api/ask` 问答接口
- 与 Slack Bot 共用 `core.py` 知识库核心
- 本地验证通过；对外开放需 Cloudflare Tunnel / Tailscale Funnel / 自有域名（未开通）

## 6. 推送到 GitHub

1. 项目初始化 Git（main 分支），`.gitignore` 排除 `.env`、`.venv/`、日志
2. GitHub 设备授权登录（github.com/login/device 输入一次性验证码）
3. 创建公开仓库 `hellmano113/slack-rag-bot` 并推送
4. Token 不进仓库，仅 `.env.example` 占位

## 7. 升级：转人工流程 + 日志频道

需求：Bot 能解决自动回复；解决不了流转到私密频道 @负责人处理；
另设日志频道记录全部问题及 Bot/人工处理结果。

### 7.1 权限管理（第二版，新增 7 项 scope）
OAuth & Permissions → Bot Token Scopes 新增：
- `channels:manage` 创建/管理公开频道
- `channels:read` 查看频道列表
- `groups:write` 创建/管理私密频道
- `groups:read` 查看私密频道
- `groups:history` 读取私密频道消息（识别人工回复）
- `users:read` 查看用户信息
- `users:read.email` 按邮箱查用户（定位负责人）

合计 12 项 scope。

### 7.2 Event Subscriptions（第二版）
- Subscribe to bot events 新增：`message.groups`（私密频道消息）
- 现有事件：`app_mention`、`message.im`、`message.groups`
- Save Changes，页面提示 Success

### 7.3 重新安装授权
- Install App → Reinstall to Workspace → Allow
- 授权页列出全部 12 项 scope，完成后显示安装成功
- Bot Token 未轮换（与之前相同），无需更新 `.env`

### 7.4 代码升级
- `core.py` 新增 `answer_with_status()`：返回能否解决、答案、命中条目、置信分
- `bot.py` 重写流程：
  1. 员工 @Bot 或私信提问
  2. 能解决 → 自动回复（频道内用话题串），日志记 🤖 Bot已处理
  3. 解决不了 → 发私密频道 `#it-help-escalations` 并 @负责人，
     通知员工「已转交人工」，日志记 🆘 转人工
  4. 负责人在转交话题串回复 → Bot 转发回员工原话题，日志记 ✅ 人工已处理
- `run.sh` 改为自动重启循环（进程退出 5 秒后拉起，应对代理断线）
- 运行状态文件：`channels.json`（频道/负责人 ID）、`escalations.json`（转交记录），均不进 Git

### 7.5 新建 Channel（Bot 自动创建）
Bot 首次以新权限启动时自动执行：
1. 按负责人邮箱 `users.lookupByEmail` 查到负责人用户 ID
2. `conversations.list` 检查频道是否已存在（防重复创建）
3. `conversations.create` 创建私密频道：
   - `#it-help-escalations`（私密）：待人工处理问题，@负责人
   - `#it-help-log`（私密）：全部问题记录，区分 Bot/人工处理结果
4. `conversations.invite` 把负责人拉入两个频道
5. 频道 ID 写入 `channels.json`，后续启动直接复用

踩坑：服务器代理偶发断线，创建频道时出现「服务端已创建但回执丢失」，
重试报 `name_taken`；修复为捕获该错误后重新列表查找频道 ID，并增量保存配置。

### 7.6 测试验证
模拟员工提问两条：
1. 「我应该如何归还电脑」→ Bot 私信自动回复
   「Please contact your local admin.」，`#it-help-log` 记 🤖 Bot已处理
2. 「我的电脑蓝屏了怎么办」→ Bot 回复员工「已转交人工处理」，
   `#it-help-escalations` 出现 🆘 待人工处理并 @负责人，
   `#it-help-log` 记 🆘 转人工
3. 待负责人回复话题串后验证转发与 ✅ 人工已处理日志

已知小问题：代理断线导致回执丢失时 SDK 会重试，个别回复可能重复发送，
后续加防重复处理。

## 8. 当前状态汇总

- Slack 工作区、Bot App、12 项权限、3 个事件订阅：已生效
- 私密频道 `#it-help-escalations`、`#it-help-log`：已创建，负责人在内
- Bot 进程：服务器常驻运行，自动重启
- Web 入口：本地可用，未对外开放
- GitHub：公开仓库同步更新，Token 与运行状态不入库
- 知识库：3 条示例，待补充真实 FAQ/文档，可升级向量 RAG

---

## 9. Slack 权限变化控制

### 9.1 工作区角色
- Owner（所有者）：最高权限，改所有设置、管理工作区
- Admin（管理员）：管理成员、频道、应用，不能动 Owner
- Member（成员）：默认可建频道、发消息
- Guest（访客）：付费版功能，只能进指定频道
- 工作区设置可控制：谁能建公开/私密频道、谁能邀请成员、谁能改频道名等

### 9.2 频道权限
- 公开频道：全体成员可见可加入
- 私密频道：仅受邀成员可见；本项目 `#it-help-escalations`、`#it-help-log`
  均为私密频道，普通员工看不到转人工记录与问题日志
- 私密频道不能转公开；公开频道可转私密；成员可被移除

### 9.3 应用（Bot）权限控制
- Bot 权限由 OAuth Scopes 决定，只能做 scope 允许的操作
- 工作区可设置应用安装策略：仅 Admin 可安装 / 成员安装需 Admin 审批，
  防止员工私自安装第三方应用带走数据
- 已安装应用可在后台随时撤销授权或卸载，Token 立即失效
- Bot Token（xoxb-）与 App-Level Token（xapp-）可单独轮换/撤销

### 9.4 本项目权限变化记录
| 阶段 | Scope 数量 | 变化 |
|---|---|---|
| 第一版上线 | 5 | app_mentions:read、chat:write、im:history、im:read、im:write |
| 转人工升级 | 12 | 新增 channels:manage、channels:read、groups:write、groups:read、groups:history、users:read、users:read.email |

事件订阅变化：第一版 app_mention、message.im；升级新增 message.groups。
每次 scope 变化后必须 Reinstall to Workspace 重新授权才生效；
本项目两次安装均由 Owner 本人授权，Token 未轮换。

相对敏感的 scope 及用途：
- `groups:history` 读私密频道消息：仅 Bot 所在频道，识别人工回复必需
- `channels:manage` / `groups:write` 建频道：自动创建两个私密频道用，
  频道建好后可收回
- `users:read.email` 查成员邮箱：按邮箱定位负责人用，可收回

最小权限建议：日常运行只需收发消息、读转人工频道相关 scope；
建频道、查邮箱等一次性权限用完可移除，移除后需重新安装授权。
