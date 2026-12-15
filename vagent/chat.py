"""Talk to the Manager. Used by python agent.py chat and by the message box in the office."""
import json
import re

from agents import manager, reviewer
from agents import visual
from . import spend, studio
from .core import BOSS, NAME, RULES, AgentError, Project, read_json, team, TITLES
from .providers import claude

ACTIONS = ["none", "start", "continue", "redo", "result"]
S = {"type": "string"}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reply", "action", "brief", "step", "ad", "metrics"], "properties": {
    "reply": S, "action": {"type": "string", "enum": ACTIONS}, "brief": manager.BRIEF_SCHEMA, "step": {"type": "string", "enum": ["", *studio.ORDER]},
    "ad": S, "metrics": S}}
QUESTIONS = [("concept", f"What's the concept number, like C012? (say none if {BOSS} hasn't given one)"), ("title", "What's the idea, in a few words?"),
             ("stage", f"Which {manager.TEEP['label']}: {manager.listed(manager.STAGES, 'or')}? (none = we suggest one)"), ("page", "Which landing page? (none = we suggest one)"),
             ("length", f"How long: {manager.listed(manager.LENGTHS, 'or')} seconds?")]
HELP = (f"Give me a concept, like: {RULES['example_brief']}. Or paste a brief from {' or '.join(manager.CHOICES['source'])}. You can also say: status, continue, approve stills, approve, "
        f"{BOSS} said yes, notes, reuse <target-clip> <number>, skip reuse <target-clip>, redo hooks (or any step), or result A spend=2400 roas=2.1.")
YES = re.compile(r"\b(approved?|go ahead|yes|yep|ok(ay)?|do it|go for it|oo|sige)\b", re.I)
NO = re.compile(r"\b(no|not|don'?t|wait|stop|hold|never|later|but|before|if|until|huwag)\b|\?", re.I)


