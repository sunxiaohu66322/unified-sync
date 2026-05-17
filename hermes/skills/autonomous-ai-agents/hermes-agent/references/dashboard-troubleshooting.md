# Hermes Dashboard Troubleshooting Reference

Detailed debugging path for dashboard issues. Condensed from a real session (2026-05-09).

## Architecture

```
Browser → http://192.168.0.194:9119 → uvicorn (hermes_cli/web_server.py)
                                         ├── /sessions          → SPA HTML (with embedded session token)
                                         ├── /assets/*.js,*.css → Static files
                                         └── /api/*             → REST API (Bearer token auth)
                                              ├── /api/sessions?limit=20
                                              ├── /api/sessions/{id}/messages
                                              ├── /api/config
                                              └── /api/providers
```

The session token is ephemeral — generated on each dashboard start via `secrets.token_urlsafe(32)`. It's injected into the HTML as `window.__HERMES_SESSION_TOKEN__="..."`. All `/api/*` routes require `Authorization: Bearer {token}`.

## Debugging Flowchart

```
Dashboard not accessible?
├── Can you reach the port?
│   ├── ss -tlnp | grep 9119 → nothing listening
│   │   └── Start the service: systemctl --user start hermes-dashboard
│   └── Port listening but 502/timeout
│       ├── From localhost: works? → proxy issue (see below)
│       └── From localhost: fails? → check dashboard process logs
├── Page loads but messages don't show?
│   ├── Check browser console for 401 errors → stale token, refresh page
│   ├── Check browser console for network errors → proxy/CORS issue
│   └── Test API directly with raw socket (bypass proxy)
└── Dashboard keeps dying?
    └── Use systemd with Restart=always (not on-failure)
```

## Proxy Interference (Most Common 502 Cause)

**Symptom**: `curl http://192.168.0.194:9119/sessions` returns 502, but raw socket test returns 200.

**Root cause**: Environment variables `http_proxy`/`https_proxy` cause Python's `urllib` and `curl` to route requests through the proxy (e.g., `http://127.0.0.1:7890`). The proxy (Clash/Caddy) doesn't know how to handle local network requests and returns 502.

**Diagnosis**:
```bash
# Check proxy env vars
env | grep -i proxy

# Test with raw socket (bypasses proxy entirely)
python3 -c "
import socket
s = socket.socket()
s.settimeout(5)
s.connect(('192.168.0.194', 9119))
s.sendall(b'GET /sessions HTTP/1.1\r\nHost: 192.168.0.194:9119\r\nConnection: close\r\n\r\n')
data = b''
while True:
    try:
        chunk = s.recv(4096)
        if not chunk: break
        data += chunk
    except: break
s.close()
print(data.split(b'\r\n')[0].decode())
"
# If this returns "HTTP/1.1 200 OK" but curl returns 502 → proxy interference

# Test with urllib (uses proxy)
python3 -c "
import urllib.request
r = urllib.request.urlopen('http://192.168.0.194:9119/sessions', timeout=5)
print(r.status)
"
# If this returns 502 → confirms proxy issue
```

**Fix**: Clear proxy env vars in the systemd service:
```ini
Environment=http_proxy=
Environment=https_proxy=
Environment=HTTP_PROXY=
Environment=HTTPS_PROXY=
```

Or add to `no_proxy`: `192.168.0.0/16` (already in our setup but Python urllib may not respect it correctly for IP addresses).

## Systemd Service Setup

The dashboard should run as a systemd user service for automatic restart and boot-time startup.

**Service file**: `~/.config/systemd/user/hermes-dashboard.service`

