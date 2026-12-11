# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Build the health-policy-rag architecture diagram as an Excalidraw file.

Run from the project root:

    uv run documentation/architecture/build_diagram.py

It writes architecture.excalidraw next to this file, then reads the file back
and checks it (valid JSON, references, overlaps, spacing, crossing arrows).
It exits with status 1 if any check fails.

To change the diagram, edit this script and run it again. Do not edit the
.excalidraw file by hand: the next run overwrites it.

How a box label works: Excalidraw allows one bound text per box, so the 20 px
title is the bound text and the 14 px second line is a separate text element
placed under it. The title ends with blank lines that reserve room for the
second line. Excalidraw re-centres bound text when a box changes, and the blank
lines keep the title in the upper half when it does.
"""

from __future__ import annotations

import json
import math
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

OUT_PATH = Path(__file__).with_name("architecture.excalidraw")

# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
INK = "#1e1e1e"
MUTED = "#495057"
GREY_STROKE = "#868e96"
AZURE_BLUE = "#1971c2"
BAND_FILL = "#e7f5ff"   # lane background: Excalidraw's palest blue, distinct from the status colours

STATUS = {
    "built": {"fill": "#b2f2bb", "stroke": INK, "style": "solid",
              "colour": "green", "meaning": "Built and working"},
    "progress": {"fill": "#ffec99", "stroke": INK, "style": "solid",
                 "colour": "amber", "meaning": "Provisioned or in progress"},
    "planned": {"fill": "#e9ecef", "stroke": GREY_STROKE, "style": "dashed",
                "colour": "grey", "meaning": "Planned"},
}

FONT_FAMILY = 6          # Nunito, Excalidraw's clean "Normal" font (1 is the hand-drawn Virgil)
TITLE_SIZE = 20          # box titles
SUB_SIZE = 14            # second line inside a box
ARROW_LABEL_SIZE = 16
LANE_LABEL_SIZE = 24
LINE_HEIGHT = 1.25
BIND_GAP = 8             # gap between an arrow end and its box (same as the binding gap)
MIN_GAP = 60             # minimum space between two boxes
ROW_GAP = 80             # horizontal space between boxes in a row
FAN_GAP = 110            # wider space around the chunk files so fan arrows are not steep
BOX_H = 96               # height of a box with a title and one subtitle line
MIN_BOX_W = 240
UPDATED = 1765411200000  # fixed timestamp, so re-running gives an identical file


# ---------------------------------------------------------------------------
# Text measuring (rough, and on the wide side on purpose)
# ---------------------------------------------------------------------------
def line_width(line: str, size: float) -> float:
    """Estimate the width of one line of text (generous for Nunito, so boxes leave room)."""
    total = 0.0
    for ch in line:
        if ch == " ":
            f = 0.35
        elif ch in "il.,:;'|!":
            f = 0.32
        elif ch in "mwMW@%—":
            f = 0.85
        elif ch.isupper():
            f = 0.68
        elif ch.isdigit():
            f = 0.6
        elif ch.isalpha():
            f = 0.58
        else:
            f = 0.5
        total += f * size
    return total


def text_size(text: str, size: float) -> tuple[float, float]:
    lines = text.split("\n")
    width = max(line_width(line, size) for line in lines)
    return round(width, 2), round(len(lines) * size * LINE_HEIGHT, 2)


def box_width(title: str, sub: str = "") -> int:
    widest = max([line_width(title, TITLE_SIZE)]
                 + [line_width(line, SUB_SIZE) for line in sub.split("\n") if line])
    return max(MIN_BOX_W, math.ceil((widest + 40) / 10) * 10)


def box_height(sub: str = "") -> float:
    return max(BOX_H, _title_block_height(sub) + 46)


def _blank_lines(sub: str) -> int:
    """Blank lines added under a title to make room for its subtitle."""
    n = len(sub.split("\n")) if sub else 0
    if n == 0:
        return 0
    return math.ceil((n * SUB_SIZE * LINE_HEIGHT + 4) / (TITLE_SIZE * LINE_HEIGHT))


def _title_block_height(sub: str) -> float:
    return (1 + _blank_lines(sub)) * TITLE_SIZE * LINE_HEIGHT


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


# Points where an arrow meets a box, BIND_GAP away from the edge.
def top(r: Rect, dx: float = 0) -> tuple[float, float]:
    return (r.cx + dx, r.y - BIND_GAP)


def bottom(r: Rect, dx: float = 0) -> tuple[float, float]:
    return (r.cx + dx, r.bottom + BIND_GAP)


def left(r: Rect, dy: float = 0) -> tuple[float, float]:
    return (r.x - BIND_GAP, r.cy + dy)


def right(r: Rect, dy: float = 0) -> tuple[float, float]:
    return (r.right + BIND_GAP, r.cy + dy)


def point_at_y(p, q, y):
    """Point on the line p→q at height y."""
    t = (y - p[1]) / (q[1] - p[1])
    return (p[0] + t * (q[0] - p[0]), y)


def place_label(points, at=None):
    """Return (points, label_centre) so the arrow label lands at `at`.

    Excalidraw draws an arrow label at the arrow's middle point (odd number of
    points) or at the middle of its middle segment (even number). To put a label
    somewhere else, add points on the line itself (they do not change its shape)
    until `at` is the middle point.
    """
    pts = [tuple(map(float, p)) for p in points]
    if at is None:
        if len(pts) == 2:
            return pts, ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
        lengths = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        half = sum(lengths) / 2
        for i, seg in enumerate(lengths):
            if half <= seg:
                t = half / seg
                at = (pts[i][0] + t * (pts[i + 1][0] - pts[i][0]),
                      pts[i][1] + t * (pts[i + 1][1] - pts[i][1]))
                break
            half -= seg
    at = (float(at[0]), float(at[1]))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        on_line = abs(math.dist(a, at) + math.dist(at, b) - math.dist(a, b)) < 0.5
        if on_line:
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
# Scene: builds Excalidraw elements and remembers what each one is for checks
# ---------------------------------------------------------------------------
class Scene:
    def __init__(self) -> None:
        self.elements: list[dict] = []
        self.by_id: dict[str, dict] = {}
        self.meta: dict[str, dict] = {}  # id -> kind and extra facts; used by the checks only

    # -- low level ----------------------------------------------------------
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
            "id": element_id,
            "type": element_type,
            "x": round(x, 2),
            "y": round(y, 2),
            "width": round(w, 2),
            "height": round(h, 2),
            "angle": 0,
            "strokeColor": stroke,
            "backgroundColor": bg,
            "fillStyle": "solid",
            "strokeWidth": width,
            "strokeStyle": style,
            "roughness": 1,
            "opacity": 100,
            "groupIds": [],
            "frameId": None,
            "roundness": roundness,
            "seed": _seed(element_id),
            "version": 1,
            "versionNonce": _seed(element_id, "nonce"),
            "isDeleted": False,
            "boundElements": [],
            "updated": UPDATED,
            "link": None,
            "locked": False,
        }

    def ordered(self) -> list[dict]:
        """Elements in drawing order: lane bands, boundaries, boxes and text, arrows."""
        return sorted(self.elements, key=lambda e: self.meta[e["id"]]["layer"])

    # -- building blocks ----------------------------------------------------
    def text(self, element_id, text, x, y, size, *, color=INK, align="left", valign="top",
             container=None, kind="text", layer=2, **meta) -> dict:
        w, h = text_size(text, size)
        el = self._base(element_id, "text", x, y, w, h, stroke=color, width=1)
        el.update({
            "text": text,
            "originalText": text,
            "fontSize": size,
            "fontFamily": FONT_FAMILY,
            "textAlign": align,
            "verticalAlign": valign,
            "containerId": container,
            "lineHeight": LINE_HEIGHT,
            "autoResize": True,
        })
        return self._add(el, kind=kind, layer=layer, **meta)

    def box(self, key, title, sub, status, *, x=None, cx=None, y=None, cy=None, w=None,
            boundary=None) -> Rect:
        """A component: rounded rectangle, bound title (20 px), optional second line (14 px)."""
        st = STATUS[status]
        w = w or box_width(title, sub)
        h = box_height(sub)
        x = x if x is not None else cx - w / 2
        y = y if y is not None else cy - h / 2
        box_id = f"box-{key}"
        r = Rect(box_id, x, y, w, h)
        el = self._base(box_id, "rectangle", x, y, w, h, stroke=st["stroke"], bg=st["fill"],
                        style=st["style"], roundness={"type": 3})
        self._add(el, kind="component", status=status, title=title, boundary=boundary)

        blank = _blank_lines(sub)
        block_h = _title_block_height(sub)
        title_w = line_width(title, TITLE_SIZE)
        title_id = f"title-{key}"
        self.text(title_id, title + "\n" * blank, r.cx - title_w / 2, r.cy - block_h / 2,
                  TITLE_SIZE, align="center", valign="middle", container=box_id,
                  kind="box-title", owner=box_id)
        el["boundElements"].append({"type": "text", "id": title_id})

        if sub:
            sw, sh = text_size(sub, SUB_SIZE)
            title_line_h = TITLE_SIZE * LINE_HEIGHT
            sub_y = r.cy - block_h / 2 + title_line_h + (blank * title_line_h - sh) / 2
            self.text(f"sub-{key}", sub, r.cx - sw / 2, sub_y, SUB_SIZE, color=MUTED,
                      align="center", kind="box-sub", owner=box_id)
        return r

    def boundary(self, key, label, x, y, w, h, *, color, width, label_size,
                 label_align="left", inset=20) -> Rect:
        """A large unfilled rectangle with its name in a top corner."""
        el = self._base(f"boundary-{key}", "rectangle", x, y, w, h, stroke=color, width=width)
        self._add(el, kind="boundary", layer=1, key=key)
        lw, _ = text_size(label, label_size)
        lx = x + inset if label_align == "left" else x + w - inset - lw
        self.text(f"boundary-label-{key}", label, lx, y + 14, label_size, color=color,
                  align=label_align, kind="boundary-label")
        return Rect(el["id"], x, y, w, h)

    def band(self, key, label, x, y, w, h) -> Rect:
        """A lane: light background with its name in the top-left corner."""
        el = self._base(f"lane-{key}", "rectangle", x, y, w, h, stroke="transparent",
                        bg=BAND_FILL, width=1)
        self._add(el, kind="band", layer=0)
        self.text(f"lane-label-{key}", label, x + 24, y + 16, LANE_LABEL_SIZE, color=MUTED,
                  kind="lane-label")
        return Rect(el["id"], x, y, w, h)

    def arrow(self, key, src: Rect, dst: Rect, path, *, label=None, label_at=None,
              style="solid", color=INK) -> None:
        """An arrow bound to two boxes. `path` is absolute points, start to end."""
        pts = [tuple(map(float, p)) for p in path]
        centre = None
        if label is not None:
            pts, centre = place_label(pts, label_at)
        x0, y0 = pts[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        arrow_id = f"arrow-{key}"
        el = self._base(arrow_id, "arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys),
                        stroke=color, style=style)
        el.update({
            "points": rel,
            "lastCommittedPoint": None,
            "startArrowhead": None,
            "endArrowhead": "arrow",
            "startBinding": {"elementId": src.id, "focus": 0, "gap": BIND_GAP},
            "endBinding": {"elementId": dst.id, "focus": 0, "gap": BIND_GAP},
            "elbowed": False,
        })
        self._add(el, kind="arrow", layer=3, src=src.id, dst=dst.id)
        self.by_id[src.id]["boundElements"].append({"type": "arrow", "id": arrow_id})
        self.by_id[dst.id]["boundElements"].append({"type": "arrow", "id": arrow_id})
        if label is not None:
            lw, lh = text_size(label, ARROW_LABEL_SIZE)
            label_id = f"arrow-label-{key}"
            self.text(label_id, label, centre[0] - lw / 2, centre[1] - lh / 2, ARROW_LABEL_SIZE,
                      align="center", valign="middle", container=arrow_id, kind="arrow-label",
                      layer=3, owner=arrow_id)
            el["boundElements"].append({"type": "text", "id": label_id})

    def legend(self, right_edge, y) -> Rect:
        rows = list(STATUS.values())
        pad, swatch_w, swatch_h, row_h = 20, 44, 26, 40
        text_w = max(line_width(r["meaning"], 16) for r in rows)
        w = pad + swatch_w + 14 + text_w + pad
        h = pad + 25 + 12 + row_h * len(rows) + pad - (row_h - swatch_h)
        x = right_edge - w
        frame = self._base("legend", "rectangle", x, y, w, h, width=1, roundness={"type": 3})
        self._add(frame, kind="legend")
        self.text("legend-title", "Legend", x + pad, y + pad, 20, kind="legend-text")
        for i, (status, r) in enumerate(STATUS.items()):
            ry = y + pad + 25 + 12 + i * row_h
            sw = self._base(f"legend-swatch-{status}", "rectangle", x + pad, ry, swatch_w,
                            swatch_h, stroke=r["stroke"], bg=r["fill"], style=r["style"],
                            roundness={"type": 3})
            self._add(sw, kind="swatch")
            self.text(f"legend-text-{status}", r["meaning"], x + pad + swatch_w + 14,
                      ry + (swatch_h - 20) / 2, 16, kind="legend-text")
        return Rect("legend", x, y, w, h)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
TOP_ROW = [  # key, title, subtitle (all built)
    ("sources", "sources.csv", "14 policy pages, 3 domains"),
    ("download", "download.py", "finds PDF link, downloads"),
    ("raw", "data/raw/", "14 PDFs, 188 pages"),
    ("extract", "extract.py", "clean text per page"),
    ("pages", "pages.jsonl", "+ text/*.txt for review"),
    ("chunk", "chunk.py", "3 strategies"),
]
CHUNK_FILES = [  # stacked top to bottom (all built)
    ("chunks-fixed", "chunks_fixed.jsonl", "503 chunks"),
    ("chunks-recursive", "chunks_recursive.jsonl", "588 chunks"),
    ("chunks-heading", "chunks_heading.jsonl", "645 chunks"),
]
ANSWER_CHAIN = [  # left of the Retriever (all planned)
    ("user", "User", "SA Health staff question"),
    ("ui", "Streamlit UI", ""),
    ("api", "FastAPI", "auth"),
    ("guard", "Input guardrails", "PII redaction, injection check"),
]


def build() -> Scene:
    s = Scene()
    b: dict[str, Rect] = {}

    s.text("diagram-title", "health-policy-rag: architecture", 40, 30, 36, kind="heading")
    s.text("diagram-subtitle", "Unofficial RAG assistant over public SA Health policies",
           40, 84, 20, color=MUTED, kind="heading")

    # ---- Prepare lane: sahealth above the local machine --------------------
    prep_y = 140
    sah_y = 200
    local_x = 70
    local_y = sah_y + BOX_H + MIN_GAP
    stack_top = local_y + 60                      # leaves room for the boundary name
    stack_h = 3 * BOX_H + 2 * MIN_GAP
    top_cy = stack_top + stack_h / 2              # centre line of the top row

    x = local_x + 40
    for key, title, sub in TOP_ROW:
        b[key] = s.box(key, title, sub, "built", x=x, cy=top_cy, boundary="local")
        x = b[key].right + ROW_GAP
    x += FAN_GAP - ROW_GAP
    stack_w = max(box_width(t, sub) for _, t, sub in CHUNK_FILES)
    for i, (key, title, sub) in enumerate(CHUNK_FILES):
        b[key] = s.box(key, title, sub, "built", x=x, y=stack_top + i * (BOX_H + MIN_GAP),
                       w=stack_w, boundary="local")
    x += stack_w + FAN_GAP
    b["index"] = s.box("index", "index.py", "embed + upload chunks", "planned", x=x, cy=top_cy,
                       boundary="local")
    idx = b["index"]

    b["sahealth"] = s.box("sahealth", "sahealth.sa.gov.au", "14 public policies, CC BY 4.0",
                          "built", cx=b["download"].cx, y=sah_y)

    # .env sits under the chunk files; its arrow goes straight up into index.py.
    env_arrow_x = idx.x + 40
    upload_x = idx.x + 205
    env_sub = "endpoints + API keys (gitignored)"
    env_w = box_width(".env", env_sub)
    b["env"] = s.box("env", ".env", env_sub, "built", x=upload_x - MIN_GAP - env_w,
                     y=stack_top + stack_h + MIN_GAP, boundary="local")
    assert b["env"].x + 20 <= env_arrow_x <= b["env"].right - 20

    local = s.boundary("local", "Local machine (WSL Ubuntu)", local_x, local_y,
                       idx.right + 40 - local_x, b["env"].bottom + 40 - local_y,
                       color=MUTED, width=2, label_size=20)
    prep = s.band("prepare", "Prepare (run once)", 40, prep_y, local.right + 30 - 40,
                  local.bottom + 30 - prep_y)

    # ---- Azure: below the prepare lane, under index.py ---------------------
    az_y = prep.bottom + 60
    sub_y = az_y + 80
    az_row_y = sub_y + 92
    b["search-index"] = s.box("search-index", "Index: policy-chunks", "1 index, strategy field",
                              "planned", x=upload_x - 40, y=az_row_y, boundary="search")
    sidx = b["search-index"]
    search = s.boundary("search", "Azure AI Search:\nhealth-policy-rag-search\n(Free)",
                        sidx.x - 25, sub_y, sidx.w + 50, az_row_y + BOX_H + 30 - sub_y,
                        color=AZURE_BLUE, width=1, label_size=16, label_align="right", inset=15)
    foundry_x = search.right + 60
    b["emb"] = s.box("emb", "text-embedding-3-small", "Global Standard, 150k TPM", "progress",
                     x=foundry_x + 30, y=az_row_y, boundary="foundry")
    emb = b["emb"]
    b["gpt"] = s.box("gpt", "gpt-4.1-mini", "Global Standard, 100k TPM", "progress",
                     x=emb.right + 80, y=az_row_y, w=emb.w, boundary="foundry")
    gpt = b["gpt"]
    foundry = s.boundary("foundry", "Microsoft Foundry: health-policy-rag", foundry_x, sub_y,
                         gpt.right + 30 - foundry_x, search.h, color=AZURE_BLUE, width=1,
                         label_size=16, label_align="right", inset=15)
    azure = s.boundary("azure", "Azure — rg-tangpiseth123-5405\n(Australia East)",
                       search.x - 40, az_y, foundry.right + 40 - (search.x - 40),
                       search.bottom + 30 - az_y, color=AZURE_BLUE, width=2, label_size=20,
                       label_align="right")

    # ---- Answer lane --------------------------------------------------------
    ans_y = azure.bottom + 60
    row_y = ans_y + 60
    b["retriever"] = s.box("retriever", "Retriever", "hybrid: keyword + vector", "planned",
                           cx=sidx.cx, y=row_y)
    b["answer"] = s.box("answer", "Answer builder", "prompt + citations", "planned",
                        cx=gpt.cx, y=row_y)
    ret, ans = b["retriever"], b["answer"]
    widths = [box_width(t, sub) for _, t, sub in ANSWER_CHAIN]
    gap = (ret.x - local_x - sum(widths)) / len(ANSWER_CHAIN)
    x = local_x
    for (key, title, sub), w in zip(ANSWER_CHAIN, widths):
        b[key] = s.box(key, title, sub, "planned", x=x, y=row_y, w=w)
        x += w + gap
    loop_x = ans.right + 60                        # return arrow runs down this line
    diagram_right = max(azure.right, loop_x + 40)
    ans_band = s.band("answer", "Answer (every question)", 40, ans_y, diagram_right - 40,
                      row_y + BOX_H + 40 - ans_y)

    # ---- Evaluation lane: inside the loop the return arrow draws ------------
    ev_y = ans_band.bottom + 60
    ev_sub = "recall@5 per strategy,\nfull-doc baseline,\nLLM-as-judge"
    ev_cy = ev_y + 60 + box_height(ev_sub) / 2
    b["evaluation"] = s.box("evaluation", "Evaluation", ev_sub, "planned", cx=ret.cx, cy=ev_cy)
    b["mlflow"] = s.box("mlflow", "MLflow tracing", "quality, cost, latency", "planned",
                        cx=ans.cx, cy=ev_cy)
    ev, mlf = b["evaluation"], b["mlflow"]
    b["report"] = s.box("report", "R + Quarto report", "bootstrap CIs", "planned",
                        cx=(ev.right + mlf.x) / 2, cy=ev_cy)
    q_sub = "20 drafted, target 50"
    b["questions"] = s.box("questions", "questions.jsonl", q_sub, "progress",
                           x=ev.x - ROW_GAP - box_width("questions.jsonl", q_sub), cy=ev_cy)
    ev_band = s.band("eval", "Evaluation and monitoring", b["questions"].x - 40, ev_y,
                     mlf.right + 30 - (b["questions"].x - 40), ev.bottom + 40 - ev_y)
    loop_y = ev_band.bottom + 40

    # ---- Later, legend -------------------------------------------------------
    later_sub = "agent + MCP server, Docker,\nGitHub Actions, Key Vault"
    b["later"] = s.box("later", "Later", later_sub, "planned",
                       x=diagram_right - box_width("Later", later_sub), y=loop_y + 60)
    s.legend(diagram_right, 30)

    # ---- Arrows: prepare -----------------------------------------------------
    s.arrow("sahealth-download", b["sahealth"], b["download"],
            [bottom(b["sahealth"]), top(b["download"])], label="HTTPS")
    chain = ["sources", "download", "raw", "extract", "pages", "chunk"]
    for a, c in zip(chain, chain[1:]):
        s.arrow(f"{a}-{c}", b[a], b[c], [right(b[a]), left(b[c])])
    for (key, _, _), dy in zip(CHUNK_FILES, (-25, 0, 25)):
        s.arrow(f"chunk-{key}", b["chunk"], b[key], [right(b["chunk"], dy), left(b[key])])
        s.arrow(f"{key}-index", b[key], idx, [right(b[key]), left(idx, dy)])

    s.arrow("env-index", b["env"], idx,
            [(env_arrow_x, b["env"].y - BIND_GAP), (env_arrow_x, idx.bottom + BIND_GAP)],
            style="dotted", color=MUTED)
    s.arrow("env-api", b["env"], b["api"],
            [(b["env"].x + 50, b["env"].bottom + BIND_GAP), top(b["api"])],
            style="dotted", color=MUTED)

    s.arrow("index-search", idx, sidx,
            [(upload_x, idx.bottom + BIND_GAP), (upload_x, sidx.y - BIND_GAP)],
            label="upload", label_at=(upload_x, (prep.bottom + azure.y) / 2))
    outer_x, inner_x = emb.cx + 30, emb.cx - 30
    label_x = (idx.right + inner_x) / 2
    s.arrow("index-emb", idx, emb,
            [right(idx, -25), (outer_x, top_cy - 25), (outer_x, emb.y - BIND_GAP)],
            label="chunk text", label_at=(label_x, top_cy - 25))
    s.arrow("emb-index", emb, idx,
            [(inner_x, emb.y - BIND_GAP), (inner_x, top_cy + 25), right(idx, 25)],
            label="embeddings", label_at=(label_x, top_cy + 25))

    # ---- Arrows: answer --------------------------------------------------------
    names = [k for k, _, _ in ANSWER_CHAIN] + ["retriever"]
    for a, c in zip(names, names[1:]):
        s.arrow(f"{a}-{c}", b[a], b[c], [right(b[a]), left(b[c])])
    s.arrow("retriever-answer", ret, ans, [right(ret, 10), left(ans, 10)])

    gap_mid = (azure.bottom + ans_band.y) / 2       # labels line up between Azure and the lane
    s.arrow("retriever-search", ret, sidx, [top(ret, -80), bottom(sidx, -80)],
            label="hybrid search\n+ filters", label_at=(ret.cx - 80, gap_mid))
    s.arrow("search-retriever", sidx, ret, [bottom(sidx, 80), top(ret, 80)],
            label="top 5 chunks", label_at=(ret.cx + 80, gap_mid))
    q_start, q_end = right(ret, -30), bottom(emb, -60)
    s.arrow("retriever-emb", ret, emb, [q_start, q_end],
            label="question", label_at=point_at_y(q_start, q_end, gap_mid))
    s.arrow("answer-gpt", ans, gpt, [top(ans, -70), bottom(gpt, -70)],
            label="chunks + question", label_at=(ans.cx - 70, gap_mid))
    s.arrow("gpt-answer", gpt, ans, [bottom(gpt, 70), top(ans, 70)],
            label="answer", label_at=(ans.cx + 70, gap_mid))

    user = b["user"]
    s.arrow("answer-user", ans, user,
            [right(ans), (loop_x, ans.cy), (loop_x, loop_y), (user.cx, loop_y), bottom(user)],
            label="answer + citations or refusal",
            label_at=((user.cx + ev_band.x) / 2, loop_y))

    # ---- Arrows: evaluation and monitoring ----------------------------------
    ev_gap_mid = (ans_band.bottom + ev_band.y) / 2
    s.arrow("questions-evaluation", b["questions"], ev, [right(b["questions"]), left(ev)])
    s.arrow("evaluation-report", ev, b["report"], [right(ev), left(b["report"])])
    s.arrow("evaluation-retriever", ev, ret, [top(ev), bottom(ret)], style="dashed",
            label="measures", label_at=(ret.cx, ev_gap_mid))
    s.arrow("answer-mlflow", ans, mlf, [bottom(ans), top(mlf)], style="dashed",
            label="logs", label_at=(ans.cx, ev_gap_mid))
    return s


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
REQUIRED = ["id", "type", "x", "y", "width", "height", "angle", "strokeColor",
            "backgroundColor", "fillStyle", "strokeWidth", "strokeStyle", "roughness",
            "opacity", "groupIds", "frameId", "roundness", "seed", "version", "versionNonce",
            "isDeleted", "boundElements", "updated", "link", "locked"]
FIXED = {"angle": 0, "fillStyle": "solid", "roughness": 1, "opacity": 100, "groupIds": [],
         "frameId": None, "version": 1, "isDeleted": False, "link": None, "locked": False}
TEXT_REQUIRED = {"fontFamily": FONT_FAMILY, "lineHeight": 1.25}
EXPECTED_BOUNDARIES = {None: set(), "local": {"local"}, "search": {"azure", "search"},
                       "foundry": {"azure", "foundry"}}


def _rect(e) -> tuple[float, float, float, float]:
    return (e["x"], e["y"], e["x"] + e["width"], e["y"] + e["height"])


def _ink_rect(e, meta) -> tuple[float, float, float, float]:
    """Where a text element actually draws. Box titles: only the title line, not the blank lines."""
    x0, y0, x1, y1 = _rect(e)
    if meta[e["id"]]["kind"] == "box-title":
        y1 = y0 + e["fontSize"] * LINE_HEIGHT
    return (x0, y0, x1, y1)


def _pad(r, p):
    return (r[0] - p, r[1] - p, r[2] + p, r[3] + p)


def _overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _gap(a, b) -> float:
    """Distance between two rectangles along the axis where they are furthest apart."""
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


def _inside(inner, outer, margin=0.0) -> bool:
    return (inner[0] >= outer[0] + margin and inner[1] >= outer[1] + margin
            and inner[2] <= outer[2] - margin and inner[3] <= outer[3] - margin)


def _orient(a, b, c) -> int:
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)


def _on_segment(a, b, c) -> bool:
    return (min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9
            and min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9)


def _segments_cross(p1, p2, p3, p4) -> bool:
    d1, d2 = _orient(p3, p4, p1), _orient(p3, p4, p2)
    d3, d4 = _orient(p1, p2, p3), _orient(p1, p2, p4)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    return ((d1 == 0 and _on_segment(p3, p4, p1)) or (d2 == 0 and _on_segment(p3, p4, p2))
            or (d3 == 0 and _on_segment(p1, p2, p3)) or (d4 == 0 and _on_segment(p1, p2, p4)))


def _segment_hits_rect(p, q, r) -> bool:
    x0, y0, x1, y1 = r
    if any(x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 for pt in (p, q)):
        return True
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return any(_segments_cross(p, q, corners[i], corners[(i + 1) % 4]) for i in range(4))


def _dist_to_rect(pt, r) -> float:
    dx = max(r[0] - pt[0], 0, pt[0] - r[2])
    dy = max(r[1] - pt[1], 0, pt[1] - r[3])
    return math.hypot(dx, dy)


def _arrow_segments(e):
    pts = [(e["x"] + px, e["y"] + py) for px, py in e["points"]]
    return list(zip(pts, pts[1:]))


def check(doc: dict, meta: dict) -> list[str]:
    errors: list[str] = []
    els = doc["elements"]
    by_id = {e["id"]: e for e in els}
    kind = {i: meta[i]["kind"] for i in by_id}

    # Top level and element fields
    if (doc.get("type"), doc.get("version"), doc.get("source")) != ("excalidraw", 2, "health-policy-rag"):
        errors.append("top-level type/version/source are wrong")
    if doc.get("appState") != {"viewBackgroundColor": "#ffffff", "gridSize": None} or doc.get("files") != {}:
        errors.append("appState or files are wrong")
    if len(by_id) != len(els):
        errors.append("duplicate element ids")
    for e in els:
        missing = [f for f in REQUIRED if f not in e]
        if missing:
            errors.append(f"{e['id']}: missing fields {missing}")
        for f, v in FIXED.items():
            if e.get(f) != v:
                errors.append(f"{e['id']}: {f} should be {v!r}")
        if e["type"] == "text":
            for f in ("text", "originalText", "fontSize", "textAlign", "verticalAlign", "containerId"):
                if f not in e:
                    errors.append(f"{e['id']}: missing {f}")
            for f, v in TEXT_REQUIRED.items():
                if e.get(f) != v:
                    errors.append(f"{e['id']}: {f} should be {v!r}")
            if e.get("containerId") and (e["textAlign"], e["verticalAlign"]) != ("center", "middle"):
                errors.append(f"{e['id']}: bound text must be centre/middle")
        if kind[e["id"]] == "component" and e["roundness"] != {"type": 3}:
            errors.append(f"{e['id']}: component must have rounded corners")

    # References
    for e in els:
        cid = e.get("containerId")
        if cid:
            if cid not in by_id:
                errors.append(f"{e['id']}: containerId {cid} does not exist")
            elif {"type": "text", "id": e["id"]} not in by_id[cid]["boundElements"]:
                errors.append(f"{e['id']}: container {cid} does not list it")
        for ref in e["boundElements"] or []:
            other = by_id.get(ref["id"])
            if other is None:
                errors.append(f"{e['id']}: boundElements id {ref['id']} does not exist")
            elif ref["type"] == "text" and other.get("containerId") != e["id"]:
                errors.append(f"{e['id']}: bound text {ref['id']} points elsewhere")
            elif ref["type"] == "arrow" and e["id"] not in (
                    other["startBinding"]["elementId"], other["endBinding"]["elementId"]):
                errors.append(f"{e['id']}: arrow {ref['id']} is not bound to it")
        if e["type"] == "arrow":
            for end in ("startBinding", "endBinding"):
                bid = e[end]["elementId"]
                if bid not in by_id:
                    errors.append(f"{e['id']}: {end} {bid} does not exist")
                elif {"type": "arrow", "id": e["id"]} not in by_id[bid]["boundElements"]:
                    errors.append(f"{e['id']}: {bid} does not list the arrow")
                if e[end] != {"elementId": bid, "focus": 0, "gap": BIND_GAP}:
                    errors.append(f"{e['id']}: {end} must be focus 0, gap {BIND_GAP}")

    components = [e for e in els if kind[e["id"]] == "component"]
    blocks = components + [by_id["legend"]]
    boundaries = [e for e in els if kind[e["id"]] == "boundary"]
    areas = boundaries + [e for e in els if kind[e["id"]] == "band"]
    arrows = [e for e in els if e["type"] == "arrow"]
    texts = [e for e in els if e["type"] == "text"]

    # Boxes: no overlap, at least MIN_GAP apart
    for i, a in enumerate(blocks):
        for c in blocks[i + 1:]:
            g = _gap(_rect(a), _rect(c))
            if g < 0:
                errors.append(f"OVERLAP: {a['id']} and {c['id']}")
            elif g < MIN_GAP:
                errors.append(f"too close ({g:.0f} px): {a['id']} and {c['id']}")

    # Boxes and text sit fully inside or fully outside every boundary and lane
    for e in blocks + texts:
        if kind[e["id"]] == "boundary-label" or (e.get("containerId") or "").startswith("box-"):
            continue
        r = _ink_rect(e, meta) if e["type"] == "text" else _rect(e)
        for area in areas:
            ar = _rect(area)
            if _overlap(r, ar) and not _inside(r, ar):
                errors.append(f"{e['id']} straddles the edge of {area['id']}")
    for e in components:
        r = _rect(e)
        inside = {bd["id"].removeprefix("boundary-") for bd in boundaries if _inside(r, _rect(bd))}
        want = EXPECTED_BOUNDARIES[meta[e["id"]]["boundary"]]
        if inside != want:
            errors.append(f"{e['id']} is inside {sorted(inside)}, expected {sorted(want)}")
        for bd in boundaries:
            if _inside(r, _rect(bd)) and not _inside(r, _rect(bd), margin=20):
                errors.append(f"{e['id']} is closer than 20 px to the edge of {bd['id']}")

    # Arrows: start and end next to their boxes, no crossings, nothing in the way
    for e in arrows:
        segs = _arrow_segments(e)
        start, end = segs[0][0], segs[-1][1]
        for pt, end_name in ((start, "startBinding"), (end, "endBinding")):
            target = by_id.get(e[end_name]["elementId"])
            if target is None:
                continue  # already reported above
            d = _dist_to_rect(pt, _rect(target))
            if abs(d - BIND_GAP) > 1:
                errors.append(f"{e['id']}: {end_name} point is {d:.1f} px from its box")
        ends = {e["startBinding"]["elementId"], e["endBinding"]["elementId"]}
        for blk in blocks:
            if blk["id"] in ends:
                continue
            if any(_segment_hits_rect(p, q, _pad(_rect(blk), 4)) for p, q in segs):
                errors.append(f"{e['id']} passes through {blk['id']}")
        for t in texts:
            if meta[t["id"]].get("owner") == e["id"]:
                continue
            if meta[t["id"]].get("owner") in ends:
                continue  # text inside the arrow's own end boxes is covered by the box check
            if any(_segment_hits_rect(p, q, _pad(_ink_rect(t, meta), 3)) for p, q in segs):
                errors.append(f"{e['id']} runs through text {t['id']}")
    for i, a in enumerate(arrows):
        for c in arrows[i + 1:]:
            if any(_segments_cross(p, q, u, v)
                   for p, q in _arrow_segments(a) for u, v in _arrow_segments(c)):
                errors.append(f"CROSSING ARROWS: {a['id']} and {c['id']}")

    # Text: no overlaps with other text or with boxes it does not belong to
    for i, a in enumerate(texts):
        ra = _ink_rect(a, meta)
        for c in texts[i + 1:]:
            if _overlap(_pad(ra, 2), _ink_rect(c, meta)):
                errors.append(f"text overlap: {a['id']} and {c['id']}")
        owner = meta[a["id"]].get("owner")
        for blk in blocks:
            if blk["id"] == owner or (blk["id"] == "legend" and kind[a["id"]] == "legend-text"):
                continue
            if _overlap(_pad(ra, 2), _rect(blk)):
                errors.append(f"{a['id']} overlaps box {blk['id']}")
        if kind[a["id"]] in ("box-title", "box-sub"):
            box = _rect(by_id[owner])
            if not _inside(ra, box, margin=8):
                errors.append(f"{a['id']} does not fit inside {owner}")
    return errors


# ---------------------------------------------------------------------------
# Summary and entry point
# ---------------------------------------------------------------------------
def summarize(doc: dict, meta: dict) -> None:
    els = doc["elements"]
    count = lambda k: sum(1 for e in els if meta[e["id"]]["kind"] == k)  # noqa: E731
    texts = [e for e in els if e["type"] == "text"]
    print(f"Elements: {len(els)}")
    print(f"  component boxes:  {count('component')}")
    print(f"  boundaries:       {count('boundary')}  (+ {count('band')} lane bands, "
          f"1 legend box with {count('swatch')} swatches)")
    print(f"  arrows:           {sum(1 for e in els if e['type'] == 'arrow')}")
    print(f"  text elements:    {len(texts)}  ({count('box-title')} box titles, "
          f"{count('box-sub')} box second lines, {count('arrow-label')} arrow labels, "
          f"{len(texts) - count('box-title') - count('box-sub') - count('arrow-label')} other)")
    print("Components by status colour:")
    for status, st in STATUS.items():
        names = [meta[e["id"]]["title"] for e in els
                 if meta[e["id"]]["kind"] == "component" and meta[e["id"]]["status"] == status]
        print(f"  {st['colour']:<5} {st['fill']}  {st['meaning']} ({len(names)}):")
        for n in names:
            print(f"      - {n}")


def main() -> int:
    scene = build()
    doc = {
        "type": "excalidraw",
        "version": 2,
        "source": "health-policy-rag",
        "elements": scene.ordered(),
        "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
        "files": {},
    }
    OUT_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    with OUT_PATH.open(encoding="utf-8") as f:
        loaded = json.load(f)  # check 1: the file parses
    print(f"Wrote {OUT_PATH} (json.load OK)")
    summarize(loaded, scene.meta)
    errors = check(loaded, scene.meta)
    if errors:
        print(f"\nCHECKS FAILED ({len(errors)}):")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("\nAll checks passed: references resolve, no overlapping boxes, boxes at least "
          f"{MIN_GAP} px apart, no crossing arrows, no arrow or label through a box or text.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
