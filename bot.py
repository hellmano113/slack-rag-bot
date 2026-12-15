"""Slack 入口（Socket Mode）。知识库逻辑在 core.py。"""
import os, re
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from core import answer

app = App(token=os.environ["SLACK_BOT_TOKEN"])

@app.event("app_mention")
def on_mention(event, say):
    text = re.sub(r"<@[^>]+>", "", event.get("text", "")).strip()
    say(answer(text), thread_ts=event.get("ts"))

@app.event("message")
def on_dm(event, say):
    if event.get("channel_type") == "im" and not event.get("bot_id"):
        say(answer(event.get("text", "")))

if __name__ == "__main__":
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"],
                      proxy=os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")).start()
