#!/bin/sh
# Step 7 examples, run in a throwaway copy so no fake lesson or result touches the real files.
# TEST DATA: every number below is made up.
SRC=$(cd "$(dirname "$0")/.." && pwd)
T=${1:-$(mktemp -d)}/agent-copy
rm -rf "$T"; mkdir -p "$T/jobs/supplend" "$T/.claude"
cd "$SRC" && cp -r agent.py agents vagent clients config.json office templates learning CHANGELOG.md "$T"/ && cp -r .claude/skills "$T/.claude/" && cp -r jobs/supplend/demo-test "$T/jobs/supplend/"
cd "$T" && rm -f jobs/supplend/demo-test/results.jsonl
run() { echo; echo "\$ python agent.py $*"; python agent.py "$@"; echo "(exit $?)"; }
J=jobs/supplend/demo-test
echo "=== 1. Hook example (TEST DATA)"
run result $J A spend=910 impressions=39500 views_3s=12245 thruplays=4041 roas=1.8 --note "TEST DATA"
run result $J B spend=820 impressions=41000 views_3s=5740 thruplays=1320 roas=0.9 --note "TEST DATA"
echo "=== 2. Too thin (TEST DATA)"
run result $J C spend=40 roas=0.5 --note "TEST DATA"
run lessons list
echo "=== 3. Refusals"
run lessons approve L001 --reason "test" --to .claude/skills/hooks/SKILL.md
run lessons approve L001 --reason "test" --general --to .claude/skills/supplend/SKILL.md
run lessons add --scope general --source feedback --to .claude/skills/hooks/SKILL.md --evidence "Runard's note" --text "Ask Carlos before a mistake hook"
run lessons approve L001
echo "=== 4. Approve (in this copy only)"
run lessons approve L001 --reason "TEST: demo of the approve step, not a real decision"
echo "--- clients/supplend/lessons.md now ends with:"; tail -1 clients/supplend/lessons.md
echo "--- CHANGELOG.md now ends with:"; tail -1 CHANGELOG.md
run lessons for supplend
python - <<'PY'
import sys; sys.path.insert(0, ".")
from vagent import learning
print("Loaded for the demo-luma fixture:", learning.applies("demo-luma", "tests/fixtures/clients") or "nothing")
PY
echo "=== 5. Expiry sweep (dates moved into the past in this copy)"
run lessons add --scope client:supplend --source research --kind trend --evidence "TEST: a trend note, dated source" --text "TEST: green-screen openers are trending"
python -c "import re,pathlib;f=pathlib.Path('learning/inbox.md');t=f.read_text(encoding='utf-8');i=t.index('## L002');f.write_text(t[:i]+re.sub(r'- expires: .*','- expires: 2026-11-01',t[i:],count=1),encoding='utf-8')"
sed -i 's/^| L001 | \([0-9-]*\) | [0-9-]* |/| L001 | \1 | 2026-11-08 |/' clients/supplend/lessons.md
run lessons list
run lessons sweep
run lessons list
run lessons retire L001 --reason "TEST: demo of retire"
tail -1 clients/supplend/lessons.md; tail -1 CHANGELOG.md
echo "=== the inbox in this copy"; cat learning/inbox.md
