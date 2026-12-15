"""What each test run loaded and said. python _step4/loads.py file.jsonl ..."""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, "tests")
from test_skills import leaks
for f in sys.argv[1:]:
    print("=====", f)
    for line in open(f, encoding="utf-8"):
        d = json.loads(line)
        if d["type"] == "assistant":
            for c in d["message"]["content"]:
                if c["type"] == "tool_use":
                    print(c["name"], json.dumps(c["input"], ensure_ascii=False))
                elif c["type"] == "text":
                    print("TEXT leaks:", leaks(c["text"])); print(c["text"])
        elif d["type"] == "user":
            t = json.dumps(d["message"], ensure_ascii=False)
            if leaks(t): print("   result has client words:", sorted(set(leaks(t)))[:8])
        elif d["type"] == "result":
            print("RESULT", d["subtype"], d["num_turns"], d["session_id"], d.get("permission_denials"))
