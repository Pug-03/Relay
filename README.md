<p align="center">
  <img src="docs/icon.svg" width="96" height="96" alt="Relay icon">
</p>

<h1 align="center">Relay</h1>

<p align="center">
  <b>Close the chat. Keep the context.</b><br>
  Say <i>"I'm closing this chat"</i> and your next Claude Code chat picks up where this one left off, with nothing to copy or paste.
</p>

<p align="center">
  <a href="https://github.com/Pug-03/Relay/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Pug-03/Relay/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/Pug-03/Relay/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/Pug-03/Relay?style=flat-square&color=52525b"></a>
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-green?style=flat-square"></a>
  <img alt="Claude Code: tested" src="https://img.shields.io/badge/Claude%20Code-tested-2ea043?style=flat-square">
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="#what-gets-saved">What gets saved</a> ·
  <a href="#restore">Restore</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="#good-to-know">Good to know</a>
</p>

<p align="center">
  <img src="docs/demo.svg" width="860" alt="Terminal animation of a real Claude Code session: the user says they are closing the chat, Relay warns that greet.py is not committed and asks first, then saves CLAUDE.local.md and a backup. A new chat in the same folder answers what was left unfinished without opening any file.">
  <br>
  <sub>Replays a real Claude Code test session. The replies are its actual output, translated from Thai and shortened.</sub>
</p>

---

## Why Relay

A long Claude Code chat learns a lot: what you built, what you decided, how you like to work, what is still open. Then the chat ends, and the next one starts from zero. You explain it all again, or you keep a handoff note and paste it in every time.

Relay does the handoff for you. When you say you're closing the chat, it writes what the next chat needs into `CLAUDE.local.md` at the top of your project. Claude Code loads that file by itself at the start of every chat in that folder, so the next chat already knows.

<table>
  <tr>
    <td width="33%" valign="top"><h4>Asks first</h4>Nothing is written until you say yes. Say "not yet" and it carries on as if nothing happened.</td>
    <td width="33%" valign="top"><h4>Warns before you lose work</h4>Uncommitted files, commits not pushed, programs still running: you hear about them before you close.</td>
    <td width="33%" valign="top"><h4>Never reaches git</h4>The notes go in your repo's local <code>.git/info/exclude</code>, then Relay checks git really can't see them. Your <code>.gitignore</code> is untouched.</td>
  </tr>
  <tr>
    <td valign="top"><h4>Backed up</h4>A copy goes to <code>~/.claude/notes/</code>, so a deleted folder or a fresh clone loses nothing.</td>
    <td valign="top"><h4>Detailed, not bloated</h4>150 to 200 lines, updated in place. Your rules and decisions are kept; status and open work are rewritten each time.</td>
    <td valign="top"><h4>Any language</h4>"จะปิดแชทแล้ว", "I'm done for today", "今日はここまで": tested in five languages.</td>
  </tr>
</table>

## How it works

<p align="center">
  <img src="docs/flow.svg" width="860" alt="How Relay works: you say you are closing the chat, Relay checks for unsaved work, asks whether to close, you say yes or not yet, it saves CLAUDE.local.md, kept out of git and backed up, and the next chat reads it by itself">
</p>

Two turns, one question:

```text
you    ›  I'm closing this chat

claude ›  Left behind: greet.py is not committed.
          I'll save this chat to CLAUDE.local.md.
          Close this chat?

you    ›  yes

claude ›  Saved CLAUDE.local.md (git doesn't see it).
          Backup: ~/.claude/notes/demo.md
          Safe to close. greet.py is still uncommitted.
```

The judgement, what to write, is Claude's. The fixed steps run through a small, tested script, [`scripts/relay.py`](scripts/relay.py), so they work the same way every time:

| Command | What it does |
|---|---|
| `check` | Finds the project folder and reports uncommitted files, unpushed commits, the notes file and its backup. |
| `protect` | Adds `CLAUDE.local.md` to `.git/info/exclude` and verifies git ignores it. Refuses if git already tracks the file. |
| `backup` | Copies the notes to `~/.claude/notes/<project>.md`. |
| `restore` | Brings the backup back when the notes file is gone. |

## Install

One command:

```bash
git clone https://github.com/Pug-03/Relay ~/.claude/skills/relay
```

Then start a new Claude Code chat so it loads the skill. Relay needs `git` and Python 3, which most macOS and Linux machines already have.

**Update later:** `git -C ~/.claude/skills/relay pull`. **Uninstall:** delete the `~/.claude/skills/relay` folder. Your notes stay where they are.

Relay is for Claude Code only. Other agents don't load `CLAUDE.local.md`, so the next chat there wouldn't see the notes.

## Use

When you're done, say so in your own words, in any language:

- `I'm closing this chat`
- `that's it for today, bye`
- `จะปิดแชทแล้วนะ`

Relay tells you what would be left behind and asks once. Answer:

- **yes**: it saves and tells you it's safe to close;
- **not yet**: nothing is written;
- **commit first** (or anything else): it does that, then asks again.

You can also call it directly with `/relay`.

### The next chat

Close the chat, or quit your editor; nothing else needs to stay open. Days later:

1. Open Claude Code in the **same project folder**.
2. Claude Code loads `CLAUDE.local.md` before you type anything.
3. Carry on with your next request. Claude already knows how you like to work, the project, what is done, what is open and what was decided.

