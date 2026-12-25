# Changelog

All notable changes to Relay. Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `scripts/notes_hook.py`, an optional `SessionStart` hook that says whether the notes are there each time a chat opens, or that only a backup is left. The README shows how to add it and check it with `/hooks`.

## [1.1.0] - 2026-12-22

### Changed
- Notes are more detailed: 150 to 200 lines instead of about 100, with exact commands and expected results, plus two new sections, **Key files** and **Traps** (problems already solved). When the file grows, old history is shortened first; rules, traps and decisions that still hold are never dropped.

### Fixed
- CI pins the macOS runner to `macos-15`; `macos-latest` jobs kept being cancelled before they started.

## [1.0.0] - 2026-12-22

### Added
- The `relay` skill: say you are closing the chat, in any language, and Relay warns about uncommitted files, unpushed commits and running programs, asks once, and after a yes saves `CLAUDE.local.md` at the project's top folder for the next Claude Code chat to load by itself.
- `scripts/relay.py` with `check`, `protect`, `backup` and `restore`. `protect` uses the repo's local `.git/info/exclude` (worktrees included), verifies that git ignores the notes, and refuses when git already tracks them. Backups go to `~/.claude/notes/<project>.md`.
- 30 unit tests and CI on Ubuntu, macOS and Windows.

### Tested
- A real Claude Code session: the first message got a warning and a question with no file written; "yes" wrote the notes, kept them out of `git status`, and made the backup. A new chat in the same folder answered what was left unfinished without opening a file.
- Triggering in real Claude Code sessions: 10 of 10 closing phrases in five languages ran Relay; 0 of 5 look-alikes ("close the modal", "ปิด popup", "ปิด server") did.
