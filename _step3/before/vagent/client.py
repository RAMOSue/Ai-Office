"""One client: clients/<id>/ holds its rules (rules.json), example words for demo runs (demo.json), knowledge (.md files) and shared assets/."""
import json
from pathlib import Path

CLIENTS = Path(__file__).resolve().parent.parent / "clients"
CUT = "<!-- agents stop reading here -->"  # what comes after this line in a .md file is for people only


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
