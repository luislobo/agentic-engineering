import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "scaffold_engineering",
    ROOT / "skills/agentic-engineering/scripts/scaffold_engineering.py",
)
scaffold = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(scaffold)


class ScaffoldTests(unittest.TestCase):
    def test_every_mode_links_the_examples_to_the_final_evidence(self):
        for mode, files in scaffold.FILES_BY_MODE.items():
            with self.subTest(mode=mode):
                text = "\n".join(scaffold.TEMPLATES[name] for name in files)
                for term in ("Nearby forbidden outcome", "Specification challenge",
                             "Contract and regression", "Evidence origin", "Final revision"):
                    self.assertIn(term, text)

    def test_scaffold_preserves_a_draft_created_before_the_write(self):
        with tempfile.TemporaryDirectory() as directory:
            draft = Path(directory) / ".engineering/00-problem-brief.md"
            original_open = Path.open

            def open_after_another_writer(path, mode="r", *args, **kwargs):
                if path == draft and mode in {"w", "x"}:
                    with original_open(draft, "x", encoding="utf-8") as file:
                        file.write("A collaborator's draft\n")
                return original_open(path, mode, *args, **kwargs)

            output = io.StringIO()
            with (
                patch("sys.argv", ["scaffold_engineering", "--root", directory, "--mode", "lean"]),
                patch.object(Path, "open", open_after_another_writer),
                redirect_stdout(output),
            ):
                self.assertEqual(scaffold.main(), 0)

            self.assertEqual(draft.read_text(encoding="utf-8"), "A collaborator's draft\n")
            self.assertIn(f"kept existing: {draft}", output.getvalue())
            self.assertIn("summary: created=2 kept=1 mode=lean", output.getvalue())
