#!/bin/bash
# Phoenix MCP Server启动脚本
# 确保使用Hermes venv（包含mcp SDK）
source /home/simon/.hermes/hermes-agent/venv/bin/activate
exec python3 /home/simon/.hermes/phoenix/phoenix_mcp_server.py
