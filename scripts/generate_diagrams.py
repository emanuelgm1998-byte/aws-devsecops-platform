"""Render original SVG and Mermaid diagrams from their editable source."""
from base64 import b64encode
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "architecture" / "diagrams"
X = (49, 412, 775)
Y = (167, 274, 381)
WIDTH = 294
HEIGHT = 78


def node_id(column, row):
    return f"node{column}{row}"


def svg(title, groups, edges, *, light=False):
    if light:
        background, boundary, boundary_line = "#ecf3f7", "#e5eef4", "#a7bac8"
        heading, card, card_line = "#12283d", "#ffffff", "#a7bac8"
        node_text, caption, arrow = "#12283d", "#3f5c72", "#527386"
        kicker = "#a5c5d7"
        header = '<rect width="1120" height="112" fill="#101d2d"/>\n'
        radius = 0
    else:
        background, boundary, boundary_line = "#0c1729", "#101f32", "#4b647f"
        heading, card, card_line = "#ffad58", "#192d47", "#405d7a"
        node_text, caption, arrow = "#eef5ff", "#b9cce1", "#faad58"
        kicker = "#ffad58"
        header = ""
        radius = 16

    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 520" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0l8 4-8 4z" fill="{arrow}"/></marker></defs>
<rect width="1120" height="520" rx="{radius}" fill="{background}"/>
{header}<text x="38" y="46" fill="{kicker}" letter-spacing="2" font-family="system-ui,sans-serif" font-size="13" font-weight="700">AWS DEVSECOPS PLATFORM / 02/07</text>
<text x="37" y="92" fill="#edf5ff" font-family="system-ui,sans-serif" font-size="34" font-weight="700">{escape(title)}</text>"""]
    for column, (label, _) in enumerate(groups):
        x = X[column] - 15
        parts.append(f'<rect x="{x}" y="118" width="324" height="360" rx="12" fill="{boundary}" '
                     f'stroke="{boundary_line}" stroke-dasharray="5 5"/>')
        parts.append(f'<text x="{X[column]}" y="149" fill="{heading}" font-family="system-ui,sans-serif" '
                     f'font-size="13" letter-spacing="1.2" font-weight="700">{escape(label)}</text>')
    for index, (sc, sr, tc, tr) in enumerate(edges):
        if sc == tc and abs(sr - tr) == 1:
            x = X[sc] + WIDTH - 37 - (index % 3) * 14
            start = Y[sr] + (HEIGHT if tr > sr else 0)
            end = Y[tr] + (0 if tr > sr else HEIGHT)
            path = f"M{x} {start}V{end}"
        elif sc == tc:
            x = X[sc] + WIDTH
            bend = x + 6 + index % 3 * 2
            path = f"M{x} {Y[sr]+HEIGHT/2}H{bend}V{Y[tr]+HEIGHT/2}H{x}"
        else:
            step = 1 if tc > sc else -1
            start = X[sc] + (WIDTH if step == 1 else 0)
            end = X[tc] + (0 if step == 1 else WIDTH)
            bend = (start + end) / 2 + (index % 5 - 2) * 5
            start_y = Y[sr] + 31 + (index % 3) * 10
            end_y = Y[tr] + 31 + (index % 3) * 10
            path = f"M{start} {start_y}H{bend}V{end_y}H{end}"
        parts.append(f'<path d="{path}" fill="none" stroke="{arrow}" stroke-width="1.7" marker-end="url(#arrow)"/>')
    for column, (_, nodes) in enumerate(groups):
        for row, (label, summary, *icon) in enumerate(nodes):
            x, y = X[column], Y[row]
            parts.append(f'<rect x="{x}" y="{y}" width="{WIDTH}" height="{HEIGHT}" rx="9" fill="{card}" stroke="{card_line}"/>')
            if icon:
                source = ROOT / "assets" / "aws" / f"{icon[0]}.svg"
                encoded = b64encode(source.read_bytes()).decode()
                parts.append(f'<image x="{x+13}" y="{y+17}" width="43" height="43" href="data:image/svg+xml;base64,{encoded}"/>')
                xpos = x + 66
            else:
                xpos = x + 15
            parts.append(f'<text x="{xpos}" y="{y+25}" fill="{node_text}" font-family="system-ui,sans-serif" '
                         f'font-size="17" font-weight="650">{escape(label)}</text>')
            for offset, line in enumerate(summary.replace(" |", "|").split("|")):
                parts.append(f'<text x="{xpos}" y="{y+48+offset*15}" fill="{caption}" '
                             f'font-family="system-ui,sans-serif" font-size="12.5">{escape(line)}</text>')
    return "\n".join(parts + ["</svg>", ""])


def mermaid(groups, edges):
    text = ["flowchart LR"]
    for column, (label, nodes) in enumerate(groups):
        text += [f'    subgraph boundary{column}["{label}"]', "        direction TB"]
        for row, (name, summary, *_) in enumerate(nodes):
            detail = escape(summary.replace(" |", "|")).replace("|", "<br/>")
            text.append(f'        {node_id(column, row)}["{escape(name)}<br/>{detail}"]')
        text.append("    end")
    for sc, sr, tc, tr in edges:
        text.append(f"    {node_id(sc, sr)} --> {node_id(tc, tr)}")
    return "\n".join(text) + "\n"


for identifier, title, groups, edges in json.loads((DIAGRAMS / "source.json").read_bytes()):
    (DIAGRAMS / f"{identifier}.svg").write_bytes(svg(title, groups, edges, light=identifier == "high-level").encode())
    (DIAGRAMS / f"{identifier}.mmd").write_bytes(mermaid(groups, edges).encode())
