#!/usr/bin/env python3
"""Relay's helper: the fixed steps of saving a chat, so they run the same way every time.

  relay.py check            what would be left behind, and where the notes live
  relay.py protect          keep CLAUDE.local.md out of git, then verify
  relay.py backup           copy CLAUDE.local.md to ~/.claude/notes/<project>.md
  relay.py restore [--force] copy the backup back

Prints one JSON object on stdout for the agent and a short line on stderr for people.
Exit codes: 0 ok, 1 usage or unexpected error, 2 refused by a safety rule.
RELAY_NOTES_DIR overrides the backup folder.
"""
import json
import os
import subprocess
import sys

NOTES = "CLAUDE.local.md"
SOURCE_PREFIX = "<!-- relay backup of: "
SOURCE_SUFFIX = " -->"
MAX_CHANGED = 30
NO_GIT = {"branch": None, "upstream": None, "ahead": None, "behind": None,
          "changes": None, "changed": [], "last_commit": None}


class Refused(Exception):
    def __init__(self, message, **extra):
        super().__init__(message)
        self.extra = extra


def git(cwd, *args, raw=False):
    """Run git; return (exit code, stdout). stdout is stripped unless raw. 127 if git is missing."""
    try:
        res = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                             text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, ""
    return res.returncode, res.stdout if raw else res.stdout.strip()


def real(path):
    return os.path.normcase(os.path.realpath(path))


def find_root(cwd):
    code, top = git(cwd, "rev-parse", "--show-toplevel")
    if code == 0 and top:
        return os.path.realpath(top), True
    return os.path.realpath(cwd), False


