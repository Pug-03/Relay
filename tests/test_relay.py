"""Tests for Relay's helper script. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "relay.py")
HOOK = os.path.join(ROOT, "scripts", "notes_hook.py")
SKILL = os.path.join(ROOT, "SKILL.md")
NOTES = "CLAUDE.local.md"


def run(cwd, *args, env=None):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)


class Box:
    """A temp home, a temp backup folder and a git repo inside the home."""

    def __init__(self, name="proj", git=True, parent="code"):
        self.tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(self.tmp.name)
        self.home = os.path.join(base, "home")
        self.notes_dir = os.path.join(base, "notes")
        self.path = os.path.join(self.home, parent, name)
        os.makedirs(self.path)
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home,
                        RELAY_NOTES_DIR=self.notes_dir)
        if git:
            self.init(self.path)

    def init(self, path):
        for cmd in (["git", "init", "-q", "-b", "main"],
                    ["git", "config", "user.email", "t@example.com"],
                    ["git", "config", "user.name", "t"],
                    ["git", "config", "commit.gpgsign", "false"]):
            run(path, *cmd)

    def write(self, name, text, at=None):
        p = os.path.join(at or self.path, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, name, at=None):
        with open(os.path.join(at or self.path, name), encoding="utf-8", newline="") as f:
            return f.read()

    def git(self, *args, at=None):
        return run(at or self.path, "git", *args)

    def commit_all(self, msg="init", at=None):
        self.git("add", "-A", at=at)
        self.git("commit", "-q", "-m", msg, at=at)

    def relay(self, *args, at=None):
        return run(at or self.path, sys.executable, SCRIPT, *args, env=self.env)

    def relay_json(self, *args, at=None):
        res = self.relay(*args, at=at)
        try:
            return res, json.loads(res.stdout)
        except ValueError:
            raise AssertionError(f"not JSON (exit {res.returncode}): {res.stdout!r} {res.stderr!r}")

    def exclude_lines(self):
        p = os.path.join(self.path, ".git", "info", "exclude")
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            return [l.strip() for l in f]

    def close(self):
        self.tmp.cleanup()


class Base(unittest.TestCase):
    box_args = {}

    def setUp(self):
        self.b = Box(**self.box_args)

    def tearDown(self):
        self.b.close()


class Check(Base):
    def test_clean_repo(self):
        self.b.write("a.txt", "a\n")
        self.b.commit_all()
        res, out = self.b.relay_json("check")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(out["git"])
        self.assertEqual(out["root"], self.b.path)
        self.assertEqual(out["name"], "proj")
        self.assertEqual(out["branch"], "main")
        self.assertEqual(out["changes"], 0)
        self.assertFalse(out["home"])
        self.assertFalse(out["notes"]["exists"])
        self.assertIsNone(out["backup"])

    def test_counts_uncommitted_but_not_the_notes(self):
        self.b.write("a.txt", "a\n")
        self.b.commit_all()
        self.b.write("a.txt", "b\n")
        self.b.write("new.txt", "n\n")
        self.b.relay("protect")
        self.b.write(NOTES, "# n\nline\n")
        _, out = self.b.relay_json("check")
        self.assertEqual(out["changes"], 2)
        self.assertEqual(sorted(out["changed"]), ["a.txt", "new.txt"])
        self.assertTrue(out["notes"]["exists"])
        self.assertEqual(out["notes"]["lines"], 2)
        self.assertTrue(out["notes"]["ignored"])
        self.assertFalse(out["notes"]["tracked"])

    def test_names_with_spaces_thai_and_renames(self):
        self.b.write("old name.txt", "a\n")
        self.b.commit_all()
        self.b.git("mv", "old name.txt", "new name.txt")
        self.b.write("งาน.txt", "n\n")
        res, out = self.b.relay_json("check")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(sorted(out["changed"]), ["new name.txt", "งาน.txt"])
        self.assertIn("งาน.txt", res.stdout)

    def test_notes_line_count_without_final_newline(self):
        self.b.write(NOTES, "one\ntwo")
        _, out = self.b.relay_json("check")
        self.assertEqual(out["notes"]["lines"], 2)

    def test_ahead_of_upstream(self):
        remote = os.path.join(self.b.home, "remote.git")
        run(self.b.home, "git", "init", "-q", "--bare", remote)
        self.b.write("a.txt", "a\n")
        self.b.commit_all()
        self.b.git("remote", "add", "origin", remote)
        self.b.git("push", "-q", "-u", "origin", "main")
        self.b.write("a.txt", "b\n")
        self.b.commit_all("two")
        _, out = self.b.relay_json("check")
        self.assertEqual(out["upstream"], "origin/main")
        self.assertEqual(out["ahead"], 1)
        self.assertEqual(out["behind"], 0)

    def test_no_upstream_and_no_commits(self):
        _, out = self.b.relay_json("check")
        self.assertIsNone(out["upstream"])
        self.assertIsNone(out["ahead"])
        self.assertEqual(out["branch"], "main")

    def test_from_a_subfolder_finds_the_top(self):
        sub = os.path.join(self.b.path, "src", "deep")
        os.makedirs(sub)
        _, out = self.b.relay_json("check", at=sub)
        self.assertEqual(out["root"], self.b.path)

    def test_reports_backup_for_this_folder(self):
        self.b.write(NOTES, "# n\n")
        self.b.relay("backup")
        _, out = self.b.relay_json("check")
        self.assertEqual(out["backup"], os.path.join(self.b.notes_dir, "proj.md"))


class CheckOutsideGit(Base):
    box_args = {"git": False}

    def test_not_a_repo_uses_current_folder(self):
        _, out = self.b.relay_json("check")
        self.assertFalse(out["git"])
        self.assertEqual(out["root"], self.b.path)
        self.assertIsNone(out["branch"])
        self.assertIsNone(out["changes"])

    def test_home_folder_is_flagged(self):
        _, out = self.b.relay_json("check", at=self.b.home)
        self.assertTrue(out["home"])


class Protect(Base):
    def test_adds_line_once_and_verifies(self):
        res, out = self.b.relay_json("protect")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(out["ignored"])
        self.assertTrue(out["added"])
        self.b.relay("protect")
        self.assertEqual(self.b.exclude_lines().count(NOTES), 1)
        self.b.write(NOTES, "# n\n")
        self.assertNotIn(NOTES, self.b.git("status", "--porcelain").stdout)
        self.assertEqual(self.b.git("check-ignore", "-q", NOTES).returncode, 0)

    def test_second_run_adds_nothing(self):
        self.b.relay("protect")
        _, out = self.b.relay_json("protect")
        self.assertFalse(out["added"])
        self.assertTrue(out["ignored"])

    def test_keeps_existing_exclude_lines(self):
        self.b.write("exclude", "*.log\n", at=os.path.join(self.b.path, ".git", "info"))
        self.b.relay("protect")
        self.assertEqual(self.b.exclude_lines(), ["*.log", NOTES])

    def test_exclude_without_trailing_newline(self):
        self.b.write("exclude", "*.log", at=os.path.join(self.b.path, ".git", "info"))
        self.b.relay("protect")
        self.assertEqual(self.b.exclude_lines(), ["*.log", NOTES])

    def test_already_ignored_by_gitignore(self):
        self.b.write(".gitignore", "*.local.md\n")
        _, out = self.b.relay_json("protect")
        self.assertFalse(out["added"])
        self.assertTrue(out["ignored"])
        self.assertNotIn(NOTES, self.b.exclude_lines())

    def test_refuses_when_git_tracks_the_notes(self):
        self.b.write(NOTES, "# n\n")
        self.b.commit_all()
        res, out = self.b.relay_json("protect")
        self.assertEqual(res.returncode, 2)
        self.assertTrue(out["tracked"])
        self.assertIn("tracked", out["error"])
        self.assertEqual(self.b.git("ls-files", NOTES).stdout.strip(), NOTES)

    def test_worktree_uses_the_shared_exclude(self):
        self.b.write("a.txt", "a\n")
        self.b.commit_all()
        wt = os.path.join(self.b.home, "code", "wt")
        self.b.git("worktree", "add", "-q", "-b", "side", wt)
        res, out = self.b.relay_json("protect", at=wt)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(out["ignored"])
        self.assertIn(NOTES, self.b.exclude_lines())
        self.b.write(NOTES, "# n\n", at=wt)
        self.assertNotIn(NOTES, self.b.git("status", "--porcelain", at=wt).stdout)


class ProtectOutsideGit(Base):
    box_args = {"git": False}

    def test_does_nothing_outside_git(self):
        res, out = self.b.relay_json("protect")
        self.assertEqual(res.returncode, 0)
        self.assertFalse(out["git"])
        self.assertFalse(out["added"])


class Backup(Base):
    def test_copies_with_source_line(self):
        self.b.write(NOTES, "# notes\nhello\n")
        res, out = self.b.relay_json("backup")
        self.assertEqual(res.returncode, 0, res.stderr)
        path = os.path.join(self.b.notes_dir, "proj.md")
        self.assertEqual(out["backup"], path)
        text = self.b.read("proj.md", at=self.b.notes_dir)
        first, rest = text.split("\n", 1)
        self.assertIn(self.b.path, first)
        self.assertEqual(rest, "# notes\nhello\n")

    def test_updates_same_backup(self):
        self.b.write(NOTES, "one\n")
        self.b.relay("backup")
        self.b.write(NOTES, "two\n")
        self.b.relay("backup")
        self.assertEqual(os.listdir(self.b.notes_dir), ["proj.md"])
        self.assertTrue(self.b.read("proj.md", at=self.b.notes_dir).endswith("two\n"))

    def test_same_name_from_another_folder(self):
        self.b.write(NOTES, "first\n")
        self.b.relay("backup")
        other = os.path.join(self.b.home, "work", "proj")
        os.makedirs(other)
        self.b.init(other)
        self.b.write(NOTES, "second\n", at=other)
        _, out = self.b.relay_json("backup", at=other)
        self.assertEqual(out["backup"], os.path.join(self.b.notes_dir, "work-proj.md"))
        self.assertTrue(self.b.read("proj.md", at=self.b.notes_dir).endswith("first\n"))

    def test_refuses_without_notes(self):
        res, out = self.b.relay_json("backup")
        self.assertEqual(res.returncode, 2)
        self.assertIn("error", out)
        self.assertFalse(os.path.exists(self.b.notes_dir))

    def test_never_writes_in_project(self):
        self.b.write(NOTES, "x\n")
        self.b.relay("backup")
        self.assertEqual(sorted(os.listdir(self.b.path)), [".git", NOTES])


class Restore(Base):
    def test_restores_missing_file(self):
        self.b.write(NOTES, "# notes\nkeep me\n")
        self.b.relay("backup")
        os.remove(os.path.join(self.b.path, NOTES))
        res, out = self.b.relay_json("restore")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.b.read(NOTES), "# notes\nkeep me\n")
        self.assertTrue(out["restored"])

    def test_refuses_to_overwrite(self):
        self.b.write(NOTES, "old\n")
        self.b.relay("backup")
        self.b.write(NOTES, "new\n")
        res, _ = self.b.relay_json("restore")
        self.assertEqual(res.returncode, 2)
        self.assertEqual(self.b.read(NOTES), "new\n")

    def test_force_overwrites(self):
        self.b.write(NOTES, "old\n")
        self.b.relay("backup")
        self.b.write(NOTES, "new\n")
        res, _ = self.b.relay_json("restore", "--force")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.b.read(NOTES), "old\n")

    def test_no_backup(self):
        res, out = self.b.relay_json("restore")
        self.assertEqual(res.returncode, 2)
        self.assertIn("no backup", out["error"])


class Cli(Base):
    def test_unknown_command(self):
        res = self.b.relay("nope")
        self.assertNotEqual(res.returncode, 0)

    def test_human_summary_on_stderr(self):
        res = self.b.relay("check")
        self.assertTrue(res.stderr.strip())


class NotesHook(Base):
    def message(self, cwd):
        res = subprocess.run([sys.executable, HOOK], input=json.dumps({"cwd": cwd}), env=self.b.env,
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)["systemMessage"]

    def test_found_from_subfolder(self):
        self.b.write(NOTES, "# proj\nUpdated 2026-12-22 · branch main\n")
        self.b.write("sub/a.txt", "a")
        msg = self.message(os.path.join(self.b.path, "sub"))
        self.assertIn("notes found, updated 2026-12-22", msg)
        self.assertIn(os.path.join(self.b.path, NOTES), msg)

    def test_only_backup_left(self):
        self.b.write(NOTES, "# proj\n")
        self.b.relay("backup")
        os.remove(os.path.join(self.b.path, NOTES))
        self.assertIn("there is a backup", self.message(self.b.path))

    def test_none(self):
        self.assertIn("no notes for", self.message(self.b.path))

    def test_bad_input_does_not_fail(self):
        res = subprocess.run([sys.executable, HOOK], input="nope", capture_output=True, text=True)
        self.assertEqual((res.returncode, res.stdout), (0, ""))


class SkillFile(unittest.TestCase):
    def test_frontmatter(self):
        with open(SKILL, encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("---\nname: relay\ndescription: "))
        head = text.split("---", 2)[1]
        self.assertLess(len(head), 1024 + 40)
        self.assertIn("scripts/relay.py", text)

    def test_notes_layout(self):
        with open(SKILL, encoding="utf-8") as f:
            text = f.read()
        for section in ("## How to work with this user", "## The project", "## Key files",
                        "## Where we are", "## Still open", "## Traps", "## Decided, don't redo"):
            self.assertIn(section, text)
        self.assertIn("150 to 200 lines", text)


if __name__ == "__main__":
    unittest.main()
