"""A changed scientific byte or uncommitted seal blocks source execution."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run import verify_freeze


class FreezeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        content = b"fixed prospective method\n"
        (self.root / "science.txt").write_bytes(content)
        self.git("add", "science.txt")
        self.git("commit", "-qm", "Freeze fixture inputs")
        self.freeze = {
            "state": "prospective; zero ARC forwards",
            "input_commit": self.git("rev-parse", "HEAD").strip(),
            "files": [
                {
                    "path": "science.txt",
                    "bytes": len(content),
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "committed": True,
                }
            ],
        }
        (self.root / "freeze.json").write_text(json.dumps(self.freeze))
        self.git("add", "freeze.json")
        self.git("commit", "-qm", "Seal fixture")

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *arguments):
        return subprocess.check_output(["git", *arguments], cwd=self.root, text=True)

    def test_exact_committed_inputs_pass(self):
        self.assertEqual(verify_freeze(self.root), self.freeze)

    def test_changed_scientific_byte_blocks_run(self):
        (self.root / "science.txt").write_bytes(b"changed prospective rule\n")
        with self.assertRaises(AssertionError):
            verify_freeze(self.root)

    def test_changed_uncommitted_manifest_blocks_run(self):
        with (self.root / "freeze.json").open("a") as stream:
            stream.write("\n")
        with self.assertRaises(AssertionError):
            verify_freeze(self.root)


if __name__ == "__main__":
    unittest.main()
