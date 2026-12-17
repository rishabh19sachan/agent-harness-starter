"""Generates docs/architecture.svg (render to PNG with: rsvg-convert -w 2400 ...)."""
from pathlib import Path

W, H = 1200, 1500
BG, CARD, MUTED, TXT = "#0B1220", "#111A2E", "#94A3B8", "#E2E8F0"
F = "Inter, DejaVu Sans, sans-serif"
o = []


def text(x, y, s, size=17, fill=TXT, weight=400, anchor="start", extra=""):
    o.append(f'<text x="{x}" y="{y}" font-family="{F}" font-size="{size}" fill="{fill}" '
             f'font-weight="{weight}" text-anchor="{anchor}" {extra}>{s}</text>')


def card(x, y, w, h, num, title, lines, color):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{CARD}" '
             f'stroke="{color}" stroke-width="2"/>')
    o.append(f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{color}"/>')
    o.append(f'<circle cx="{x+34}" cy="{y+34}" r="17" fill="{color}"/>')
    text(x + 34, y + 40, num, 15, BG, 800, "middle")
    text(x + 62, y + 41, title, 21, TXT, 700)
    for i, ln in enumerate(lines):
        text(x + 24, y + 78 + i * 26, ln, 16, MUTED)


def arrow(d, color=MUTED, dash=False, label=None, lx=0, ly=0):
    da = 'stroke-dasharray="7 6"' if dash else ""
    o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.5" {da} '
             f'marker-end="url(#ah)"/>')
    if label:
        text(lx, ly, label, 14, color, 600, "middle")


o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
o.append('<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" '
         'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#94A3B8"/>'
         '</marker><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#60A5FA"/>'
         '<stop offset="1" stop-color="#A78BFA"/></linearGradient></defs>')
o.append(f'<rect width="{W}" height="{H}" fill="{BG}"/>')

# Title
text(60, 82, "AI Agent = LLM + Harness", 46, "url(#g)", 800)
text(60, 122, "8 components that make an agent reliable, not just intelligent", 21, MUTED)

# Goal input
o.append(f'<rect x="60" y="155" width="1080" height="58" rx="12" fill="#0F172A" stroke="#334155"/>')
text(84, 191, "GOAL  +  ACCEPTANCE CRITERIA", 18, TXT, 700)
text(1116, 191, "\u201cdone\u201d is verified, not claimed", 16, MUTED, 400, "end")
arrow("M600,213 L600,250")

# Harness frame
o.append('<rect x="40" y="255" width="1120" height="985" rx="22" fill="none" stroke="#334155" '
         'stroke-width="2" stroke-dasharray="10 8"/>')
o.append(f'<rect x="70" y="243" width="120" height="26" rx="6" fill="{BG}"/>')
text(82, 262, "HARNESS", 15, "#64748B", 800, extra='letter-spacing="3"')

# 01 loop
card(70, 285, 1060, 110, "01", "Agent Execution Loop",
     ["Budgets: steps \u00b7 tokens \u00b7 wall-clock \u00b7 retries   |   Stop rules: success, budget hit, error streak"],
     "#60A5FA")
text(1110, 326, "\u21bb", 34, "#60A5FA", 700, "end")

# Middle row
card(70, 425, 330, 165, "02", "Context Mgmt",
     ["Compaction past threshold", "Progressive disclosure", "Context isolation"], "#A78BFA")
card(70, 610, 330, 165, "05", "Memory &amp; State",
     ["Checkpoint every step", "PROGRESS.md for humans", "Resume after crash"], "#F472B6")

# LLM core
o.append('<rect x="465" y="470" width="250" height="250" rx="125" fill="#0F172A" stroke="url(#g)" stroke-width="4"/>')
text(590, 588, "LLM", 44, TXT, 800, "middle")
text(590, 620, "any model", 16, MUTED, 400, "middle")
text(590, 644, "Ollama \u00b7 vLLM \u00b7 NIM", 14, "#64748B", 400, "middle")

# Safety gate
o.append('<rect x="745" y="425" width="44" height="350" rx="10" fill="#1F1215" stroke="#F87171" stroke-width="2"/>')
text(767, 600, "07 \u00b7 SAFETY GATE", 15, "#F87171", 800, "middle",
     extra='transform="rotate(-90 767 600)" letter-spacing="2"')

card(810, 425, 320, 165, "03", "Tools &amp; Skills",
     ["Small, typed tools", "Skills loaded on demand", "MCP-ready registry"], "#34D399")
card(810, 610, 320, 165, "04", "Sandbox",
     ["No network, read-only FS", "CPU / mem / PID caps", "Workspace path jail"], "#F59E0B")

# Arrows middle
arrow("M600,395 L600,468")
arrow("M400,507 L470,560")
arrow("M400,692 L470,635")
arrow("M715,595 L743,595")
arrow("M789,507 L808,507")
arrow("M970,590 L970,608")

# Bottom row
card(70, 805, 520, 190, "06", "Evals &amp; Feedback Loop",
     ["Acceptance criteria run by the harness", "Fail \u2192 failures fed back to the agent",
      "Cap on eval rounds"], "#22D3EE")
card(610, 805, 520, 190, "07", "Safety &amp; Security",
     ["Least-privilege tool allowlist", "Human approval for risky actions",
      "Tool output = untrusted data \u00b7 audit log"], "#F87171")

arrow("M970,777 L970,792 L560,792 L560,803")
arrow("M330,805 Q430,790 490,705", "#22D3EE", True, "EVAL FAILED \u2192 retry", 190, 797)

# 08 obs
card(70, 1025, 1060, 185, "08", "Observability &amp; Cost", [], "#FACC15")
chips = ["traces / step", "tokens in/out", "latency", "errors", "cost $", "eval score"]
x = 94
for c in chips:
    w = 22 + len(c) * 10
    o.append(f'<rect x="{x}" y="1090" width="{w}" height="40" rx="20" fill="#1C1A0E" stroke="#FACC15"/>')
    text(x + w / 2, 1116, c, 16, "#FDE68A", 600, "middle")
    x += w + 14
text(94, 1172, "Every step traced \u2192 ship to OpenTelemetry / Langfuse; enforce budgets at the LLM gateway", 16, MUTED)

# Footer
text(600, 1310, "Same model + better harness = better agent", 34, TXT, 800, "middle")
text(600, 1355, "Stop asking \u201cwhich LLM?\u201d  Start asking \u201cwhat environment am I giving it?\u201d", 20, MUTED, 400, "middle")
o.append('<rect x="300" y="1398" width="600" height="50" rx="25" fill="#111A2E" stroke="#334155"/>')
text(600, 1430, "github.com/rishabh19sachan/agent-harness-starter", 18, "#93C5FD", 600, "middle")

o.append("</svg>")
Path(__file__).with_name("architecture.svg").write_text("\n".join(o))
