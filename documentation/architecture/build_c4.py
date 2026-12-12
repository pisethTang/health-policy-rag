# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Build the C4 container diagram for health-policy-rag.

Run from the project root:

    uv run documentation/architecture/build_c4.py

It writes two files next to this script, from one computed layout:
  - c4-container.excalidraw  open and edit in Excalidraw
  - c4-container.svg         the same picture as plain SVG, so GitHub can show it

Then it reads the Excalidraw file back and checks it. If any boxes overlap,
arrows cross, text does not fit its box, or a binding points to a missing
element, it lists every problem and exits with status 1.

To change a status, edit the last column of ELEMENTS and run it again.
Do not edit the generated files by hand: the next run overwrites them.

Box text: Excalidraw allows one bound text per box, so the 18 px name is the
bound text and the two 13 px lines under it are a separate text element. The
name ends with blank lines that reserve room for them, so the name stays in
place when Excalidraw re-centres it.
"""

from __future__ import annotations

import json
import math
import sys
import zlib
from dataclasses import dataclass
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
EXCALIDRAW_PATH = HERE / "c4-container.excalidraw"
SVG_PATH = HERE / "c4-container.svg"

TITLE = "health-policy-rag: C4 container diagram"
SUBTITLE = "Status as of 12 Dec 2026"

# ---------------------------------------------------------------------------
# Content. Status is one of: built, in_progress, planned, or None (no colour).
# ---------------------------------------------------------------------------
STATUS = {
    "built": {"fill": "#b2f2bb", "stroke": "#2b8a3e", "style": "solid",
              "key": "BUILT: exists and works"},
    "in_progress": {"fill": "#ffec99", "stroke": "#e67700", "style": "solid",
                    "key": "PROVISIONED or IN PROGRESS"},
    "planned": {"fill": "#e9ecef", "stroke": "#868e96", "style": "dashed",
                "key": "PLANNED: not built yet"},
}
NEUTRAL = {"fill": "#ffffff", "stroke": "#1e1e1e", "style": "solid"}

# key: shape, name, [technology], description, status
ELEMENTS = {
    "staff": ("person", "SA Health staff", "[Person]",
              "Asks questions about the policies", None),
    "ui": ("container", "Streamlit UI", "[Python, Streamlit]",
           "Chat page for asking questions", "planned"),
    "api": ("container", "API", "[Python, FastAPI]",
            "Guardrails, retrieval, answer building", "planned"),
    "evaluation": ("container", "Evaluation", "[Python, R/Quarto]",
                   "Measures retrieval and answer quality", "planned"),
    "ingestion": ("container", "Ingestion pipeline", "[Python scripts]",
                  "Download, extract, chunk, index", "in_progress"),
    "sahealth": ("external", "SA Health website", "[HTTPS]",
                 "Public policy PDFs", "built"),
    "openai": ("external", "Azure OpenAI via Microsoft Foundry",
               "[text-embedding-3-small, gpt-4.1-mini]", "Embeddings and answers", "built"),
    "search": ("external", "Azure AI Search", "[Free tier, index policy-chunks]",
               "Hybrid search over chunks", "built"),
    "mlflow": ("external", "MLflow", "[tracking]",
               "Traces: quality, cost, latency", "planned"),
}

# key: from, to, what, [how]
RELATIONSHIPS = {
    "staff-ui": ("staff", "ui", "Asks question", "[HTTPS]"),
    "ui-api": ("ui", "api", "Sends question", "[HTTPS/JSON]"),
    "api-search": ("api", "search", "Hybrid search", "[HTTPS]"),
    "api-openai": ("api", "openai", "Embeds question, gets answer", "[HTTPS]"),
    "api-mlflow": ("api", "mlflow", "Logs traces", ""),
    "evaluation-api": ("evaluation", "api", "Runs test questions", "[HTTPS/JSON]"),
    "evaluation-openai": ("evaluation", "openai", "Full-doc baseline, judging", "[HTTPS]"),
    "ingestion-sahealth": ("ingestion", "sahealth", "Downloads PDFs", "[HTTPS]"),
    "ingestion-search": ("ingestion", "search", "Uploads chunks + embeddings", "[HTTPS]"),
    "ingestion-openai": ("ingestion", "openai", "Embeds chunks", "[HTTPS]"),
}

# ---------------------------------------------------------------------------
# Style and sizes
# ---------------------------------------------------------------------------
INK = "#1e1e1e"
MUTED = "#495057"
FONT_FAMILY = 2          # Helvetica in Excalidraw
SVG_FONT = "Helvetica, Arial, sans-serif"
NAME_SIZE = 18
DETAIL_SIZE = 13         # [technology] and description lines
LABEL_SIZE = 13          # arrow labels
LINE_HEIGHT = 1.25
BIND_GAP = 8             # gap between an arrow end and its box (same as the binding gap)
MIN_GAP = 60             # minimum space between two boxes
BOX_H = 100
MIN_BOX_W = 260
BOX_PAD_X = 16
FONT_SAFETY = 1.06       # text widths below are Helvetica's; allow for a slightly wider fallback font
UPDATED = 1765497600000  # fixed timestamp, so re-running gives an identical file

# Helvetica advance widths (1/1000 em) for ASCII 32..126, from the standard font metrics.
_REGULAR = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
            556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
            1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
            667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
            333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
            556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
_BOLD = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278,
         556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611,
         975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
         667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556,
         333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611,
         611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]


def line_width(line: str, size: float, bold: bool = False) -> float:
    table = _BOLD if bold else _REGULAR
    units = sum(table[ord(c) - 32] if 32 <= ord(c) <= 126 else 600 for c in line)
    return units * size / 1000


def text_size(text: str, size: float, bold: bool = False) -> tuple[float, float]:
    lines = text.split("\n")
    w = max(line_width(line, size, bold) for line in lines)
    return round(w, 2), round(len(lines) * size * LINE_HEIGHT, 2)


def box_width(name: str, tech: str, desc: str) -> int:
    widest = max(line_width(name, NAME_SIZE, bold=True), line_width(tech, DETAIL_SIZE),
                 line_width(desc, DETAIL_SIZE)) * FONT_SAFETY
    return max(MIN_BOX_W, math.ceil((widest + 2 * BOX_PAD_X) / 10) * 10)


# Box text layout: name line, then room for two detail lines.
NAME_LH = NAME_SIZE * LINE_HEIGHT
DETAIL_LH = DETAIL_SIZE * LINE_HEIGHT
BLANK_LINES = math.ceil((2 * DETAIL_LH + 6) / NAME_LH)
NAME_BLOCK_H = (1 + BLANK_LINES) * NAME_LH


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
@dataclass
class Rect:
    id: str
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2


def top(r: Rect, dx: float = 0):
    return (r.cx + dx, r.y - BIND_GAP)


def bottom(r: Rect, dx: float = 0):
    return (r.cx + dx, r.bottom + BIND_GAP)


def left(r: Rect, dy: float = 0):
    return (r.x - BIND_GAP, r.cy + dy)


def right(r: Rect, dy: float = 0):
    return (r.right + BIND_GAP, r.cy + dy)


def point_at_x(p, q, x):
    t = (x - p[0]) / (q[0] - p[0])
    return (x, p[1] + t * (q[1] - p[1]))


def place_label(points, at=None):
    """Return (points, label centre) so Excalidraw draws the label at `at`.

    Excalidraw puts an arrow label on the middle point (odd number of points)
    or the middle of the middle segment (even number). Extra points on the line
    itself do not change its shape, so add them until `at` is the middle point.
    """
    pts = [tuple(map(float, p)) for p in points]
    if at is None:
        if len(pts) != 2:
            raise ValueError("give `at` for arrows with bends")
        return pts, ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
    at = (float(at[0]), float(at[1]))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if abs(math.dist(a, at) + math.dist(at, b) - math.dist(a, b)) < 0.5:
            pts.insert(i + 1, at)
            k = i + 1
            break
    else:
        raise ValueError(f"label point {at} is not on the arrow {points}")
    while k < len(pts) - 1 - k:
        pts.insert(1, ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2))
        k += 1
    while k > len(pts) - 1 - k:
        pts.insert(len(pts) - 1, ((pts[-2][0] + pts[-1][0]) / 2, (pts[-2][1] + pts[-1][1]) / 2))
    return pts, at


def _seed(element_id: str, salt: str = "") -> int:
    return zlib.crc32(f"{element_id}{salt}".encode()) & 0x7FFFFFFF


# ---------------------------------------------------------------------------
# Scene: Excalidraw elements plus facts the checks and the SVG writer need
# ---------------------------------------------------------------------------
class Scene:
    def __init__(self) -> None:
        self.elements: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.meta: dict[str, dict] = {}
        self.rects: dict[str, Rect] = {}

    def _add(self, el: dict, *, kind: str, layer: int = 2, **meta) -> dict:
        if el["id"] in self.by_id:
            raise ValueError(f"duplicate id {el['id']}")
        self.elements.append(el)
        self.by_id[el["id"]] = el
        self.meta[el["id"]] = {"kind": kind, "layer": layer, **meta}
        return el

    @staticmethod
    def _base(element_id, element_type, x, y, w, h, *, stroke=INK, bg="transparent",
              width=2, style="solid", roundness=None) -> dict:
        return {
            "id": element_id, "type": element_type,
            "x": round(x, 2), "y": round(y, 2), "width": round(w, 2), "height": round(h, 2),
            "angle": 0, "strokeColor": stroke, "backgroundColor": bg, "fillStyle": "solid",
            "strokeWidth": width, "strokeStyle": style, "roughness": 1, "opacity": 100,
            "groupIds": [], "frameId": None, "roundness": roundness,
            "seed": _seed(element_id), "version": 1, "versionNonce": _seed(element_id, "nonce"),
            "isDeleted": False, "boundElements": [], "updated": UPDATED, "link": None,
            "locked": False,
        }

    def ordered(self) -> list[dict]:
        return sorted(self.elements, key=lambda e: self.meta[e["id"]]["layer"])

    def text(self, element_id, text, x, y, size, *, color=INK, align="left", valign="top",
             container=None, kind="text", layer=2, bold=False, **meta) -> dict:
        w, h = text_size(text, size)
        el = self._base(element_id, "text", x, y, w, h, stroke=color, width=1)
        el.update({"text": text, "originalText": text, "fontSize": size,
                   "fontFamily": FONT_FAMILY, "textAlign": align, "verticalAlign": valign,
                   "containerId": container, "lineHeight": LINE_HEIGHT, "autoResize": True})
        return self._add(el, kind=kind, layer=layer, bold=bold, **meta)

    def component(self, key: str, x: float, y: float, w: float) -> Rect:
        shape, name, tech, desc, status = ELEMENTS[key]
        st = STATUS[status] if status else NEUTRAL
        box_id = f"box-{key}"
        r = Rect(box_id, x, y, w, BOX_H)
        roundness = None if shape == "external" else {"type": 3}
        el = self._base(box_id, "rectangle", x, y, w, BOX_H, stroke=st["stroke"], bg=st["fill"],
                        style=st["style"], roundness=roundness)
        self._add(el, kind="component", shape=shape, status=status, name=name)
        self.rects[key] = r
        if shape == "person":
            d = 56
            head = self._base(f"head-{key}", "ellipse", r.cx - d / 2, y - d + 4, d, d,
                              stroke=st["stroke"], bg=st["fill"])
            self._add(head, kind="person-head", owner=box_id)

        name_w = line_width(name, NAME_SIZE)
        block_top = r.cy - NAME_BLOCK_H / 2
        self.text(f"name-{key}", name + "\n" * BLANK_LINES, r.cx - name_w / 2, block_top,
                  NAME_SIZE, align="center", valign="middle", container=box_id,
                  kind="box-name", owner=box_id, bold=True)
        el["boundElements"].append({"type": "text", "id": f"name-{key}"})
        details = f"{tech}\n{desc}"
        dw, dh = text_size(details, DETAIL_SIZE)
        dy = block_top + NAME_LH + (BLANK_LINES * NAME_LH - dh) / 2
        self.text(f"details-{key}", details, r.cx - dw / 2, dy, DETAIL_SIZE, color=MUTED,
                  align="center", kind="box-details", owner=box_id)
        return r

    def arrow(self, key: str, path, *, label_at=None) -> None:
        src_key, dst_key, what, how = RELATIONSHIPS[key]
        src, dst = self.rects[src_key], self.rects[dst_key]
        label = f"{what}\n{how}" if how else what
        pts, centre = place_label(path, label_at)
        self._arrow_element(f"arrow-{key}", pts, src.id, dst.id)
        lw, lh = text_size(label, LABEL_SIZE)
        label_id = f"label-{key}"
        self.text(label_id, label, centre[0] - lw / 2, centre[1] - lh / 2, LABEL_SIZE,
                  align="center", valign="middle", container=f"arrow-{key}",
                  kind="arrow-label", layer=3, owner=f"arrow-{key}")
        self.by_id[f"arrow-{key}"]["boundElements"].append({"type": "text", "id": label_id})

    def _arrow_element(self, arrow_id, pts, src_id, dst_id, kind="arrow") -> dict:
        x0, y0 = pts[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts]
        xs, ys = [p[0] for p in rel], [p[1] for p in rel]
        el = self._base(arrow_id, "arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys))
        el.update({
            "points": rel, "lastCommittedPoint": None, "startArrowhead": None,
            "endArrowhead": "arrow", "elbowed": False,
            "startBinding": {"elementId": src_id, "focus": 0, "gap": BIND_GAP} if src_id else None,
            "endBinding": {"elementId": dst_id, "focus": 0, "gap": BIND_GAP} if dst_id else None,
        })
        self._add(el, kind=kind, layer=3)
        for bound in (src_id, dst_id):
            if bound:
                self.by_id[bound]["boundElements"].append({"type": "arrow", "id": arrow_id})
        return el

    def boundary(self, x, y, w, h) -> Rect:
        el = self._base("boundary-system", "rectangle", x, y, w, h, style="dashed")
        self._add(el, kind="boundary", layer=1)
        self.text("boundary-name", "health-policy-rag", x + 20, y + h - 56, 16,
                  kind="boundary-label", bold=True)
        self.text("boundary-type", "[Software System]", x + 20, y + h - 32, DETAIL_SIZE,
                  color=MUTED, kind="boundary-label")
        return Rect(el["id"], x, y, w, h)

    def key(self, right_edge: float, y: float) -> Rect:
        """The key: C4 shapes on the left, status colours on the right."""
        pad, sw, sh, row = 20, 44, 26, 36
        shapes = [
            ("person", "Person: someone who uses the system"),
            ("container", "Container: an app or scripts we build"),
            ("external", "External system: run by someone else"),
            ("boundary", "System boundary: what this project owns"),
            ("arrow", "Arrow: what it does [how]"),
        ]
        statuses = [(s, STATUS[s]["key"]) for s in STATUS]
        col1_w = sw + 12 + max(line_width(t, 13) for _, t in shapes)
        col2_w = sw + 12 + max(line_width(t, 13) for _, t in statuses)
        w = pad + col1_w + 40 + col2_w + pad
        h = pad + 24 + 12 + row * len(shapes) - (row - sh) + pad
        x = right_edge - w
        frame = self._base("key", "rectangle", x, y, w, h, width=1, roundness={"type": 3})
        self._add(frame, kind="key")
        self.text("key-title", "Key", x + pad, y + pad, 16, kind="key-text", bold=True)
        self.text("key-status-title", "Status (all three diagrams)", x + pad + col1_w + 40,
                  y + pad, 13, color=MUTED, kind="key-text")

        def row_y(i):
            return y + pad + 24 + 12 + i * row

        for i, (shape, label) in enumerate(shapes):
            sx, sy = x + pad, row_y(i)
            if shape == "person":
                head = self._base("key-person-head", "ellipse", sx + sw / 2 - 7, sy - 4, 14, 14,
                                  width=1)
                self._add(head, kind="key-shape")
                body = self._base("key-person-body", "rectangle", sx + 6, sy + 8, sw - 12,
                                  sh - 8, width=1, roundness={"type": 3})
                self._add(body, kind="key-shape")
            elif shape == "arrow":
                self._arrow_element("key-arrow", [(sx, sy + sh / 2), (sx + sw, sy + sh / 2)],
                                    None, None, kind="key-arrow")
            else:
                el = self._base(f"key-{shape}", "rectangle", sx, sy, sw, sh, width=1,
                                style="dashed" if shape == "boundary" else "solid",
                                roundness={"type": 3} if shape == "container" else None,
                                bg="transparent" if shape == "boundary" else "#ffffff")
                self._add(el, kind="key-shape")
            self.text(f"key-text-{shape}", label, sx + sw + 12, sy + (sh - 16.25) / 2, 13,
                      kind="key-text")
        for i, (status, label) in enumerate(statuses):
            st = STATUS[status]
            sx, sy = x + pad + col1_w + 40, row_y(i)
            el = self._base(f"key-status-{status}", "rectangle", sx, sy, sw, sh,
                            stroke=st["stroke"], bg=st["fill"], style=st["style"],
                            roundness={"type": 3})
            self._add(el, kind="key-shape")
            self.text(f"key-text-{status}", label, sx + sw + 12, sy + (sh - 16.25) / 2, 13,
                      kind="key-text")
        return Rect("key", x, y, w, h)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
# Azure AI Search sits left of the system and Azure OpenAI right of it. The API
# and the ingestion pipeline both use both services; with both services on the
# same side, two of those four arrows would have to cross.
ZONE = 280        # space inside the boundary beside the centre column, for arrow labels
SIDE_GAP = 90     # space between the boundary and the external systems beside it
ROW_GAP = 110     # vertical space between containers, for arrow labels


def build() -> Scene:
    s = Scene()
    s.text("title", TITLE, 40, 30, 28, kind="heading", bold=True)
    s.text("subtitle", SUBTITLE, 40, 72, 16, color=MUTED, kind="heading")

    w = {k: box_width(*ELEMENTS[k][1:4]) for k in ELEMENTS}
    centre_w = max(w[k] for k in ("ui", "api", "evaluation", "ingestion"))
    right_w = max(w["openai"], w["mlflow"])

    search_x = 60
    boundary_x = search_x + w["search"] + SIDE_GAP
    cx = boundary_x + ZONE + centre_w / 2
    boundary_right = cx + centre_w / 2 + ZONE
    right_x = boundary_right + SIDE_GAP

    body_y = 190
    boundary_y = body_y + BOX_H + 90
    rows = [boundary_y + 60 + i * (BOX_H + ROW_GAP) for i in range(4)]
    boundary_bottom = rows[3] + BOX_H + 90
    sah_y = boundary_bottom + 100

    staff = s.component("staff", cx - w["staff"] / 2, body_y, w["staff"])
    ui = s.component("ui", cx - centre_w / 2, rows[0], centre_w)
    api = s.component("api", cx - centre_w / 2, rows[1], centre_w)
    ev = s.component("evaluation", cx - centre_w / 2, rows[2], centre_w)
    ing = s.component("ingestion", cx - centre_w / 2, rows[3], centre_w)
    search = s.component("search", search_x, rows[1], w["search"])
    oai = s.component("openai", right_x, rows[1], right_w)
    s.component("mlflow", right_x, rows[0], right_w)
    sah = s.component("sahealth", cx - w["sahealth"] / 2, sah_y, w["sahealth"])
    s.boundary(boundary_x, boundary_y, boundary_right - boundary_x, boundary_bottom - boundary_y)
    s.key(right_x + right_w, 110)

    zone_l_mid = boundary_x + ZONE / 2
    zone_r_mid = api.right + ZONE / 2
    s.arrow("staff-ui", [bottom(staff), top(ui)],
            label_at=(cx, (staff.bottom + boundary_y) / 2))
    s.arrow("ui-api", [bottom(ui), top(api)])
    s.arrow("api-search", [left(api), right(search)], label_at=(zone_l_mid, api.cy))
    s.arrow("api-openai", [right(api), left(oai)], label_at=(zone_r_mid, api.cy))
    p, q = right(api, -30), left(s.rects["mlflow"], 20)
    s.arrow("api-mlflow", [p, q], label_at=point_at_x(p, q, zone_r_mid))
    s.arrow("evaluation-api", [top(ev), bottom(api)])
    s.arrow("evaluation-openai",
            [right(ev), (oai.cx - 50, ev.cy), (oai.cx - 50, oai.bottom + BIND_GAP)],
            label_at=(zone_r_mid, ev.cy))
    s.arrow("ingestion-openai",
            [right(ing), (oai.cx + 50, ing.cy), (oai.cx + 50, oai.bottom + BIND_GAP)],
            label_at=(zone_r_mid, ing.cy))
    s.arrow("ingestion-search",
            [left(ing), (search.cx, ing.cy), (search.cx, search.bottom + BIND_GAP)],
            label_at=(zone_l_mid, ing.cy))
    s.arrow("ingestion-sahealth", [bottom(ing), top(sah)],
            label_at=(cx, (boundary_bottom + sah_y) / 2))
    return s


# ---------------------------------------------------------------------------
# SVG: the same elements drawn as plain SVG
# ---------------------------------------------------------------------------
def _extent(elements):
    xs, ys = [], []
    for e in elements:
        if e["type"] == "arrow":
            xs += [e["x"] + px for px, _ in e["points"]]
            ys += [e["y"] + py for _, py in e["points"]]
        else:
            xs += [e["x"], e["x"] + e["width"]]
            ys += [e["y"], e["y"] + e["height"]]
    return min(xs), min(ys), max(xs), max(ys)


def write_svg(doc: dict, meta: dict, path: Path) -> None:
    els = doc["elements"]
    by_id = {e["id"]: e for e in els}
    x0, y0, x1, y1 = _extent(els)
    margin = 30
    ox, oy = margin - x0, margin - y0
    width, height = math.ceil(x1 - x0 + 2 * margin), math.ceil(y1 - y0 + 2 * margin)
    dash = {"solid": "", "dashed": ' stroke-dasharray="8 6"', "dotted": ' stroke-dasharray="2 5"'}
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{SVG_FONT}">',
        f"<title>{escape(TITLE)}</title>",
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
    ]

    def fill(c):
        return "none" if c == "transparent" else c

    def text_lines(e, bg=False):
        lines = e["text"].split("\n")
        size, lh = e["fontSize"], e["fontSize"] * LINE_HEIGHT
        weight = ' font-weight="bold"' if meta[e["id"]].get("bold") else ""
        anchor, tx = {"left": ("start", e["x"]), "center": ("middle", e["x"] + e["width"] / 2),
                      "right": ("end", e["x"] + e["width"])}[e["textAlign"]]
        parts = []
        if bg:
            parts.append(f'<rect x="{e["x"] + ox - 4:.1f}" y="{e["y"] + oy - 2:.1f}" '
                         f'width="{e["width"] + 8:.1f}" height="{e["height"] + 4:.1f}" fill="#ffffff"/>')
        for i, line in enumerate(lines):
            if not line:
                continue
            base = e["y"] + oy + i * lh + lh / 2 + size * 0.35
            parts.append(f'<text x="{tx + ox:.1f}" y="{base:.1f}" font-size="{size}"{weight} '
                         f'text-anchor="{anchor}" fill="{e["strokeColor"]}">{escape(line)}</text>')
        return parts

    for e in els:
        stroke, sw = fill(e["strokeColor"]), e["strokeWidth"]
        if e["type"] == "rectangle":
            rx = 10 if e["roundness"] else 0
            out.append(f'<rect x="{e["x"] + ox:.1f}" y="{e["y"] + oy:.1f}" width="{e["width"]:.1f}" '
                       f'height="{e["height"]:.1f}" rx="{rx}" fill="{fill(e["backgroundColor"])}" '
                       f'stroke="{stroke}" stroke-width="{sw}"{dash[e["strokeStyle"]]}/>')
        elif e["type"] == "ellipse":
            out.append(f'<ellipse cx="{e["x"] + e["width"] / 2 + ox:.1f}" '
                       f'cy="{e["y"] + e["height"] / 2 + oy:.1f}" rx="{e["width"] / 2:.1f}" '
                       f'ry="{e["height"] / 2:.1f}" fill="{fill(e["backgroundColor"])}" '
                       f'stroke="{stroke}" stroke-width="{sw}"/>')
        elif e["type"] == "arrow":
            pts = [(e["x"] + px + ox, e["y"] + py + oy) for px, py in e["points"]]
            line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            out.append(f'<polyline points="{line}" fill="none" stroke="{stroke}" stroke-width="{sw}"'
                       f'{dash[e["strokeStyle"]]}/>')
            # Arrowhead as a plain triangle (works in every SVG viewer, unlike markers)
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            ang = math.atan2(by - ay, bx - ax)
            wings = [(bx - 12 * math.cos(ang + s), by - 12 * math.sin(ang + s)) for s in (0.45, -0.45)]
            head = " ".join(f"{px:.1f},{py:.1f}" for px, py in [wings[0], (bx, by), wings[1]])
            out.append(f'<polygon points="{head}" fill="{stroke}"/>')
            for ref in e["boundElements"]:
                out += text_lines(by_id[ref["id"]], bg=True)
        elif e["type"] == "text" and meta[e["id"]]["kind"] != "arrow-label":
            out += text_lines(e)
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
REQUIRED = ["id", "type", "x", "y", "width", "height", "angle", "strokeColor",
            "backgroundColor", "fillStyle", "strokeWidth", "strokeStyle", "roughness",
            "opacity", "groupIds", "frameId", "roundness", "seed", "version", "versionNonce",
            "isDeleted", "boundElements", "updated", "link", "locked"]


def _rect(e):
    return (e["x"], e["y"], e["x"] + e["width"], e["y"] + e["height"])


def _ink(e, meta):
    """Where a text element draws. Box names: only the name line, not the blank lines."""
    x0, y0, x1, y1 = _rect(e)
    if meta[e["id"]]["kind"] == "box-name":
        y1 = y0 + e["fontSize"] * LINE_HEIGHT
    if meta[e["id"]].get("bold"):  # the SVG draws it bold, which is wider
        bold_w = max(line_width(line, e["fontSize"], bold=True) for line in e["text"].split("\n"))
        cx = (x0 + x1) / 2
        if e["textAlign"] == "center":
            x0, x1 = cx - bold_w / 2, cx + bold_w / 2
        else:
            x1 = x0 + bold_w
    return (x0, y0, x1, y1)


def _pad(r, p):
    return (r[0] - p, r[1] - p, r[2] + p, r[3] + p)


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _gap(a, b):
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


def _inside(inner, outer, margin=0.0):
    return (inner[0] >= outer[0] + margin and inner[1] >= outer[1] + margin
            and inner[2] <= outer[2] - margin and inner[3] <= outer[3] - margin)


def _union(a, b):
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _orient(a, b, c):
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)


def _on_segment(a, b, c):
    return (min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9
            and min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9)


def _cross(p1, p2, p3, p4):
    d1, d2 = _orient(p3, p4, p1), _orient(p3, p4, p2)
    d3, d4 = _orient(p1, p2, p3), _orient(p1, p2, p4)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    return ((d1 == 0 and _on_segment(p3, p4, p1)) or (d2 == 0 and _on_segment(p3, p4, p2))
            or (d3 == 0 and _on_segment(p1, p2, p3)) or (d4 == 0 and _on_segment(p1, p2, p4)))


def _hits(p, q, r):
    x0, y0, x1, y1 = r
    if any(x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 for pt in (p, q)):
        return True
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return any(_cross(p, q, c[i], c[(i + 1) % 4]) for i in range(4))


def _segments(e):
    pts = [(e["x"] + px, e["y"] + py) for px, py in e["points"]]
    return list(zip(pts, pts[1:]))


def _dist(pt, r):
    return math.hypot(max(r[0] - pt[0], 0, pt[0] - r[2]), max(r[1] - pt[1], 0, pt[1] - r[3]))


def check(doc: dict, meta: dict) -> list[str]:
    errors: list[str] = []
    els = doc["elements"]
    by_id = {e["id"]: e for e in els}
    kind = {i: meta[i]["kind"] for i in by_id}

    # Format
    if (doc.get("type"), doc.get("version")) != ("excalidraw", 2):
        errors.append("top level must be type 'excalidraw', version 2")
    for e in els:
        missing = [f for f in REQUIRED if f not in e]
        if missing:
            errors.append(f"{e['id']}: missing fields {missing}")
        if e["type"] == "text" and e.get("fontFamily") != FONT_FAMILY:
            errors.append(f"{e['id']}: fontFamily should be {FONT_FAMILY}")

    # Bindings and references
    for e in els:
        cid = e.get("containerId")
        if cid:
            if cid not in by_id:
                errors.append(f"{e['id']}: containerId {cid} points to a missing element")
            elif {"type": "text", "id": e["id"]} not in by_id[cid]["boundElements"]:
                errors.append(f"{e['id']}: its container {cid} does not list it")
        for ref in e["boundElements"] or []:
            other = by_id.get(ref["id"])
            if other is None:
                errors.append(f"{e['id']}: boundElements lists missing element {ref['id']}")
            elif ref["type"] == "text" and other.get("containerId") != e["id"]:
                errors.append(f"{e['id']}: bound text {ref['id']} points elsewhere")
            elif ref["type"] == "arrow" and e["id"] not in [
                    (other.get(b) or {}).get("elementId") for b in ("startBinding", "endBinding")]:
                errors.append(f"{e['id']}: arrow {ref['id']} is not bound to it")
        if e["type"] == "arrow" and kind[e["id"]] == "arrow":
            for end in ("startBinding", "endBinding"):
                binding = e.get(end)
                if not binding or binding.get("elementId") not in by_id:
                    errors.append(f"{e['id']}: {end} points to a missing element")
                elif {"type": "arrow", "id": e["id"]} not in by_id[binding["elementId"]]["boundElements"]:
                    errors.append(f"{e['id']}: {binding['elementId']} does not list the arrow")

    # Blocks: a person is its head and body together
    blocks: dict[str, tuple] = {}
    for e in els:
        if kind[e["id"]] in ("component", "key"):
            blocks[e["id"]] = _rect(e)
    for e in els:
        if kind[e["id"]] == "person-head":
            owner = meta[e["id"]]["owner"]
            blocks[owner] = _union(blocks[owner], _rect(e))
    ids = list(blocks)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            g = _gap(blocks[a], blocks[b])
            if g < 0:
                errors.append(f"BOXES OVERLAP: {a} and {b}")
            elif g < MIN_GAP:
                errors.append(f"boxes too close ({g:.0f} px, need {MIN_GAP}): {a} and {b}")

    # Containers inside the system boundary, everything else outside it
    boundary = _rect(by_id["boundary-system"])
    for e in els:
        if kind[e["id"]] != "component":
            continue
        inside = _inside(blocks[e["id"]], boundary, margin=20)
        if (meta[e["id"]]["shape"] == "container") != inside:
            where = "inside" if inside else "outside"
            errors.append(f"{e['id']} is {where} the system boundary")
        if not inside and _overlap(blocks[e["id"]], boundary):
            errors.append(f"{e['id']} straddles the system boundary")

    # Text fits its box (name measured bold, as the SVG draws it)
    texts = [e for e in els if e["type"] == "text"]
    for t in texts:
        if kind[t["id"]] not in ("box-name", "box-details"):
            continue
        box = _rect(by_id[meta[t["id"]]["owner"]])
        bold = kind[t["id"]] == "box-name"
        widest = max(line_width(line, t["fontSize"], bold) for line in t["text"].split("\n"))
        room = box[2] - box[0] - 2 * 12
        if widest * FONT_SAFETY > room:
            errors.append(f"TEXT DOES NOT FIT: {t['id']} needs {widest * FONT_SAFETY:.0f} px, "
                          f"box has {room:.0f} px")
        ink = _ink(t, meta)
        if ink[1] < box[1] + 6 or ink[3] > box[3] - 6:
            errors.append(f"TEXT DOES NOT FIT: {t['id']} runs past the top or bottom of its box")

    # Arrows
    arrows = [e for e in els if e["type"] == "arrow"]
    for e in arrows:
        segs = _segments(e)
        ends = set()
        for pt, end in ((segs[0][0], "startBinding"), (segs[-1][1], "endBinding")):
            b = e.get(end)
            if b and b.get("elementId") in by_id:
                ends.add(b["elementId"])
                d = _dist(pt, _rect(by_id[b["elementId"]]))
                if abs(d - BIND_GAP) > 1:
                    errors.append(f"{e['id']}: {end} end is {d:.1f} px from its box")
        for bid, r in blocks.items():
            if bid in ends or (bid == "key" and kind[e["id"]] == "key-arrow"):
                continue
            if any(_hits(p, q, _pad(r, 4)) for p, q in segs):
                errors.append(f"{e['id']} passes through {bid}")
        for t in texts:
            owner = meta[t["id"]].get("owner")
            if owner == e["id"] or owner in ends or kind[t["id"]] == "key-text" and kind[e["id"]] == "key-arrow":
                continue
            if any(_hits(p, q, _pad(_ink(t, meta), 3)) for p, q in segs):
                errors.append(f"{e['id']} runs through text {t['id']}")
    for i, a in enumerate(arrows):
        for b in arrows[i + 1:]:
            if any(_cross(p, q, u, v) for p, q in _segments(a) for u, v in _segments(b)):
                errors.append(f"ARROWS CROSS: {a['id']} and {b['id']}")

    # Text: no overlaps, no text on someone else's box, nothing straddling the boundary
    for i, a in enumerate(texts):
        ra = _ink(a, meta)
        for b in texts[i + 1:]:
            if _overlap(_pad(ra, 2), _ink(b, meta)):
                errors.append(f"text overlap: {a['id']} and {b['id']}")
        owner = meta[a["id"]].get("owner")
        for bid, r in blocks.items():
            if bid == owner or (bid == "key" and kind[a["id"]] == "key-text"):
                continue
            if _overlap(_pad(ra, 2), r):
                errors.append(f"{a['id']} overlaps box {bid}")
        if kind[a["id"]] not in ("box-name", "box-details", "boundary-label"):
            if _overlap(ra, boundary) and not _inside(ra, boundary):
                errors.append(f"{a['id']} straddles the system boundary line")
    return errors


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> int:
    scene = build()
    doc = {
        "type": "excalidraw", "version": 2, "source": "health-policy-rag",
        "elements": scene.ordered(),
        "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {},
    }
    EXCALIDRAW_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
    with EXCALIDRAW_PATH.open(encoding="utf-8") as f:
        loaded = json.load(f)
    write_svg(loaded, scene.meta, SVG_PATH)

    els = loaded["elements"]
    count = lambda k: sum(1 for e in els if scene.meta[e["id"]]["kind"] == k)  # noqa: E731
    print(f"Wrote {EXCALIDRAW_PATH.name} and {SVG_PATH.name} in {HERE}")
    print(f"  {count('component')} boxes, {count('arrow')} arrows, "
          f"{sum(1 for e in els if e['type'] == 'text')} text elements")
    for status in list(STATUS) + [None]:
        names = [scene.meta[e["id"]]["name"] for e in els
                 if scene.meta[e["id"]]["kind"] == "component"
                 and scene.meta[e["id"]]["status"] == status]
        print(f"  {status or 'no status'}: {', '.join(names)}")

    errors = check(loaded, scene.meta)
    if errors:
        print(f"\nCHECKS FAILED ({len(errors)} problems):")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("\nChecks passed: no overlapping boxes, no crossing arrows, all text fits, "
          "all bindings point to existing elements.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
