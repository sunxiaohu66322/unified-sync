---
name: Hermes Phoenix Server Setup
description: Server 192.168.0.194 Hermes + Phoenix Open setup details and troubleshooting
type: project
originSessionId: b69e601e-eef9-4561-8ed4-859e4817eb9d
---
## Server: simon@192.168.0.194

### Key Services
- **Hermes Gateway**: PID in gateway_state.json, listens on port 8642, auth key: `hermes_secret_key`
- **Hermes WebUI**: systemd user service `hermes-webui`, port 30003, accessed via nginx on port 80 at `/ui/`
- **Phoenix Daemon**: systemd user service `phoenix-daemon`, port 8643, all subsystems active
- **Phoenix Open**: `/home/simon/.hermes/phoenix-open/`, venv at `venv/`, config at `config.json`
- **XFYun Astron Code**: Main model, streaming only (non-streaming quota exhausted), API key in `.env`

### Phoenix Daemon (port 8643)
- **Service**: `systemctl --user start/stop/status phoenix-daemon`
- **Log**: `/tmp/phoenix_daemon.log`
- **API Endpoints**:
  - `POST /process` — Route + memory extract + interaction tracking
  - `GET /health` — Full health check
  - `GET /memory` — Memory stats
  - `POST /memory/query` — Query relevant memories
  - `POST /evolve` — Trigger evolution
  - `POST /report` — Report model result for self-heal
  - `POST /shutdown` — Graceful shutdown
- **Active subsystems**: Memory (3-layer), Self-heal (antibody), Evolution (auto every 10 interactions), Workflow, Sandbox, Consciousness, Prediction, Desktop
- **Data dir**: `/home/simon/.hermes/phoenix/data/` (facts at `memory/facts.json`, sessions at `memory/session_*.json`)

### Hermes Hook: phoenix-routing
- **Path**: `/home/simon/.hermes/hooks/phoenix-routing/`
- **Events**: agent:start, session:start, agent:end
- **Behavior**: On start → calls Phoenix /process for memory extraction + routing; On end → reports result for self-heal

### Critical: Firewall PORT_GUARD
Server has iptables PORT_GUARD chain with REJECT-all-default policy. New ports must be explicitly added:
```
sudo iptables -I PORT_GUARD 1 -p tcp --dport PORT -j ACCEPT
sudo sh -c 'iptables-save > /etc/iptables/rules.v4'  # persist
```
Open ports: 8642 (gateway), 8643 (phoenix daemon), 30003 (webui), 80 (nginx), 22 (ssh), 443

### Why: WebUI showed "未连接" — firewall blocked port 8642, gateway couldn't be reached by health check

### How to apply: When adding any new service port on this server, always add it to PORT_GUARD and persist