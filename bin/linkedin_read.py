#!/usr/bin/env python3
"""Read-only LinkedIn access through the local mcp-server-linkedin (stdio JSON-RPC).

Usage:
  linkedin_read.py inbox [limit]
  linkedin_read.py conversation <thread_id>

Only read tools are allowed; anything else is refused here.
"""
import json
import os
import subprocess
import sys

READ_TOOLS = {"get_inbox", "get_conversation", "search_conversations", "get_session_status"}
CMD = ["uvx", "mcp-server-linkedin==4.31.0"]


def rpc(proc, msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    if "id" not in msg:
        return None
    while True:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("server closed")
        data = json.loads(line)
        if data.get("id") == msg["id"]:
            return data


def call(tool, args):
    if tool not in READ_TOOLS:
        raise SystemExit(f"refused: {tool} is not a read tool")
    env = dict(os.environ, UV_HTTP_TIMEOUT="300")
    proc = subprocess.Popen(CMD, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, env=env)
    try:
        rpc(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "task-inbox", "version": "1"}}})
        rpc(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        res = rpc(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                         "params": {"name": tool, "arguments": args}})
    finally:
        proc.stdin.close()
        proc.terminate()
    if "error" in res:
        return json.dumps(res["error"])
    parts = res["result"].get("content", [])
    return "\n".join(p.get("text", "") for p in parts)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "inbox":
        print(call("get_inbox", {"limit": int(sys.argv[2]) if len(sys.argv) > 2 else 30}))
    elif what == "conversation":
        print(call("get_conversation", {"thread_id": sys.argv[2]}))
    elif what == "tools":
        print(call("get_session_status", {}))