Key settings:
- `Restart=always` (not `on-failure` — the process may exit cleanly but we still want restart)
- `RestartSec=5` (quick recovery)
- `StartLimitBurst=5` + `StartLimitIntervalSec=60` (prevent restart loops)
- `--host 0.0.0.0` (bind to all interfaces for LAN access)
- `--insecure` (required to bind to 0.0.0.0 — dashboard exposes API keys without auth)
- `--no-open` (don't try to open browser on headless server)
- Clear proxy env vars (see above)

**Enable and start**:
```bash
systemctl --user daemon-reload
systemctl --user enable --now hermes-dashboard.service
loginctl enable-linger $USER  # survive logout
```

**Verify crash recovery**:
```bash
kill -9 $(pgrep -f "hermes_cli.main dashboard")
sleep 8
systemctl --user status hermes-dashboard.service  # should show active (running) with new PID
```

## API Testing Cheat Sheet

```bash
# Get session token from HTML
TOKEN=$(python3 -c "
import socket, re
s = socket.socket()
s.settimeout(5)
s.connect(('127.0.0.1', 9119))
s.sendall(b'GET /sessions HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n')
data = b''
while True:
    try:
        chunk = s.recv(8192)
        if not chunk: break
        data += chunk
    except: break
s.close()
m = re.search(r'__HERMES_SESSION_TOKEN__\s*=\s*\"([^\"]+)\"', data.decode(errors='replace'))
print(m.group(1) if m else '')
")

# List sessions (raw socket, bypasses proxy)
python3 -c "
import socket, json
s = socket.socket()
s.settimeout(10)
s.connect(('127.0.0.1', 9119))
req = f'GET /api/sessions?limit=5 HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Bearer $TOKEN\r\nConnection: close\r\n\r\n'
s.sendall(req.encode())
data = b''
while True:
    try:
        chunk = s.recv(65536)
        if not chunk: break
        data += chunk
    except: break
s.close()
parts = data.split(b'\r\n\r\n', 1)
j = json.loads(parts[1])
print(f'Sessions: {len(j.get(\"sessions\", []))}')
"
```

## Sessions API — Source Filtering

`GET /api/sessions` supports optional source filtering:

```
GET /api/sessions?limit=20&offset=0                    # default: cron excluded
GET /api/sessions?source=cli                          # only cli sessions
GET /api/sessions?exclude_sources=cron,delegate         # hide cron and delegate
GET /api/sessions?exclude_sources=                      # show ALL (empty string = no exclusion)
```

**Default behavior**: cron sessions are automatically excluded to reduce UI noise. This is the behavior when neither `source` nor `exclude_sources` is specified.

The `source` field values: `cli`, `cron`, `telegram`, `discord`, `slack`, `gateway`, `delegate`.

**Implementation**: The filtering is done in `hermes_state.list_sessions_rich()` which accepts `source` and `exclude_sources` params, and `session_count()` was extended to support the same filtering for accurate pagination totals.

## Session Title Generation — Session ID Append Bug

**The problem**: Session titles were being appended with the session ID (e.g., `"noVNC启动修复、VNC服务配置、自动连接设置 20260509_192317_c72dbb"`), making titles unnecessarily long.

**Two root cause locations**:
1. `run_agent.py` line ~9146: compression continuation appended `self.session_id` to propagated title
2. `cron/scheduler.py` line ~1249: cron exit title appended `_cron_session_id`

**Fix**: Removed the `f"{title} {session_id}"` append logic in both files. The session ID is already visible as the `id` field — it does not need to be in the title.

**Database cleanup**: 892 existing titles were cleaned via direct SQLite update. Use `PRAGMA busy_timeout = 60000` if the database is locked by another process.

## Title Uniqueness Index — Had to be Downgraded

**Problem**: The `idx_sessions_title_unique` UNIQUE index on `sessions(title)` caused conflicts when stripping session IDs from titles across multiple compression continuations of the same conversation. Example: `AI任务系统预算与限制优化 #2` was already taken by session A, so session B (same logical conversation) couldn't use it after cleanup, leaving the ugly ID-suffixed title.

**Fix**: Changed `CREATE UNIQUE INDEX` → `CREATE INDEX` in `hermes_state.py` init code. Removed the uniqueness check in `set_session_title()` — it now writes the title without enforcing uniqueness.

## Frontend Modification and Rebuild

When modifying dashboard UI (sessions page, etc.):

1. **Source**: `~/.hermes/hermes-agent/web/src/` (TypeScript/React)
2. **API client**: `~/.hermes/hermes-agent/web/src/lib/api.ts`
3. **Sessions page**: `~/.hermes/hermes-agent/web/src/pages/SessionsPage.tsx`

**Build**: `cd ~/.hermes/hermes-agent/web && npm run build`
Output: `~/.hermes/hermes-agent/hermes_cli/web_dist/assets/`

**API signature change** (2026-05-09): `getSessions(limit, offset, excludeSources?)` — third param is a comma-separated string of sources to exclude. Pass `""` (empty string) to show all including cron.

**After rebuild**: `fuser -k 9119/tcp; sleep 2; systemctl --user restart hermes-dashboard.service`

**Important**: Running Hermes processes (CLI, gateway) load code from `~/.hermes/hermes-agent/` source. The dashboard serves pre-built assets from `web_dist/`. Source file changes without rebuild have zero effect.

## Firewall Notes

The dashboard port (9119) must be open in both iptables AND nftables (dual-layer firewall on 1号Linux):

```bash
# Check iptables
sudo iptables -L INPUT -n | grep 9119

# Check nftables
sudo nft list ruleset | grep 9119

# If missing, add to nftables
sudo nft add element inet filter allowed_tcp_ports { 9119 }
```

## Token Authentication Details

- Token generated per server start: `_SESSION_TOKEN = secrets.token_urlsafe(32)` in `web_server.py`
- Injected into HTML: `<script>window.__HERMES_SESSION_TOKEN__="...";</script>`
- API auth: `Authorization: Bearer {token}` header
- Public endpoints (no auth needed): `/api/health`, `/api/gateway/status`
- Dashboard restart = new token = old browser tabs get 401 → refresh page
