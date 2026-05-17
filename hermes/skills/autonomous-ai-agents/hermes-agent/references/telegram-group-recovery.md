# Telegram Group Chat Recovery

Session: 20260511_225409_0ddda5
Date: 2026-05-11

## Problem

御书房 Telegram forum group (ID: `-1003634907016`) lost connectivity with Hermes Gateway. Historical causes (all now fixed):

1. **Bot Token conflict** — Hermes 1 and 2 shared the same token, causing polling conflicts
2. **Model config errors** — `glm-5` sent to MiniMax API → session crashes
3. **No systemd guardian** — Gateway killed by `--replace` and never recovered
4. **Network/proxy timeouts** — Telegram API unreachable without proxy

## Recovery Steps

### 1. Fix config.yaml

```yaml
platforms:
  telegram:
    enabled: true
    token: <BOT_TOKEN>
    extra:
      allowed_users:
        - '7332222729'
      chat_id: '-1003634907016'           # Group supergroup ID (NOT DM chat ID)
      require_mention: false               # Bot responds without @mention
      free_response_chats:
        - '-1003634907016'                 # Group where Bot responds to all messages
      group_sessions_per_user: false       # Shared sessions per topic (not per user)
```

Key config fields explained:
- `chat_id`: The supergroup ID. For 御书房 this is `-1003634907016`. Previously was `-5142449168` (wrong group).
- `require_mention`: When `false`, Bot processes all messages in group. When `true`, only `/commands`, `@mentions`, and replies to Bot.
- `free_response_chats`: Explicit allowlist of chat IDs where Bot responds to all messages regardless of `require_mention`.
- `group_sessions_per_user`: `false` = all users in same topic share one session; `true` = each user gets own session.

### 2. Disable Group Privacy Mode (BotFather)

**This is the #1 cause of "Bot doesn't see group messages".**

Check current state:
```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getMe" --proxy socks5h://127.0.0.1:7890 | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['can_read_all_group_messages'])"
# False = privacy mode ON (Bot only sees /commands and @mentions)
# True = privacy mode OFF (Bot sees all messages)
```

Fix (manual, no API available):
1. Open @BotFather in Telegram
2. `/mybots` → select your Bot → **Bot Settings** → **Group Privacy** → **Turn off**
3. **Remove Bot from group and re-add** for change to take effect on existing groups

### 3. Forum (Topic) Groups

御书房 is a **forum group** (`is_forum: true`). Key behaviors:

- Sending messages **requires** `message_thread_id`. Without it: `Bad Request: TOPIC_CLOSED`
- Each topic has a unique `message_thread_id` (integer)
- Hermes maps each `(chat_id, thread_id)` pair to a separate session
- General topic ID is NOT always 1 — must be discovered

Discovering thread IDs:
```bash
# Method 1: getUpdates (only works if Bot has received messages in the group)
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates?limit=100" --proxy socks5h://127.0.0.1:7890

# Method 2: Try sending to known thread IDs from past session data
for tid in 599 662 5030 3627 5478 8132; do
  curl -s "https://api.telegram.org/bot<TOKEN>/sendMessage" \
    --proxy socks5h://127.0.0.1:7890 \
    -d "chat_id=-1003634907016" \
    -d "message_thread_id=$tid" \
    -d "text=test message" | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'tid=$tid: {\"OK\" if d.get(\"ok\") else d.get(\"description\")}')"
done
```

Known 御书房 thread IDs (as of 2026-05-11):
- 599, 609, 662, 681, 727, 874, 1039, 1078, 2114, 2319, 2336, 3475, 3627, 5030, 5478, 6801, 7768, 8132

### 4. Restart Gateway

```bash
systemctl --user restart hermes-gateway
# Wait for startup
sleep 8
# Verify Telegram connected
tail -20 ~/.hermes/logs/gateway.log | grep -i telegram
```

### 5. Verify

```bash
# Test sending to group via API
curl -s "https://api.telegram.org/bot<TOKEN>/sendMessage" \
  --proxy socks5h://127.0.0.1:7890 \
  -d "chat_id=-1003634907016" \
  -d "message_thread_id=599" \
  -d "text=Connection test"

# Test via Hermes send_message tool
# target format: telegram:<chat_id>:<thread_id>
# e.g. telegram:-1003634907016:599
```

## Pitfalls

1. **`TOPIC_CLOSED` error**: Forum group requires `message_thread_id`. Always include it.
2. **Bot doesn't receive messages**: Check `can_read_all_group_messages` via `getMe`. If `false`, must change via BotFather + re-add Bot to group.
3. **`channel_directory.json` empty**: Normal after restart — it populates when messages are received. Don't worry about it.
4. **Old `chat_id` in config**: If `chat_id` points to wrong group, Bot may connect but messages go to wrong place. Always verify with `getChat` API.
5. **Bot is admin but `can_manage_topics: false`**: Bot needs topic management permission to create forum topics. Set in group admin settings.
6. **Proxy required**: Telegram API needs proxy in China. Ensure `http_proxy`/`https_proxy` env vars or explicit proxy in systemd service.
