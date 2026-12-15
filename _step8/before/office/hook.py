"""Claude Code hook: forwards each tool call (Bash, Read, Grep...) to the AI Office so you can watch it.
Never blocks Claude: any error is ignored and it always exits 0."""
import json
import sys
import urllib.request

try:
    data = sys.stdin.read()
    req = urllib.request.Request("http://127.0.0.1:8765/api/hook", data=data.encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=0.5).read()
except Exception:
    pass
sys.exit(0)
