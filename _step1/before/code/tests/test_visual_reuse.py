import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agents import visual
from vagent import core, studio
from vagent.core import file_digest


class VisualReuseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.projects = Path(self.temp.name) / "projects"
        self.projects.mkdir()
        self.current = self.projects / "current"
        self.current.mkdir()
        (self.current / "clips").mkdir()
        self.project = SimpleNamespace(name="current", dir=self.current)
        self.project.path = lambda *parts: self.current.joinpath(*parts)
        self._write(self.current / "shotlist.json", {"shots": [{
            "id": "line-01", "clips": [{
                "id": "line-01-a", "kind": "life", "source": "drive", "visual": "Feet relaxed in sandals"
            }]
        }]})
        self._add_source("generated", "generated-01", "Feet relaxed in sandals", "higgsfield", b"generated clip")
        self._add_source("supplied", "feet-relaxed-in-sandals", "Feet relaxed in sandals", None, b"supplied clip", "assets")
        self._add_source("placeholders", "placeholder-01", "Feet relaxed in sandals", "placeholder", b"placeholder clip")
        self.projects_patch = patch.object(visual, "PROJECTS", self.projects)
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        self.core_projects_patch = patch.object(core, "PROJECTS", self.projects)
        self.core_projects_patch.start()
        self.addCleanup(self.core_projects_patch.stop)

    @staticmethod
    def _write(path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def _add_source(self, project, clip, description, provider, content, directory="clips"):
        project_dir = self.projects / project
        clips = project_dir / directory
        clips.mkdir(parents=True)
        self._write(project_dir / "brief.json", {"brand": 1})
        self._write(project_dir / "shotlist.json", {"shots": [{
            "id": "line-01", "clips": [{
                "id": clip, "kind": "life", "source": "drive", "visual": description
            }]
        }]})
        (clips / f"{clip}.mp4").write_bytes(content)
        if provider:
            self._write(clips / "manifest.json", {
                clip: {"file": f"{clip}.mp4", "provider": provider, "hash": file_digest(clips / f"{clip}.mp4")}
            })

    def test_suggests_matching_generated_and_supplied_clips_but_not_placeholders(self):
        suggestions = visual.reuse_suggestions(self.project)

        self.assertIn("line-01-a", suggestions)
        self.assertEqual(
            {item["project"] for item in suggestions["line-01-a"]},
            {"generated", "supplied"},
        )

    def test_approval_copies_the_chosen_clip_and_records_resolution(self):
        suggestions = visual.reuse_suggestions(self.project)
        selected = suggestions["line-01-a"][0]

        result = visual.approve_reuse(self.project, "line-01-a", 1)

        destination = self.current / "clips" / f"line-01-a{Path(selected['file']).suffix}"
        source = self.projects / selected["project"] / selected["directory"] / selected["file"]
        self.assertEqual(result["project"], selected["project"])
        self.assertEqual(destination.read_bytes(), source.read_bytes())
        self.assertEqual(visual.pending_reuse(self.project), {})

    def test_manager_approval_updates_the_waiting_decision(self):
        visual.reuse_suggestions(self.project)
        self._write(self.current / "status.json", {
            "state": "waiting",
            "decisions": [{"agent": "visual", "kind": "asset_reuse", "what": "Choose a reusable clip."}],
        })

        with patch.object(studio, "LIVE_FILE", self.projects / "live.json"):
            studio.approve_reuse("current", "line-01-a", 1)

        status = json.loads((self.current / "status.json").read_text(encoding="utf-8"))
        self.assertIn("Reuse review complete", status["decisions"][-1]["what"])


if __name__ == "__main__":
    unittest.main()