def notes_dir():
    return os.environ.get("RELAY_NOTES_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "notes")


def read_text(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".relay-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def backup_source(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            first = f.readline().rstrip("\r\n")
    except OSError:
        return None
    if first.startswith(SOURCE_PREFIX) and first.endswith(SOURCE_SUFFIX):
        return first[len(SOURCE_PREFIX):-len(SOURCE_SUFFIX)]
    return None


def find_backup(root):
    folder = notes_dir()
    if not os.path.isdir(folder):
        return None
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.endswith(".md") and os.path.isfile(path):
            src = backup_source(path)
            if src and real(src) == real(root):
                return path
    return None


def new_backup_path(root):
    folder = notes_dir()
    name = os.path.basename(root) or "project"
    parent = os.path.basename(os.path.dirname(root)) or "root"
    for stem in [name, f"{parent}-{name}"] + [f"{parent}-{name}-{n}" for n in range(2, 100)]:
        path = os.path.join(folder, stem + ".md")
        if not os.path.exists(path):
            return path
    raise Refused("too many backups with the same name in " + folder)


def changed_paths(root):
    """Uncommitted paths, unquoted. -z keeps spaces and non-ASCII names as they are."""
    code, out = git(root, "status", "--porcelain", "-z", "--untracked-files=all", raw=True)
    if code != 0:
        return []
    fields = out.split("\0")
    paths = []
    i = 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        if entry[0] in "RC":  # a rename or copy is followed by its old path
            i += 1
    return paths


def current_branch(root):
    code, branch = git(root, "branch", "--show-current")
    if code == 0 and branch:
        return branch
    code, sha = git(root, "rev-parse", "--short", "HEAD")
    return f"(detached at {sha})" if code == 0 and sha else None


def git_state(root):
    code, upstream = git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    upstream = upstream if code == 0 and upstream else None
    ahead = behind = None
    if upstream:
        code, counts = git(root, "rev-list", "--left-right", "--count", "@{u}...HEAD")
        if code == 0 and counts:
            behind, ahead = (int(x) for x in counts.split())
    changed = changed_paths(root)
    code, last = git(root, "log", "-1", "--format=%h %s")
    return {
        "branch": current_branch(root),
        "upstream": upstream,
        "ahead": ahead,
        "behind": behind,
        "changes": len(changed),
        "changed": changed[:MAX_CHANGED],
        "last_commit": last if code == 0 and last else None,
    }


def tracked(root):
    code, _ = git(root, "ls-files", "--error-unmatch", "--", NOTES)
    return code == 0


def ignored(root):
    code, _ = git(root, "check-ignore", "-q", "--", NOTES)
    return code == 0


def check_summary(out):
    bits = [out["name"]]
    if out["git"]:
        bits.append(f"branch {out['branch']}")
        bits.append(f"{out['changes']} uncommitted")
        if out["ahead"]:
            bits.append(f"{out['ahead']} not pushed")
        if out["upstream"] is None:
            bits.append("no upstream")
    else:
        bits.append("not a git repo")
    notes = out["notes"]
    bits.append(f"notes: {notes['lines']} lines" if notes["exists"] else "notes: none")
    return ", ".join(bits)


def cmd_check(cwd, args):
    root, is_git = find_root(cwd)
    notes_path = os.path.join(root, NOTES)
    exists = os.path.isfile(notes_path)
    lines = len(read_text(notes_path).splitlines()) if exists else 0
    out = {
        "root": root,
        "name": os.path.basename(root),
        "git": is_git,
        "home": real(root) == real(os.path.expanduser("~")),
        "notes": {
            "path": notes_path,
            "exists": exists,
            "lines": lines,
            "tracked": tracked(root) if is_git else False,
            "ignored": ignored(root) if is_git else False,
        },
        "backup": find_backup(root),
    }
    out.update(git_state(root) if is_git else NO_GIT)
    return out, check_summary(out)


def exclude_file(root):
    """The repo's local exclude file. The common dir makes worktrees share the main repo's file."""
    code, common = git(root, "rev-parse", "--git-common-dir")
    if code != 0 or not common:
        raise RuntimeError("could not find the git folder")
    return os.path.join(root, common, "info", "exclude")  # join keeps an absolute common as is


def add_line(path, line):
    """Append line to path unless it is already there. Returns True if it was added."""
    text = read_text(path) if os.path.exists(path) else ""
    if line in (l.strip() for l in text.splitlines()):
        return False
    if text and not text.endswith("\n"):
        text += "\n"
    write_text(path, text + line + "\n")
    return True


def cmd_protect(cwd, args):
    root, is_git = find_root(cwd)
    if not is_git:
        return {"root": root, "git": False, "added": False, "ignored": False}, \
            "not a git repo: nothing to protect"
    if tracked(root):
        raise Refused(f"{NOTES} is already tracked by git: ignoring it will not keep it out of commits. "
                      "Ask the user before removing it from git.", root=root, git=True, tracked=True)
    exclude, added = None, False
    if not ignored(root):
        exclude = exclude_file(root)
        added = add_line(exclude, NOTES)
    code, status = git(root, "status", "--porcelain", "--untracked-files=all", "--", NOTES)
    hidden = ignored(root) and not (code == 0 and status)
    out = {"root": root, "git": True, "added": added, "ignored": hidden,
           "tracked": False, "exclude": exclude}
    if not out["ignored"]:
        raise Refused(f"{NOTES} is still visible to git", **out)
    return out, f"{NOTES} is kept out of git" + (" (added to .git/info/exclude)" if added else "")


def cmd_backup(cwd, args):
    root, _ = find_root(cwd)
    notes_path = os.path.join(root, NOTES)
    if not os.path.isfile(notes_path):
        raise Refused(f"no {NOTES} in {root} to back up", root=root)
    path = find_backup(root) or new_backup_path(root)
    write_text(path, f"{SOURCE_PREFIX}{root}{SOURCE_SUFFIX}\n" + read_text(notes_path))
    return {"root": root, "backup": path}, f"backed up to {path}"


def cmd_restore(cwd, args):
    root, _ = find_root(cwd)
    force = "--force" in args
    notes_path = os.path.join(root, NOTES)
    path = find_backup(root)
    if not path:
        raise Refused(f"no backup for {root} in {notes_dir()}", root=root, restored=False)
    if os.path.exists(notes_path) and not force:
        raise Refused(f"{NOTES} already exists; pass --force to replace it with the backup",
                      root=root, backup=path, restored=False)
    _, _, body = read_text(path).partition("\n")  # drop the source line
    write_text(notes_path, body)
    return {"root": root, "backup": path, "restored": True}, f"restored {NOTES} from {path}"


COMMANDS = {"check": cmd_check, "protect": cmd_protect, "backup": cmd_backup, "restore": cmd_restore}


def main(argv):
    if not argv or argv[0] not in COMMANDS:
        sys.stderr.write(__doc__)
        return 1
    try:
        out, summary = COMMANDS[argv[0]](os.getcwd(), argv[1:])
        code = 0
    except Refused as e:
        out, summary, code = dict(e.extra, error=str(e)), "refused: " + str(e), 2
    except Exception as e:  # report, never crash with a traceback the agent must parse
        out, summary, code = {"error": f"{type(e).__name__}: {e}"}, "error: " + str(e), 1
    for stream in (sys.stdout, sys.stderr):  # Windows consoles may not default to UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.stderr.write("relay: " + summary + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