Want to check what it remembers first? Ask "what did we leave unfinished?" and it answers from the notes.

### See that the notes are there (recommended)

Claude Code loads the notes silently. Add this optional hook and every chat opens with a line that tells you whether they are there:

```text
Relay: notes found, updated 2026-12-22: /Users/you/code/demo/CLAUDE.local.md
```

If there are none, it says so, which usually means you opened the wrong folder. If only the backup is left, it tells you that too.

**1. Add the hook** to `~/.claude/settings.json`. If the file already has a `"hooks"` block, add only the `"SessionStart"` part inside it. Or paste this into Claude Code and ask it to add the hook for you.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/skills/relay/scripts/notes_hook.py",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

**2. Check it** by typing `/hooks` in Claude Code: `SessionStart` should list `notes_hook.py`. Then open a new chat and look for the line.

The hook only reads, and Relay works the same without it. It tells you the file is where Claude Code looks; to see what a chat actually loaded, type `/context` and look under **Memory files**.

## What gets saved

One file at the top of your project, `CLAUDE.local.md`, in English to keep it short. It tells the next chat which language to answer you in.

```markdown
# demo: notes for the next chat
Updated 2026-12-22 · branch main · last commit dd5e9b6 init
Saved by Relay when the last chat closed. Check git before trusting anything
here that git can tell you.

## How to work with this user
- Reply in Thai.
- Commit or push only when asked.

## Where we are
- Added `greet.py`: `greet(name)` returns `'Hello, ' + name`. Not run or tested.

## Still open
- `greet.py` is uncommitted (user said not to commit in that task).
```

This is the real file from the test session in the demo. Real projects also get **The project** (stack, exact build, run and test commands), **Key files**, **Traps** (problems already solved) and **Decided, don't redo**. Relay never writes passwords, keys, tokens or `.env` values: it says where a secret lives, never what it is.

## Restore

Deleted the folder, or cloned the repo again? Tell Claude Code to restore the notes, or run:

```bash
python3 ~/.claude/skills/relay/scripts/relay.py restore
```

It refuses to overwrite an existing `CLAUDE.local.md` unless you add `--force`.

## Tested

- **35 unit tests** on Ubuntu, macOS and Windows, against real git repos: clean and dirty trees, file names with spaces and Thai letters, renames, unpushed commits, worktrees, an exclude file without a final newline, a `.gitignore` that already covers the notes, a notes file git already tracks, backups with the same project name from two folders, restore with and without `--force`, the notes hook.
- **A real Claude Code session** (the demo): the first message got a warning and a question, with no file written; "yes" wrote the notes, `git status` stayed clean of them, and the backup appeared. A new chat in the same folder answered what was left unfinished without opening a file.
- **When it runs, in real Claude Code sessions: 15 of 15.** It ran for all 10 closing phrases (Thai, English, French, Japanese, Spanish) and for none of the 5 look-alikes, such as "close the modal when the user clicks outside it", "ปิด popup ใน index.html" and "ปิด server ที่รันอยู่".

## FAQ

<details>
<summary><b>Can I read or edit the notes?</b></summary>

Yes. `CLAUDE.local.md` is plain Markdown at the top of your project. Fix anything that is wrong; the next close keeps your edits where they are still true.

</details>

<details>
<summary><b>Does it cost tokens every chat?</b></summary>

A little: the notes are loaded at the start of each chat in that folder. That is why Relay keeps them to 150 to 200 lines, in English, and rewrites the status instead of adding to it.

</details>

<details>
<summary><b>I said "close" by accident. Will it write anything?</b></summary>

No. Relay always asks first. Answer "not yet" and nothing is written.

</details>

<details>
<summary><b>How do I stop using it in one project?</b></summary>

Delete `CLAUDE.local.md` there, and the backup in `~/.claude/notes/` if you want. Relay only writes when you close a chat through it.

</details>

<details>
<summary><b>Does it commit or push for me?</b></summary>

No. It tells you what is not committed or not pushed, and does it only if you ask. For tidy commits, use [Slice](https://github.com/Pug-03/Slice).

</details>

## Good to know

- **One file per project folder.** Open Claude Code in the same folder to get the notes. A chat started somewhere else won't see them.
- **Notes can go stale.** If you work without closing through Relay, the notes still describe the last time it ran. They tell Claude to check git first, and the next close brings them up to date.
- **Temp folders.** In our tests, Claude Code did not load `CLAUDE.local.md` for a project inside the system temp folder (`/tmp`). Ordinary folders such as `~/Documents` work.
- **Already tracked?** If your repo already commits a `CLAUDE.local.md`, Relay won't hide it and won't untrack it: it tells you and leaves the choice to you.
- **Pairs with [Slice](https://github.com/Pug-03/Slice).** Commit with Slice, then close with Relay. Slice also never commits `CLAUDE.local.md`.

## Contributing

Ideas and issues welcome. The skill is one readable file, [`SKILL.md`](SKILL.md), plus [`scripts/relay.py`](scripts/relay.py). Run the tests with `python3 -m unittest discover -s tests`. The images are generated by `docs/tools/*.py`. See the [CHANGELOG](CHANGELOG.md).

## License

[MIT](LICENSE)

---

<p align="center"><sub>© 2026 <a href="https://github.com/Pug-03">Pug-03</a> · Relay is open source under the <a href="LICENSE">MIT License</a>.</sub></p>
