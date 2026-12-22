"""Regenerates docs/demo.svg. Run: python3 docs/tools/demo.py

The lines replay a real Claude Code session (Sonnet, 22 Dec 2026): the replies are
its actual output, shortened; prompts are as typed.
"""
import os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
T = 20.0
H = 400
sp = "&#160;"


def kf(n, on, off):
    p = lambda t: round(t / T * 100, 2)
    return f"@keyframes {n}{{0%,{p(on)-0.01}%{{opacity:0}}{p(on)}%,{p(off)}%{{opacity:1}}{p(off)+0.4}%,100%{{opacity:0}}}}"


E = []


def add(y, m, on, off, cls=""):
    E.append((y, m, on, off, cls))


you = f'<tspan class="d">you{sp}›</tspan>{sp}{sp}'
cl = f'<tspan class="d">claude{sp}›</tspan>{sp}{sp}'
ind = sp * 10
ok = f'<tspan class="good">✓</tspan>{sp}{sp}'
# scene 1: closing the chat
add(60, 'CHAT 1 · REAL CLAUDE CODE SESSION', 0.2, 12.4, "lbl good")
add(100, you + 'add greet.py with greet(name). don\'t commit', 0.5, 12.4)
add(136, you + 'I\'m closing this chat', 1.6, 12.4)
add(172, cl + 'Left behind: greet.py is not committed.', 2.6, 12.4)
add(198, ind + 'I\'ll save this chat to CLAUDE.local.md.', 3.1, 12.4)
add(224, ind + 'Close this chat?', 3.6, 12.4)
add(260, you + 'yes', 5.0, 12.4)
add(296, ok + 'saved CLAUDE.local.md' + sp * 2 + '<tspan class="d">git doesn\'t see it</tspan>', 6.2, 12.4)
add(322, ok + 'backup in ~/.claude/notes/demo.md', 6.8, 12.4)
add(348, ok + 'safe to close · greet.py still uncommitted', 7.4, 12.4)
# scene 2: the next chat
add(60, 'CHAT 2 · NEW SESSION, SAME FOLDER, NOTHING PASTED', 12.8, 19.6, "lbl good")
add(100, you + 'what did we leave unfinished?', 13.2, 19.6)
add(136, cl + 'Added greet.py: greet(name) returns \'Hello, \' + name.', 14.4, 19.6)
add(162, ind + 'Still open: not run or tested, not committed', 15.0, 19.6)
add(188, ind + '(you said not to commit then).', 15.4, 19.6)
add(232, '<tspan class="d">It read CLAUDE.local.md on start. No files opened, no commands run.</tspan>', 16.4, 19.6, "x")

css = "".join(kf(f"k{i}", e[2], e[3]) for i, e in enumerate(E))
body = "".join(f'<text class="a {c}" style="animation-name:k{i}" x="30" y="{y}">{m}</text>\n'
               for i, (y, m, on, off, c) in enumerate(E))
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="{H}" viewBox="0 0 860 {H}" role="img" aria-label="Terminal animation of a real Claude Code session. The user says they are closing the chat; Relay warns that greet.py is not committed and asks first. After yes, it saves CLAUDE.local.md, which git does not see, and a backup. In a new chat in the same folder, Claude answers what was left unfinished without opening any file.">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:15px;fill:#e6e6e6}}
.d{{fill:#8a8a8a}} .good{{fill:#4ade80}}
.lbl{{font-size:13px;font-weight:700;letter-spacing:.14em}}
.a{{opacity:0;animation-duration:{T}s;animation-iteration-count:infinite;animation-timing-function:linear}}
{css}
@media (prefers-reduced-motion:reduce){{.a{{animation:none;opacity:1}}.x{{display:none}}}}
</style>
<rect width="860" height="{H}" rx="14" fill="#161616"/>
<rect width="860" height="38" rx="14" fill="#232323"/><rect y="24" width="860" height="14" fill="#232323"/>
<circle cx="24" cy="19" r="6" fill="#ff5f57"/><circle cx="46" cy="19" r="6" fill="#febc2e"/><circle cx="68" cy="19" r="6" fill="#28c840"/>
<text x="430" y="24" text-anchor="middle" style="font-size:13px;fill:#8a8a8a">claude</text>
<g transform="translate(0,28)">
{body}</g>
</svg>'''
open(D + "/demo.svg", "w").write(svg)
