"""One client: clients/<id>/ holds its rules (rules.json), example words for demo runs (demo.json), knowledge (.md files) and shared assets/."""
import json
import re
from pathlib import Path

CLIENTS = Path(__file__).resolve().parent.parent / "clients"
CUT = "<!-- agents stop reading here -->"  # what comes after this line in a .md file is for people only

# client words that may never be in a general skill, CLAUDE.md or a general lesson
LEAK = re.compile(r"supplend|kalknagel|nagel|nail fungus|pen 2\.0|carlos|thomas|teep|tea tree|gezondheidsweek|kuntazweg|resultaat verschilt", re.I)
CODES = re.compile(r"\b(PAV|CHR|THO|CAR)\b")  # capitals only, "car" is a normal word


def leaks(text):
    return [m[0] for p in (LEAK, CODES) for m in p.finditer(text)]


class Client:
    def __init__(self, client_id):
        self.id, self.dir = client_id, CLIENTS / client_id
        self.assets, self.rules = self.dir / "assets", self.json("rules.json")

    def json(self, name):
        try:
            return json.loads((self.dir / name).read_text(encoding="utf-8-sig"))
        except ValueError as e:
            raise ValueError(f"clients/{self.id}/{name} is not valid JSON ({e})") from None

    def text(self, name):
        """A knowledge file, read fresh so an edit counts on the next run."""
        f = self.dir / self.rules["files"].get(name, f"{name}.md")
        return f.read_text(encoding="utf-8-sig").split(CUT)[0].strip()


def load(client_id="supplend"):
    return Client(client_id)



def lessons(client_id, clients=CLIENTS):
    """The approved, not retired lessons of one client, from clients/<id>/lessons.md. Never another client's."""
    f = Path(clients) / client_id / "lessons.md"
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in f.read_text(encoding="utf-8-sig").splitlines()
            if re.match(r"\| L\d+ \|", line)] if f.exists() else []
    return [{"id": r[0], "added": r[1], "expires": r[2], "status": r[3], "text": r[4], "evidence": r[5]} for r in rows if len(r) >= 6 and r[3] == "approved"]