class Chat:
    def __init__(self, project=None, demo=False):
        self.project, self.demo, self.log, self.form = project, demo, [], None
        self.pending = None  # (what to do after yes, the brief text for a free demo)
        if not project:
            mine = studio.ads_list()
            self.project = mine[0]["name"] if mine else None

    def status(self):
        if not self.project:
            return "No ads yet. " + HELP
        s = read_json(Project(self.project).path("status.json"), {})
        n = team()
        now = next((x for x in s.get("stages", []) if x["state"] in ("working", "error")), None)
        head = {"running": f"{n[now['agent']]} is on {now['id']}: {now['message']}" if now else "The team is starting.", "waiting": "I'm waiting for you.", "stopped": "Stopped by you. Say continue to pick it up.",
                "done": f"{len(s.get('ads', []))} ads are ready to review in KapeCut.", "error": f"Something stopped: {now['message'] if now else 'see the log'}"}.get(s.get("state"), "Not started yet.")
        asks = "".join(f"\n- {d['what']} ({n[d['agent']]}, {TITLES[d['agent']]}) {d['how']}" for d in s.get("decisions", []))
        return f"{self.project}: {head}" + (f"\nYour call:{asks}" if asks else "")

    def notes(self):
        if not self.project:
            return "No ads yet."
        rows = studio.notes(self.project)
        return "\n".join([f"Open KapeCut notes on {self.project}:"] + [f"- Ad {r['ad']}, note {r['n']} at {r['time']:.1f}s: {r['text']}" for r in rows]
                         + ["Tell Claude in VS Code \"fix the notes\" to change the timeline."]) if rows else "No open notes in KapeCut."

    def waiting(self):
        return bool(self.project) and read_json(Project(self.project).path("status.json"), {}).get("state") == "waiting"

    def send(self, text):
        """Returns (reply, job). job is a function that does the work, or None."""
        text = text.strip()
        if not text:
            return HELP, None
        reply, job = self.answer(text) or self.command(text) or self.ask_claude(text)
        self.log = (self.log + [("client", text), ("manager", reply)])[-30:]
        return reply, job

    def job(self, **k):
        name = self.project
        return lambda: studio.run(name, **k)

    def answer(self, text):
        """Your yes or no to using Claude. Anything else drops the question."""
        low, (go, brief) = text.lower().strip(" .!"), self.pending or (None, None)
        self.pending = None
        if not go:
            return None
        if low in ("yes", "y", "yes start", "start", "ok", "okay", "go", "oo", "sige"):
            return go()
        if low == "demo" and brief:
            return self.begin(brief, None, demo=True)
        return ("Okay, nothing started.", None) if low in ("no", "n", "cancel", "stop") else None

    def confirm(self, what, go, brief=None, demo=False):
        """Ask before anything uses Claude. Free runs start right away."""
        why = studio.uses_claude(demo or self.demo)
        if not why:
            return go()
        self.pending = (go, brief)
        return f"{why}: {what}. Start? Say yes or no{', or demo for a free version' if brief else ''}.", None

    def ask_claude(self, text):
        if claude.mode(self.demo) == "placeholder":
            return self.think(text)
        b = manager.parse_brief(text)
        if b["concept"] or len(text) > 250:
            return self.confirm("about 6 to 9 calls to make this ad", lambda: self.think(text, True), text)
        if len(text.split()) < 3:
            return HELP, None
        return self.confirm("1 call to answer that", lambda: self.think(text))

    def command(self, text):
        """Plain commands, no Claude needed. Only these can spend credits."""
        low = text.lower().strip(" .!")
        if low in ("decline spend", "decline quote", "no spend", "don't spend", "dont spend", "don't proceed", "do not proceed"):
            if not self.waiting():
                return "There isn't a credit quote waiting for your decision.", None
            try:
                return studio.decline_quote(self.project), None
            except AgentError as e:
                return str(e), None
        if self.waiting() and low in ("no", "no thanks", "no, thanks"):
            try:
                return studio.decline_quote(self.project), None
            except AgentError as e:
                return str(e), None
        if self.form is not None:
            return self.ask_next(text)
        if low in ("help", "hi", "hello", "?"):
            return HELP, None
        if low == "status":
            return self.status(), None
        if low == "notes":
            return self.notes(), None
        if low in ("new", "new ad", "start"):
            self.form = {}
            return QUESTIONS[0][1], None
        if not self.project:
            return None
        m = re.fullmatch(r"reuse ([a-z0-9_-]+) (\d+)", low)
        if m:
            try:
                return studio.approve_reuse(self.project, m[1], m[2]), None
            except AgentError as e:
                return str(e), None
        m = re.fullmatch(r"skip reuse ([a-z0-9_-]+)", low)
        if m:
            try:
                return studio.skip_reuse(self.project, m[1]), None
            except AgentError as e:
                return str(e), None
        if re.fullmatch(rf"{BOSS.lower()} (said|says) yes", low):
            try:
                over = studio.carlos_yes(self.project)
                return f"Noted: {BOSS} said yes to " + " and ".join(f"{spend.num(v)} {spend.NAMES[k]} credits" for k, v in over.items()) + ". Type approve to spend them.", None
            except AgentError as e:
                return str(e), None
        if low in ("approve stills", "stills approved"):
            try:
                new = visual.approve_stills(Project(self.project))
                return (f"Approved: {', '.join(new)}. Say continue to go on." if new else "Those were already approved."), None
            except AgentError as e:
                return str(e), None
        if low == "approve" or (self.waiting() and len(low.split()) <= 6 and YES.search(low) and not NO.search(low)):
            if not self.waiting():
                return "Nothing is waiting for your OK.", None
            over = studio.quote(Project(self.project)).over()
            if over:
                return f"{studio.carlos_text(Project(self.project), over)} When he did, tell me: {BOSS} said yes.", None
            try:
                studio.check_quote(Project(self.project))
            except AgentError as e:
                return str(e), None
            return f"Thanks. {team()['audio']} and {team()['visual']} are starting.", self.job(approve=True)
        if low in ("continue", "continue live"):
            live = low.endswith("live")
            return self.confirm(f"to pick up {self.project} from what changed", lambda: (f"Picking up {self.project} from what changed.", self.job(live=live)), demo=self.free() and not live)
        m = re.match(r"redo (\w+)$", low)
        if m and m[1] in studio.ORDER:
            return self.confirm(f"to redo {m[1]} and everything after it", lambda: (f"Redoing {m[1]} and everything after it.", self.job(redo=m[1])), demo=self.free())
        m = re.match(r"results? ([a-z])\b(.*)", low)
        if m and "=" in m[2]:
            return self.result(m[1], m[2]), None
        return None

    def free(self):
        return bool(self.project) and bool(read_json(Project(self.project).path("brief.json"), {}).get("demo"))

    def result(self, ad, metrics):
        try:
            r = reviewer.log_result(Project(self.project), ad, dict(re.findall(r"([a-z_]+)\s*[=:]\s*(€?[\d.,]+%?)", metrics.lower())))
            return f"Logged for ad {r['variant']}: {r['label']}. The team will use it on the next run."
        except AgentError as e:
            return str(e)

    def ask_next(self, text):
        if text.lower() in ("cancel", "stop"):
            self.form = None
            return "Okay, dropped it.", None
        self.form[QUESTIONS[len(self.form)][0]] = "" if text.lower() in ("none", "no", "skip", "-") else text
        if len(self.form) < len(QUESTIONS):
            return QUESTIONS[len(self.form)][1], None
        f, self.form = self.form, None
        m = re.search(r"\d+", f["length"])
        text = "\n".join(f"{k}: {v}" for k, v in f.items() if v)
        parsed = {**f, "stage": f["stage"].capitalize() if f["stage"].capitalize() in manager.STAGES else "", "length": int(m[0]) if m else 0}
        return self.confirm("about 6 to 9 calls to make this ad", lambda: self.begin(text, parsed), text)

    def begin(self, text, parsed, demo=False):
        try:
            self.project = studio.start(text, demo=self.demo or demo, parsed=parsed)
        except AgentError as e:
            return str(e), None
        b = Project(self.project).brief
        return (f"Got it: {b['concept'] or 'no concept number yet'}, {b['title']}. {b['length']}s, {b['variants']} hooks on one body. {team()['strategist']} starts now."
                + (f" I assumed {', '.join(b['assumed'])}." if b["assumed"] else "")), self.job()

    def think(self, text, sure=False):
        """Claude reads the message. sure: you already said yes to making an ad from it."""
        if sure and len(text) < 120 and "\n" not in text:
            return self.begin(text, manager.parse_brief(text))
        if claude.mode(self.demo) == "placeholder":
            b = manager.parse_brief(text)
            if b["concept"] or (b["title"] and b["length"]):
                return self.begin(text, b)
            return "I can only follow simple commands until Claude is connected. " + HELP, None
        p = Project(self.project or "new-ad")
        talk = "\n".join(f"{who}: {t}" for who, t in self.log[-12:])
        steps = ", ".join(studio.ORDER)
        r = p.ask("manager", f"""You are chatting with the client. Your name is {team()['manager']}. Your team: {json.dumps({TITLES[k]: v for k, v in team().items()})}

<status>
{self.status()}
{self.notes()}
</status>

<conversation>
{talk}
client: {text}
</conversation>

Answer the client's last message in reply, in under 80 words. Choose one action:
- start: they gave a new {NAME} ad idea or pasted a brief. Fill brief from their words only. {manager.BRIEF_RULES} If the idea is unclear, use none and ask.
- continue: they edited files or want the current ad to carry on.
- redo: they want a step of the current ad made again. step is one of: {steps}.
- result: they gave numbers for an ad that ran. ad = its letter, metrics = like "spend=2400 roas=2.1".
- none: anything else.
You can't approve spending for them. If the status says you are waiting for an OK on credits and they seem happy, ask them to type approve. You can't say yes for {BOSS} either.""", SCHEMA)
        a = r["action"]
        if a == "start":
            if r["brief"]["concept"].lower() not in text.lower():
                r["brief"]["concept"] = ""  # never made up
            return self.begin(text, r["brief"]) if sure else self.confirm("about 6 to 9 calls to make this ad", lambda: self.begin(text, r["brief"]), text)
        if a in ("continue", "redo") and self.project:
            return self.confirm(f"to {a} {r['step'] if a == 'redo' else self.project}", lambda: ("On it.", self.job(redo=r["step"] or None) if a == "redo" else self.job()), demo=self.free())
        if a == "result" and self.project and r["ad"]:
            return self.result(r["ad"][:1], r["metrics"]), None
        return r["reply"], None
