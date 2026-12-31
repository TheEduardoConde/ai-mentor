"""Run: python -m unittest discover -s tests. All transcripts here are made up."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "ai-mentor" / "scripts"
SECRET = "a private sentence about my cousin"


def user(uid, content, **extra):
    return {"type": "user", "uuid": uid, "timestamp": "2026-01-05T10:00:00Z", "message": {"content": content}, **extra}


def reply(mid, content, ctx=1000, out=50, model="big-model", at="2026-01-05T10:02:00Z"):
    return {"type": "assistant", "timestamp": at, "message": {"id": mid, "model": model, "content": content,
            "usage": {"input_tokens": 10, "cache_read_input_tokens": ctx - 10, "output_tokens": out}}}


def tool(tid, name, **inp):
    return {"type": "tool_use", "id": tid, "name": name, "input": inp}


def result(tid, text, bad=False):
    return [{"type": "tool_result", "tool_use_id": tid, "content": text, "is_error": bad}]


MAIN = [
    user("u1", SECRET),
    reply("m1", [tool("t1", "Bash", command="make test")], ctx=1000),
    reply("m1", [tool("t2", "Bash", command="make test")], ctx=1000),  # one reply can span several lines
    user("u2", result("t1", "x" * 3000)),
    user("u3", result("t2", "boom", bad=True)),
    {"type": "system", "subtype": "compact_boundary", "uuid": "c1"},
    user("u4", "it still fails, did you run it?"),
    user("u5", "<system-notice>not typed</system-notice>"),
    user("u6", "a background job ended", origin={"kind": "task-notification"}),
    reply("m2", [tool("t3", "Bash", command="make test"), tool("t4", "Skill", skill="review")], ctx=9000, at="2026-01-05T10:03:00Z"),
]
HELPER = [reply("h1", [{"type": "text", "text": "done"}], model="small-model", out=70)]


class Scripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.work = self.home / "work"
        self.work.mkdir()
        slug = "".join(c if c.isascii() and c.isalnum() else "-" for c in str(self.work))
        self.project = self.home / "projects" / slug
        self.write("aaaaaaaa-0000.jsonl", MAIN)
        self.write("aaaaaaaa-0000/subagents/agent-1.jsonl", HELPER)

    def write(self, name, rows):
        p = self.project / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(map(json.dumps, rows)) + "\nnot json\n", encoding="utf-8")

    def run_script(self, name, *args, code=0):
        r = subprocess.run([sys.executable, "-I", str(SCRIPTS / name), *args], capture_output=True, text=True, encoding="utf-8",
                           cwd=self.work, env={**os.environ, "CLAUDE_CONFIG_DIR": str(self.home)})
        self.assertEqual(r.returncode, code, r.stderr)
        return r.stdout + r.stderr

    def test_snapshot_counts(self):
        out = self.run_script("usage_snapshot.py")
        self.assertIn("Sessions 1, helper runs 1, typed prompts 2, compactions 1", out)
        self.assertIn("first reply (middle value): 1,000 tokens", out)
        self.assertIn("highest 9,000 tokens", out)
        self.assertIn("helpers: small-model 100%", out)
        self.assertIn("| Bash | 3 | 1 | 3 |", out)
        self.assertIn("Skills used: review 1", out)

    def test_resumed_session_is_not_counted_twice(self):
        self.write("bbbbbbbb-0000.jsonl", MAIN)
        out = self.run_script("usage_snapshot.py")
        self.assertIn("Sessions 2, helper runs 1, typed prompts 2, compactions 1", out)
        self.assertIn("| Bash | 3 | 1 | 3 |", out)

    def test_digest(self):
        out = self.run_script("session_digest.py")  # latest session for the current folder
        self.assertIn("Typed prompts 2, of which 1 check up", out)
        self.assertIn("Replies 2, output tokens 100, largest context 9,000", out)
        self.assertIn("Failed calls: Bash 1 (Bash at line 5)", out)
        self.assertIn("three times or more: 1, the most repeated 3 times", out)

    def test_private_text_only_on_request(self):
        self.assertNotIn(SECRET, self.run_script("usage_snapshot.py"))
        self.assertNotIn(SECRET, self.run_script("session_digest.py", "aaaaaaaa"))
        self.assertIn(SECRET, self.run_script("session_digest.py", "aaaaaaaa", "--prompts", "1"))

    def test_nothing_is_changed(self):
        before = {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}
        self.run_script("usage_snapshot.py")
        self.run_script("session_digest.py")
        self.assertEqual(before, {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()})

    def test_odd_entries_do_not_break_or_inflate(self):
        side = {**reply("s1", "x", ctx=99999), "isSidechain": True}
        self.write("cccccccc-0000.jsonl", [{"type": "user", "message": "text", "origin": "human"}, side, reply("n1", "ok", ctx=200)])
        self.write("aaaaaaaa-0000/subagents/journal.jsonl", [{"type": "started"}])
        out = self.run_script("usage_snapshot.py")
        self.assertIn("Sessions 2, helper runs 1", out)
        self.assertIn("highest 9,000 tokens", out)
        self.assertIn("largest context 200", self.run_script("session_digest.py", "cccccccc"))
        self.assertNotIn(SECRET, self.run_script("session_digest.py", "aaaaaaaa", "--prompts", "-1"))

    def test_no_cache_files_are_left(self):
        self.run_script("usage_snapshot.py")
        self.assertFalse((SCRIPTS / "__pycache__").exists())

    def test_unknown_session_and_empty_history(self):
        self.assertIn("No such session", self.run_script("session_digest.py", "../../etc", code=1))
        self.assertIn("0 sessions match", self.run_script("session_digest.py", "ffffffff", code=1))
        for p in list(self.project.rglob("*.jsonl")):
            p.unlink()
        self.assertIn("Sessions 0", self.run_script("usage_snapshot.py"))


if __name__ == "__main__":
    unittest.main()
