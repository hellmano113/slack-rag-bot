"""Slack 入口（Socket Mode）。
流程：员工提问 -> Bot能解决则自动回复；解决不了则转私密频道 @负责人 处理，
人工在转交话题串回复后，Bot 自动转发回员工原话题。
所有问题（Bot处理/人工处理）同步记录到日志频道。
频道与负责人由 channels.json 配置（首次运行自动创建频道并写入）。
"""
import json, os, re, threading
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from core import answer_with_status

BASE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(BASE, "channels.json")
STATE_PATH = os.path.join(BASE, "escalations.json")
OWNER_EMAIL = os.environ.get("OWNER_EMAIL", "danny.luk.mo@gmail.com")
ESCALATION_CHANNEL = "it-help-escalations"   # 私密：答不了的问题转这里 @负责人
LOG_CHANNEL = "it-help-log"                  # 全部问题记录：Bot处理/人工处理结果
_lock = threading.Lock()

app = App(token=os.environ["SLACK_BOT_TOKEN"])
client = app.client

def load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def ensure_setup():
    cfg = load_json(CFG_PATH, {})
    if cfg.get("escalation_channel") and cfg.get("log_channel") and cfg.get("owner_id"):
        return cfg
    # 找负责人用户ID
    if not cfg.get("owner_id"):
        try:
            r = client.users_lookupByEmail(email=OWNER_EMAIL)
            cfg["owner_id"] = r["user"]["id"]
        except Exception as e:
            print("lookup owner failed:", e)
    # 列出现有频道
    existing = {}
    cursor = None
    while True:
        r = client.conversations_list(types="public_channel,private_channel", limit=200, cursor=cursor)
        for c in r["channels"]:
            existing[c["name"]] = c["id"]
        cursor = r.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    for key, name, private in [("escalation_channel", ESCALATION_CHANNEL, True),
                               ("log_channel", LOG_CHANNEL, True)]:
        if not cfg.get(key):
            if name in existing:
                cfg[key] = existing[name]
            else:
                try:
                    r = client.conversations_create(name=name, is_private=private)
                    cfg[key] = r["channel"]["id"]
                    print(f"created channel #{name} ({'private' if private else 'public'})")
                except Exception as e:
                    # 连接中断时服务端可能已创建成功，重新列表查找
                    if "name_taken" not in str(e):
                        raise
                    r = client.conversations_list(types="public_channel,private_channel", limit=200)
                    for c in r["channels"]:
                        if c["name"] == name:
                            cfg[key] = c["id"]
                    if not cfg.get(key):
                        raise
            save_json(CFG_PATH, cfg)
        # 把负责人拉进频道（私密频道需要成员才能看）
        if cfg.get("owner_id"):
            try:
                client.conversations_invite(channel=cfg[key], users=cfg["owner_id"])
            except Exception:
                pass  # 已在频道内等情况忽略
    save_json(CFG_PATH, cfg)
    return cfg

CFG = None
def cfg():
    global CFG
    if CFG is None:
        CFG = ensure_setup()
    return CFG

def log_to_channel(text):
    try:
        client.chat_postMessage(channel=cfg()["log_channel"], text=text)
    except Exception as e:
        print("log failed:", e)

def handle_question(text, user_id, channel_id, thread_ts):
    """thread_ts: 回复员工时用的话题串（频道提问用原消息ts，私信为None直接发）"""
    solved, ans, kb_id, score = answer_with_status(text)
    if solved:
        client.chat_postMessage(channel=channel_id, text=ans, thread_ts=thread_ts)
        log_to_channel(f"🤖 *Bot已处理* | 提问人 <@{user_id}> | 问题：{text}\n回复：{ans}\n（知识库条目 {kb_id}，置信分 {score}）")
        return
    # 解决不了 -> 转私密频道 @负责人
    c = cfg()
    owner = c.get("owner_id")
    mention = f"<@{owner}>" if owner else "负责人"
    esc = client.chat_postMessage(
        channel=c["escalation_channel"],
        text=(f"🆘 *待人工处理* {mention}\n提问人：<@{user_id}>\n问题：{text}\n"
              f"Bot 未能从知识库找到答案（最高置信分 {score}）。\n"
              f"请在本话题串回复处理结果，Bot 会自动转发给员工。"))
    with _lock:
        state = load_json(STATE_PATH, {})
        state[esc["ts"]] = {"user_id": user_id, "channel_id": channel_id,
                            "thread_ts": thread_ts, "question": text, "status": "pending"}
        save_json(STATE_PATH, state)
    client.chat_postMessage(channel=channel_id, thread_ts=thread_ts,
                            text="这个问题我暂时没找到标准答案，已转交人工处理，处理结果会在这里回复你，请稍等。")
    log_to_channel(f"🆘 *转人工* | 提问人 <@{user_id}> | 问题：{text}\n状态：待处理（已转 #{ESCALATION_CHANNEL}）")

@app.event("app_mention")
def on_mention(event, say):
    text = re.sub(r"<@[^>]+>", "", event.get("text", "")).strip()
    if text:
        handle_question(text, event["user"], event["channel"], event.get("thread_ts") or event["ts"])

@app.event("message")
def on_message(event, say):
    if event.get("bot_id") or event.get("subtype"):
        return
    ctype = event.get("channel_type")
    if ctype == "im":
        text = event.get("text", "").strip()
        if text:
            handle_question(text, event["user"], event["channel"], None)
    elif ctype == "group":
        # 人工在转交频道话题串中的回复 -> 转发给员工
        thread_ts = event.get("thread_ts")
        if not thread_ts:
            return
        with _lock:
            state = load_json(STATE_PATH, {})
            rec = state.get(thread_ts)
            if not rec or rec.get("status") != "pending":
                return
            rec["status"] = "resolved"
            rec["handler"] = event["user"]
            rec["resolution"] = event.get("text", "")
            save_json(STATE_PATH, state)
        client.chat_postMessage(channel=rec["channel_id"], thread_ts=rec["thread_ts"],
                                text=f"人工处理结果：{rec['resolution']}")
        log_to_channel(f"✅ *人工已处理* | 提问人 <@{rec['user_id']}> | 问题：{rec['question']}\n"
                       f"处理人 <@{event['user']}> | 结果：{rec['resolution']}")

if __name__ == "__main__":
    c = cfg()
    print("setup ok:", {k: v for k, v in c.items()})
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"],
                      proxy=os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")).start()
