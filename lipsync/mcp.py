#!/usr/bin/env python3
"""Cliente mínimo MCP (streamable HTTP, SSE) para kaggle.com/mcp."""
import json, sys, urllib.request, re

TOKEN = open('/home/user/factibilidad-cine-cpu/.privado/kaggle_token.txt').read().strip()
URL = "https://www.kaggle.com/mcp"

def rpc(method, params=None, rid=1, timeout=120):
    body = json.dumps({"jsonrpc":"2.0","id":rid,"method":method,"params":params or {}}).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode('utf-8', 'replace')
    # puede venir como SSE
    out = []
    for chunk in raw.split('\n'):
        if chunk.startswith('data:'):
            out.append(json.loads(chunk[5:].strip()))
    if not out:
        out = [json.loads(raw)]
    return out[-1]

def call(tool, args, rid=3):
    resp = rpc("tools/call", {"name": tool, "arguments": args}, rid=rid)
    return resp

def text_of(resp):
    try:
        c = resp['result']['content']
        return "\n".join(x.get('text','') for x in c if x.get('type')=='text')
    except Exception:
        return json.dumps(resp)[:2000]

if __name__ == "__main__":
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    print(text_of(call(tool, args)))
