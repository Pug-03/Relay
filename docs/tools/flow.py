"""Regenerates docs/flow.svg. Run: python3 docs/tools/flow.py"""
import os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
boxes = [("You say", "\"closing this chat\""), ("Relay checks", "unsaved work"), ("It asks", "close this chat?"),
         ("You say yes", "or \"not yet\""), ("Saves notes", "CLAUDE.local.md"), ("Next chat", "reads it itself")]
W, H = 860, 190
bw, bh, gap = 118, 74, 22
x0 = (W - (len(boxes) * bw + (len(boxes) - 1) * gap)) // 2
y = 48
out = []
for i, (a, b) in enumerate(boxes):
    x = x0 + i * (bw + gap)
    hl = (i == 3)
    out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="12" fill="{"#f2f2f2" if hl else "#161616"}" stroke="#3a3f47"/>')
    out.append(f'<text x="{x+bw/2}" y="{y+32}" text-anchor="middle" class="t" fill="{"#111" if hl else "#f2f2f2"}">{a}</text>')
    out.append(f'<text x="{x+bw/2}" y="{y+52}" text-anchor="middle" class="s" fill="{"#444" if hl else "#a1a1aa"}">{b}</text>')
    if i < len(boxes) - 1:
        out.append(f'<path d="M{x+bw+3} {y+bh/2} h{gap-8}" stroke="#71717a" stroke-width="2" marker-end="url(#m)"/>')
xs = x0 + 4 * (bw + gap) + bw / 2
yb = y + bh
out.append(f'<text x="{xs}" y="{yb+30}" text-anchor="middle" class="s" fill="#a1a1aa">kept out of git, backed up</text>')
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="How Relay works: you say you are closing the chat, Relay checks for unsaved work, asks whether to close, you say yes or not yet, it saves CLAUDE.local.md kept out of git and backed up, and the next chat reads it by itself.">
<style>.t{{font:700 14px system-ui,-apple-system,Segoe UI,sans-serif}}.s{{font:12px system-ui,-apple-system,Segoe UI,sans-serif}}</style>
<defs><marker id="m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#71717a"/></marker></defs>
<rect width="{W}" height="{H}" rx="16" fill="#0d1117"/>
{"".join(out)}
</svg>'''
open(D + "/flow.svg", "w").write(svg)
