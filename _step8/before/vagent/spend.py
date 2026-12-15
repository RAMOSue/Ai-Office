"""Credits: quotes as items x price, the spend log in STATUS.md, and the Carlos lock.

Over the limit nothing is bought until you confirm that Carlos said yes. That is a separate step, so approving the spend can't skip it.
Everything already spent on the same concept counts too, so splitting a batch doesn't get around it.
"""
import time

from . import core
from .core import BOSS, CLIENT, PROJECTS, AgentError, Job, Project, open_work, read_json

NAMES = {"higgsfield": "Higgsfield", "elevenlabs": "ElevenLabs"}
num = lambda x: f"{x:g}"


def ledger(p):
    return read_json(p.path("spend.json"), {"rows": [], "carlos_ok": {}})


def family(p):
    """This project or job and every other one for the same concept number. Ads without a number count as one group."""
    c = p.brief.get("concept") or ""
    others = [d for d in PROJECTS.iterdir() if d != p.dir and (d / "spend.json").exists()]
    jobs = [Job(f.parent) for f in core.JOBS.resolve().glob(f"{CLIENT.id}/*/spend.json") if f.parent != p.dir]
    return [p] + [Project(d.name) for d in others if (read_json(d / "brief.json", {}).get("concept") or "") == c] + [j for j in jobs if j.brief["concept"] == c]


def spent(p, service="higgsfield", all_=False):
    return sum(r["credits"] for q in (family(p) if all_ else [p]) for r in ledger(q)["rows"] if r["service"] == service)


def log(p, service, model, count, credits, note=""):
    d = ledger(p)
    d["rows"].append({"date": time.strftime("%Y-%m-%d"), "service": service, "model": model, "count": count, "credits": round(credits, 1), "note": note})
    p.write_json("spend.json", d)
    write_status(p)


def carlos_yes(p, totals):
    """You confirmed that Carlos said yes to these totals."""
    d = ledger(p)
    for k, v in totals.items():
        d["carlos_ok"][k] = max(v, d["carlos_ok"].get(k, 0))
    d["carlos_date"] = time.strftime("%Y-%m-%d")
    p.write_json("spend.json", d)
    write_status(p)


def write_status(p):
    b, d = p.brief, ledger(p)
    rows = [f"| {r['date']} | {r['model']}{' (' + r['note'] + ')' if r['note'] else ''} | {r['count']} | {num(r['credits'])} {NAMES[r['service']]} |" for r in d["rows"]]
    ok = ", ".join(f"up to {num(v)} {NAMES[k]} credits" for k, v in d["carlos_ok"].items())
    p.write("STATUS.md", "\n".join([
        f"# Status: {b.get('concept') or 'no concept number'} {b.get('title', '')}".rstrip(), "",
        f"Credits used: {num(spent(p))} Higgsfield, {num(spent(p, 'elevenlabs'))} ElevenLabs (ElevenLabs is an estimate).",
        f"{BOSS} said yes: {ok + ' on ' + d['carlos_date'] if ok else 'not asked yet'}.", "",
        "| Date | Model | Count | Credits |", "|---|---|---|---|", *(rows or ["| - | nothing bought yet | 0 | 0 |"])]))


class Quote:
    """What is left to buy for a project. now: what the next run would buy by itself. plan: that plus what you'd make by hand."""

    def __init__(self, p, now, plan):
        self.p, self.now, self.plan = p, now, plan  # lists of (service, count, what, price, unit note)

    @staticmethod
    def total(rows, service):
        return sum(n * price for s, n, _, price in rows if s == service)

    def text(self, rows):
        out = []
        for service, name in NAMES.items():
            mine = [(n, what, price) for s, n, what, price in rows if s == service and n]
            if mine:
                out.append(f"{name}: " + " + ".join(f"{num(n)} {what} × {num(price)} = {num(n * price)}" for n, what, price in mine)
                           + f". Total {num(self.total(rows, service))} credits")
        return ". ".join(out)

    def over(self):
        """{service: total} that needs Carlos: the concept's spend so far plus everything still planned."""
        out, group = {}, family(self.p)
        for service in NAMES:
            left = self.total(self.plan, service)
            total = sum(r["credits"] for q in group for r in ledger(q)["rows"] if r["service"] == service) + left
            ok = max(ledger(q)["carlos_ok"].get(service, 0) for q in group)
            if left and total > self.p.cfg["carlos_limit"][service] and total > ok * (1.15 if service == "elevenlabs" else 1) + 0.01:  # ElevenLabs is an estimate
                out[service] = round(total, 1)
        return out


def manual(name, model, count, credits, note=""):
    """Log something made by hand in Higgsfield or ElevenLabs."""
    p = open_work(name)
    if count < 1 or credits < 0:
        raise AgentError("Use it like: python agent.py spent <project> nano_banana_pro 3 6")
    p.brief
    log(p, "elevenlabs" if model.lower().startswith(("eleven", "music_")) else "higgsfield", model, count, credits, note or "by hand")
