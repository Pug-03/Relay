#!/usr/bin/env python3
"""Optional SessionStart hook: say whether Relay's notes are there when a chat opens.

Looks for CLAUDE.local.md in the chat's folder and its parents, where Claude Code
loads it from. Read-only, and never stops a chat from opening.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
from relay import NOTES, find_backup  # noqa: E402


def message(cwd):
    folders = [os.path.realpath(cwd)]
    while os.path.dirname(folders[-1]) != folders[-1]:
        folders.append(os.path.dirname(folders[-1]))
    for folder in folders:
        path = os.path.join(folder, NOTES)
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                found = re.search(r"^Updated (\d{4}-\d\d-\d\d)", f.read(2000), re.M)
            return "Relay: notes found" + (f", updated {found.group(1)}" if found else "") + f": {path}"
    for folder in folders:
        backup = find_backup(folder)
        if backup:
            return f"Relay: no notes here, but there is a backup: {backup}. Ask Claude to restore it."
    return f"Relay: no notes for {folders[0]}"


if __name__ == "__main__":
    try:
        print(json.dumps({"systemMessage": message(json.load(sys.stdin).get("cwd") or os.getcwd())}))
    except Exception as e:  # a broken hook must not get in the way of the chat
        print(f"relay notes hook: {e}", file=sys.stderr)
