#!/usr/bin/env python3
"""user_flow: draw a user flow from one JSON file, check it, and draw each test scenario's path.

Commands:
  draw    <flow.json> --out DIR [--no-screens]            full flow  -> flow.drawio + flow.png
  paths   <flow.json> --out DIR [--only ID,...] [--no-screens]   one <ID>.drawio + <ID>.png per scenario
  check   <flow.json>                                      errors (exit 1) and scenario coverage
  screens <flow.json>                                      markdown table of every screen and dialog

Python 3.10+, standard library only. PNG export needs the draw.io desktop app (CLI, -x mode).
"""
from __future__ import annotations

import argparse
import base64
import heapq
import html
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
from bisect import bisect_left
from xml.sax.saxutils import escape

NODE_TYPES = {"start", "screen", "dialog", "loading", "decision", "merge", "backend", "component",
              "step", "note", "end_ok", "end_bad"}
SCREEN_TYPES = {"screen", "dialog", "loading"}
END_TYPES = {"end_ok", "end_bad"}
EDGE_KINDS = {"normal", "ok", "fail", "special", "restart"}
SIDES = {"left": 2, "bottom": 1, "right": 0, "top": 3}
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # right, down, left, up
DRAWIO_PATHS = ["/Applications/draw.io.app/Contents/MacOS/draw.io"]
MAX_PIXELS = 25_000_000

# ---- palette (see references/style.md)
C_BG, C_FRAME, C_TAB = "#FBFBFB", "#E0E0E0", "#CEC2C4"
C_GROUP, C_GROUP_LINE, C_GROUP_TAB = "#F1F1F1", "#DADADA", "#E4DCDE"
C_TEXT = "#222222"
LINE = {"normal": ("#B4B4B4", False), "ok": ("#14AE5C", False), "fail": ("#E5512E", False),
        "special": ("#9747FF", False), "restart": ("#B4B4B4", True)}
CARD = {"backend": ("#BDE3FF", "#8DB8D9"), "component": ("#AFF4E3", "#7FCDB8"),
        "step": ("#E6E6E6", "#BDBDBD"), "end_ok": ("#AFF4C6", "#66B98A"),
        "end_bad": ("#FFC7C1", "#E08A82")}

# ---- geometry constants
STUB = 30
GAP_X, GAP_Y = 120, 120
GROUP_PAD, GROUP_TAB = 32, 40
TAG_W, TAG_H = 88, 38
FONT = 17


# ============================================================================ helpers
class FlowError(Exception):
    pass


def as_list(value) -> list:
    return value if isinstance(value, list) else [value]


def tw(text: str, size: int = FONT, bold: bool = False) -> float:
    """Rough text width in px (Helvetica-like)."""
    total = 0.0
    for ch in text:
        if ch in "il.,:;!|'` ":
            total += 0.3
        elif ch in "mwMW":
            total += 0.88
        elif ch.isupper() or ch.isdigit():
            total += 0.64
        else:
            total += 0.54
    return total * size * (1.07 if bold else 1.0)


def wrap(text: str, width: float, size: int = FONT, bold: bool = False) -> list[str]:
    lines: list[str] = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split():
            trial = (cur + " " + word).strip()
            if cur and tw(trial, size, bold) > width:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    return lines


def png_size(path: str) -> tuple[int, int]:
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise FlowError(f"not a PNG: {path}")
    return struct.unpack(">II", head[16:24])


def attr(value: str) -> str:
    return escape(value, {'"': "&quot;", "\n": "&#10;"})


def h(text) -> str:
    """HTML-escape user text for an html=1 label."""
    return html.escape(str(text), quote=False)


def name_of(node: dict, nid: str) -> str:
    return node.get("title") or node.get("question") or node.get("label") or nid


# ============================================================================ flow model
class Flow:
    def __init__(self, data: dict, base_dir: str):
        self.data = data
        self.base = base_dir
        self.title = data.get("title", "Flow")
        self.screen_width = int(data.get("screen_width", 520))
        self.nodes: dict = data.get("nodes", {}) or {}
        self.edges: list = data.get("edges", []) or []
        self.groups: dict = data.get("groups", {}) or {}
        self.paths: dict = data.get("paths", {}) or {}
        self.out_edges: dict[str, list[int]] = {}
        self.in_edges: dict[str, list[int]] = {}
        for i, e in enumerate(self.edges):
            self.out_edges.setdefault(e.get("from"), []).append(i)
            self.in_edges.setdefault(e.get("to"), []).append(i)

    @staticmethod
    def load(path: str) -> "Flow":
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise FlowError(f"cannot read {path}: {exc}")
        if not isinstance(data, dict):
            raise FlowError("the flow file must be a JSON object")
        return Flow(data, os.path.dirname(os.path.abspath(path)))

    def ntype(self, nid: str) -> str:
        return self.nodes.get(nid, {}).get("type", "")

    def image_path(self, rel: str | None) -> str | None:
        if not rel:
            return None
        return rel if os.path.isabs(rel) else os.path.join(self.base, rel)

    def ratio(self) -> float:
        """Height / width of a screen: taken from the first image found, else a 1080x752 default."""
        cands = [n.get("image") for n in self.nodes.values()]
        for p in self.paths.values():
            cands += [rel for value in (p.get("images") or {}).values() for rel in as_list(value)]
        for rel in cands:
            path = self.image_path(rel)
            if path and os.path.exists(path):
                try:
                    w, hh = png_size(path)
                    return hh / w
                except FlowError:
                    pass
        return 752 / 1080

    def resolve(self, a: str, b: str) -> list[int] | None:
        """Edge indices that lead from a to b, going through merge nodes only."""
        seen: set[str] = set()

        def walk(cur: str) -> list[int] | None:
            for ei in self.out_edges.get(cur, []):
                e = self.edges[ei]
                if e.get("to") == b:
                    return [ei]
            for ei in self.out_edges.get(cur, []):
                nxt = self.edges[ei].get("to")
                if self.ntype(nxt) == "merge" and nxt not in seen:
                    seen.add(nxt)
                    rest = walk(nxt)
                    if rest is not None:
                        return [ei] + rest
            return None

        return walk(a)

    def chain_style(self, chain: list[int]) -> tuple[str, str]:
        label = next((self.edges[i].get("label") for i in chain if self.edges[i].get("label")), "")
        kind = next((self.edges[i].get("kind") for i in chain
                     if self.edges[i].get("kind", "normal") != "normal"), "normal")
        return label, kind

    def edge_name(self, ei: int) -> str:
        e = self.edges[ei]
        a = name_of(self.nodes.get(e.get("from"), {}), str(e.get("from")))
        b = name_of(self.nodes.get(e.get("to"), {}), str(e.get("to")))
        lab = f" [{e['label']}]" if e.get("label") else ""
        return f"{a} -> {b}{lab}"


# ============================================================================ check
def check_flow(flow: Flow) -> tuple[list[str], dict]:
    errors: list[str] = []
    nodes = flow.nodes
    if not nodes:
        errors.append("the flow has no nodes")
    seen_at: dict = {}
    for nid, n in nodes.items():
        t = n.get("type")
        if t not in NODE_TYPES:
            errors.append(f"node '{nid}': unknown type '{t}'")
        at = n.get("at")
        if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, int) for v in at)):
            errors.append(f"node '{nid}': 'at' must be [column, row] with integers")
        elif tuple(at) in seen_at:
            errors.append(f"node '{nid}': same 'at' as '{seen_at[tuple(at)]}'")
        else:
            seen_at[tuple(at)] = nid
        rel = n.get("image")
        if rel and not os.path.exists(flow.image_path(rel)):
            errors.append(f"node '{nid}': image file not found: {rel}")
    for gid, g in flow.groups.items():
        if gid in nodes:
            errors.append(f"group '{gid}': same id as a node")
        for m in g.get("nodes", []):
            if m not in nodes:
                errors.append(f"group '{gid}': unknown node '{m}'")
    for i, e in enumerate(flow.edges):
        label = f"edge {i + 1} ({e.get('from')} -> {e.get('to')})"
        for key in ("from", "to"):
            if e.get(key) not in nodes:
                errors.append(f"{label}: unknown node '{e.get(key)}' in '{key}'")
        if e.get("kind", "normal") not in EDGE_KINDS:
            errors.append(f"{label}: unknown kind '{e.get('kind')}'")
        for key in ("exit", "entry"):
            if key in e and e[key] not in SIDES:
                errors.append(f"{label}: '{key}' must be left, right, top or bottom")
        for p in e.get("via", []) or []:
            if not (isinstance(p, list) and len(p) == 2):
                errors.append(f"{label}: 'via' points must be [column, row]")
    valid = [i for i, e in enumerate(flow.edges) if e.get("from") in nodes and e.get("to") in nodes]
    starts = [nid for nid, n in nodes.items() if n.get("type") == "start"]
    if not starts:
        errors.append("the flow has no start node")
    reach = set(starts)
    queue = list(starts)
    while queue:
        cur = queue.pop()
        for ei in flow.out_edges.get(cur, []):
            nxt = flow.edges[ei].get("to")
            if ei in valid and nxt not in reach:
                reach.add(nxt)
                queue.append(nxt)
    for nid, n in nodes.items():
        t = n.get("type")
        if t == "note":
            continue
        if starts and nid not in reach:
            errors.append(f"step '{nid}' cannot be reached from a start")
        outs = [ei for ei in flow.out_edges.get(nid, []) if ei in valid]
        if not outs and t not in END_TYPES:
            errors.append(f"step '{nid}' has no way out and is not an end")
        if t == "decision" and len(outs) < 2:
            errors.append(f"decision '{nid}' has {len(outs)} exit(s); needs at least 2")
    used: set[int] = set()
    for pid, p in flow.paths.items():
        steps = p.get("steps", [])
        bad = False
        for s in steps:
            if s not in nodes:
                errors.append(f"path '{pid}': unknown step '{s}'")
                bad = True
        for nid, value in (p.get("images") or {}).items():
            if nid not in nodes:
                errors.append(f"path '{pid}': image for unknown node '{nid}'")
                continue
            if isinstance(value, list) and len(value) != steps.count(nid):
                errors.append(f"path '{pid}': {len(value)} images for '{nid}', which appears {steps.count(nid)} time(s)")
            for rel in as_list(value):
                if rel and not os.path.exists(flow.image_path(rel)):
                    errors.append(f"path '{pid}': image file not found: {rel}")
        if bad:
            continue
        real = [s for s in steps if flow.ntype(s) != "merge"]
        if len(real) < 2:
            errors.append(f"path '{pid}': needs at least two steps that are not merges")
        for a, b in zip(real, real[1:]):
            chain = flow.resolve(a, b)
            if chain is None:
                errors.append(f"path '{pid}': no edge between '{a}' and '{b}'")
            else:
                used.update(chain)
    uncovered = [i for i in valid if i not in used and flow.ntype(flow.edges[i]["from"]) != "note"]
    return errors, {"used": used, "uncovered": uncovered, "total": len(valid)}


def cmd_check(flow: Flow) -> int:
    errors, cov = check_flow(flow)
    if errors:
        print(f"ERRORS ({len(errors)})")
        for e in errors:
            print(f"  - {e}")
    else:
        print("No errors.")
    print(f"\nCoverage: {cov['total'] - len(cov['uncovered'])} of {cov['total']} edges are walked by a scenario "
          f"({len(flow.paths)} scenarios).")
    if cov["uncovered"]:
        print("Edges no scenario goes through:")
        for ei in cov["uncovered"]:
            print(f"  - {flow.edge_name(ei)}")
    return 1 if errors else 0


# ============================================================================ screens table
def cmd_screens(flow: Flow) -> int:
    def cell(s: str) -> str:
        return s.replace("|", "\\|").replace("\n", " ")

    print(f"# Screens of {flow.title}\n")
    print("| Screen | Type | What it shows | Image | Reached from |")
    print("|---|---|---|---|---|")
    for nid, n in flow.nodes.items():
        if n.get("type") not in SCREEN_TYPES:
            continue
        ways: dict[str, list[str]] = {}

        def back(cur: str, seen: set, label: str):
            for ei in flow.in_edges.get(cur, []):
                e = flow.edges[ei]
                if e.get("hidden"):
                    continue
                src = e.get("from")
                lab = label or e.get("label") or ""
                if flow.ntype(src) == "merge":
                    if src not in seen:
                        back(src, seen | {src}, lab)
                else:
                    t = name_of(flow.nodes.get(src, {}), str(src))
                    if t not in ways.setdefault(lab, []):
                        ways[lab].append(t)

        back(nid, {nid}, "")
        # An action open from many places is described by the action alone.
        sources = [lab if lab and len(names) > 2 else ", ".join(f"{t} ({lab})" if lab else t for t in names)
                   for lab, names in ways.items()]
        shows = "; ".join(n.get("shows", [])) or n.get("text", "")
        img = "yes" if n.get("image") else "no"
        print(f"| {cell(name_of(n, nid))} | {n.get('type')} | {cell(shows)} | {img} | {cell(', '.join(sources) or '-')} |")
    return 0


# ============================================================================ scene
class Inst:
    """One drawn item: a node of the flow, or one occurrence of a node in a path."""

    def __init__(self, iid: str, node: dict, nid: str):
        self.id = iid
        self.nid = nid
        self.node = node
        self.type = node.get("type", "step")
        self.title = node.get("title", "")
        self.text = node.get("text", "")
        self.shows = list(node.get("shows", []) or [])
        self.image: str | None = None
        self.codes: list[str] = list(node.get("codes", []) or [])
        self.question = node.get("question", "")
        self.question_at = node.get("question_at", "above")
        self.codes_at = node.get("codes_at", "below")
        self.label = node.get("label", "")
        self.at = tuple(node.get("at", (0, 0)))
        self.w = self.h = 0
        self.ext = {"left": 0, "right": 0, "up": 0, "down": 0}
        self.blocks: list[tuple] = []  # (kind, side, offset, w, h, payload)
        self.cx = self.cy = 0.0

    @property
    def rect(self):
        return (self.cx - self.w / 2, self.cy - self.h / 2, self.cx + self.w / 2, self.cy + self.h / 2)

    def port(self, side: str):
        x1, y1, x2, y2 = self.rect
        return {"left": (x1, self.cy), "right": (x2, self.cy), "top": (self.cx, y1), "bottom": (self.cx, y2)}[side]


class Scene:
    def __init__(self, title: str, flow: Flow):
        self.title = title
        self.flow = flow
        self.insts: list[Inst] = []
        self.by_id: dict[str, Inst] = {}
        self.edges: list[dict] = []   # from, to (inst ids), label, kind, exit, entry, via
        self.groups: list[dict] = []  # title, members(inst ids)
        self.mapper = None            # (col,row) -> px, grid layouts only
        self.hints_x: list[float] = []
        self.hints_y: list[float] = []

    def add(self, inst: Inst):
        self.insts.append(inst)
        self.by_id[inst.id] = inst


def measure(inst: Inst, sw: int, sh: int):
    t = inst.type
    if t in SCREEN_TYPES:
        inst.w, inst.h = sw, sh
    elif t == "start":
        inst.w = inst.h = 120
    elif t == "decision":
        s = max(100, tw(inst.label, 18, True) + 56)
        inst.w = inst.h = int(s)
    elif t == "merge":
        inst.w = inst.h = 56
    elif t == "note":
        lines = wrap(inst.text or inst.title, 330, FONT)
        inst.w, inst.h = 360, 28 + 25 * len(lines)
    else:  # card types
        title = inst.title or ("End" if t in END_TYPES else "")
        w = max(250, tw(title, 18, True) + 60)
        body = wrap(inst.text, 280, FONT) if inst.text else []
        w = max(w, min(340, max([tw(x, FONT) for x in body] + [0]) + 60))
        inst.w = int(w)
        inst.h = 30 + 25 * (1 + len(body)) + 6
    # attachments around the node
    side_off = {"left": 0, "right": 0, "up": 0, "down": 0}
    key = {"above": "up", "below": "down", "left": "left", "right": "right"}
    inst.blocks = []
    if inst.question:
        side = key.get(inst.question_at, "up")
        lines = wrap(inst.question, 250, FONT)
        bw = min(260, max(tw(x, FONT) for x in lines) + 12)
        bh = 25 * len(lines)
        _place(inst, "question", side, side_off, bw, bh, inst.question)
    if inst.codes:
        side = key.get(inst.codes_at, "down")
        per = 3 if side in ("up", "down") else 2
        cols = min(per, len(inst.codes))
        rows = math.ceil(len(inst.codes) / per)
        bw = cols * TAG_W + (cols - 1) * 8
        bh = rows * TAG_H + (rows - 1) * 8
        _place(inst, "codes", side, side_off, bw, bh, inst.codes)
    inst.ext = {"left": side_off["left"], "right": side_off["right"],
                "up": side_off["up"], "down": side_off["down"]}


def _place(inst: Inst, kind: str, side: str, side_off: dict, bw: float, bh: float, payload):
    gap = 12
    off = side_off[side]
    inst.blocks.append((kind, side, off + gap, bw, bh, payload))
    side_off[side] = off + gap + (bh if side in ("up", "down") else bw)


def block_rect(inst: Inst, blk) -> tuple[float, float, float, float]:
    kind, side, off, bw, bh, _ = blk
    x1, y1, x2, y2 = inst.rect
    if side == "up":
        return (inst.cx - bw / 2, y1 - off - bh, inst.cx + bw / 2, y1 - off)
    if side == "down":
        return (inst.cx - bw / 2, y2 + off, inst.cx + bw / 2, y2 + off + bh)
    if side == "left":
        return (x1 - off - bw, inst.cy - bh / 2, x1 - off, inst.cy + bh / 2)
    return (x2 + off, inst.cy - bh / 2, x2 + off + bw, inst.cy + bh / 2)


def layout_grid(scene: Scene, edge_label_w: dict):
    insts = scene.insts
    ncol = max(i.at[0] for i in insts) + 1
    nrow = max(i.at[1] for i in insts) + 1
    L = [0.0] * ncol
    R = [0.0] * ncol
    U = [0.0] * nrow
    D = [0.0] * nrow
    gx = [GAP_X] * ncol
    gy = [GAP_Y] * nrow
    member = {}
    for g in scene.groups:
        ms = [scene.by_id[m] for m in g["members"]]
        g["bounds"] = (min(m.at[0] for m in ms), max(m.at[0] for m in ms),
                       min(m.at[1] for m in ms), max(m.at[1] for m in ms))
        for m in ms:
            member.setdefault(m.id, []).append(g)
    for i in insts:
        c, r = i.at
        l = i.w / 2 + i.ext["left"]
        rr = i.w / 2 + i.ext["right"]
        u = i.h / 2 + i.ext["up"]
        d = i.h / 2 + i.ext["down"]
        for g in member.get(i.id, []):
            c0, c1, r0, r1 = g["bounds"]
            if c == c0:
                l += GROUP_PAD
            if c == c1:
                rr += GROUP_PAD
            if r == r0:
                u += GROUP_PAD + GROUP_TAB
            if r == r1:
                d += GROUP_PAD
        L[c] = max(L[c], l)
        R[c] = max(R[c], rr)
        U[r] = max(U[r], u)
        D[r] = max(D[r], d)
    for e in scene.edges:
        a, b = scene.by_id[e["from"]], scene.by_id[e["to"]]
        if e.get("label") and a.at[1] == b.at[1] and abs(a.at[0] - b.at[0]) == 1:
            k = min(a.at[0], b.at[0])
            gx[k] = max(gx[k], edge_label_w.get(id(e), 0) + 70)
    for key, arr in (("col_gaps", gx), ("row_gaps", gy)):
        for k, v in (scene.flow.data.get(key) or {}).items():
            if str(k).isdigit() and int(k) < len(arr):
                arr[int(k)] = float(v)
    cx = [0.0] * ncol
    cy = [0.0] * nrow
    cx[0] = L[0]
    for k in range(1, ncol):
        cx[k] = cx[k - 1] + R[k - 1] + gx[k - 1] + L[k]
    cy[0] = U[0]
    for k in range(1, nrow):
        cy[k] = cy[k - 1] + D[k - 1] + gy[k - 1] + U[k]
    for i in insts:
        i.cx, i.cy = cx[i.at[0]], cy[i.at[1]]
    lefts = [cx[k] - L[k] for k in range(ncol)]
    rights = [cx[k] + R[k] for k in range(ncol)]
    tops = [cy[k] - U[k] for k in range(nrow)]
    bots = [cy[k] + D[k] for k in range(nrow)]

    def mapper(col: float, row: float):
        return (_frac(col, cx, lefts, rights, GAP_X), _frac(row, cy, tops, bots, GAP_Y))

    scene.mapper = mapper
    hx, hy = [], []
    for k in range(ncol):
        hx.append(cx[k])
        if k + 1 < ncol:
            for q in (0.25, 0.5, 0.75):
                hx.append(rights[k] + q * (lefts[k + 1] - rights[k]))
    for k in range(nrow):
        hy.append(cy[k])
        if k + 1 < nrow:
            for q in (0.25, 0.5, 0.75):
                hy.append(bots[k] + q * (tops[k + 1] - bots[k]))
    scene.hints_x, scene.hints_y = hx, hy


def _frac(f: float, centres, lows, highs, gap):
    """Grid coordinate to px: integers are cell centres, fractions fall inside the gap that follows."""
    n = len(centres)
    k = math.floor(f)
    q = f - k
    if q == 0:
        if 0 <= k < n:
            return centres[k]
        return lows[0] + k * gap if k < 0 else highs[-1] + (k - n + 1) * gap
    if k < 0:
        return lows[0] + f * gap
    if k >= n - 1:
        return highs[-1] + (f - (n - 1)) * gap
    return highs[k] + q * (lows[k + 1] - highs[k])


def layout_rows(scene: Scene, label_w: dict, max_w: int = 1800, max_n: int = 5):
    """Left to right, wrapping into rows; used for scenario paths."""
    insts = scene.insts
    rows: list[list[Inst]] = [[]]
    width = 0.0
    for idx, i in enumerate(insts):
        iw = i.w + i.ext["left"] + i.ext["right"]
        gap = max(GAP_X, label_w.get(idx - 1, 0) + 80) if rows[-1] else 0
        if rows[-1] and (width + gap + iw > max_w or len(rows[-1]) >= max_n):
            rows.append([])
            width = 0.0
            gap = 0
        rows[-1].append(i)
        width += gap + iw
    y = 0.0
    hx, hy = [], []
    prev_bottom = None
    for row in rows:
        up = max(i.h / 2 + i.ext["up"] for i in row)
        down = max(i.h / 2 + i.ext["down"] for i in row)
        if prev_bottom is not None:
            y = prev_bottom + GAP_Y + up
            for q in (0.25, 0.5, 0.75):
                hy.append(prev_bottom + q * GAP_Y)
        else:
            y = up
        x = 0.0
        for n, i in enumerate(row):
            idx = insts.index(i)
            if n:
                gap = max(GAP_X, label_w.get(idx - 1, 0) + 80)
                for q in (0.25, 0.5, 0.75):
                    hx.append(x + q * gap)
                x += gap
            x += i.ext["left"] + i.w / 2
            i.cx, i.cy = x, y
            hx.append(x)
            x += i.w / 2 + i.ext["right"]
        hy.append(y)
        prev_bottom = y + down
    scene.hints_x, scene.hints_y = hx, hy


# ============================================================================ routing
class Router:
    BEND, CROSS, JUNCTION, OVERLAP, SHARE = 70, 45, 150, 500, 12

    def __init__(self, xs, ys, hard, groups):
        self.xs, self.ys = xs, ys
        self.ix = {round(x, 1): i for i, x in enumerate(xs)}
        self.iy = {round(y, 1): i for i, y in enumerate(ys)}
        self.hard = hard      # rects (x1,y1,x2,y2), inflated
        self.groups = groups  # [(rect, set(inst ids))]
        self.cache: dict = {}
        self.steps: dict = {}
        self.pts: dict = {}

    def idx(self, x, y):
        return self.ix[round(x, 1)], self.iy[round(y, 1)]

    def base(self, i, j, d, owner_ids):
        key = (i, j, d, owner_ids)
        if key in self.cache:
            return self.cache[key]
        dx, dy = DIRS[d]
        i2, j2 = i + dx, j + dy
        res = None
        if 0 <= i2 < len(self.xs) and 0 <= j2 < len(self.ys):
            xa, ya, xb, yb = self.xs[i], self.ys[j], self.xs[i2], self.ys[j2]
            lo_x, hi_x, lo_y, hi_y = min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb)
            blocked = False
            for (rx1, ry1, rx2, ry2) in self.hard:
                if lo_x < rx2 and hi_x > rx1 and lo_y < ry2 and hi_y > ry1 and not (
                        lo_x == hi_x and (lo_x <= rx1 or lo_x >= rx2)) and not (
                        lo_y == hi_y and (lo_y <= ry1 or lo_y >= ry2)):
                    blocked = True
                    break
            if not blocked:
                cost = (hi_x - lo_x) + (hi_y - lo_y)
                for (gx1, gy1, gx2, gy2), members in self.groups:
                    if members & owner_ids:
                        continue
                    if lo_y == hi_y and gy1 < lo_y < gy2:
                        cost += 1.5 * max(0, min(hi_x, gx2) - max(lo_x, gx1))
                    elif lo_x == hi_x and gx1 < lo_x < gx2:
                        cost += 1.5 * max(0, min(hi_y, gy2) - max(lo_y, gy1))
                res = (i2, j2, cost)
        self.cache[key] = res
        return res

    @staticmethod
    def shares(owner, other) -> bool:
        """Edges that leave the same node (or enter the same one) in the same line style may run together."""
        return (owner[0] == other[0] or owner[1] == other[1]) and owner[2] == other[2]

    def dyn(self, i, j, d, i2, j2, owner):
        axis = "h" if d in (0, 2) else "v"
        c = 0.0
        sk = (axis, j if axis == "h" else i, min(i, i2) if axis == "h" else min(j, j2))
        for o in self.steps.get(sk, ()):
            c += self.SHARE if self.shares(owner, o) else self.OVERLAP
        for o, axes in self.pts.get((i2, j2), ()):
            if not self.shares(owner, o):
                c += self.JUNCTION if len(axes) > 1 else (self.CROSS if axis not in axes else self.OVERLAP / 4)
        return c

    def route(self, a, b, d0, ed, owner, owner_ids):
        ia, ja = self.idx(*a)
        ib, jb = self.idx(*b)
        if (ia, ja) == (ib, jb):
            return [a]
        start = (ia, ja, d0)
        best = {start: 0.0}
        prev: dict = {}
        goal_px = (self.xs[ib], self.ys[jb])
        pq = [(abs(self.xs[ia] - goal_px[0]) + abs(self.ys[ja] - goal_px[1]), 0.0, start)]
        end = None
        while pq:
            f, g, st = heapq.heappop(pq)
            if g > best.get(st, 1e18):
                continue
            i, j, d = st
            if (i, j) == (ib, jb):
                end = st
                break
            for nd in (d, (d + 1) % 4, (d + 3) % 4):
                bs = self.base(i, j, nd, owner_ids)
                if bs is None:
                    continue
                i2, j2, cost = bs
                c = cost + self.dyn(i, j, nd, i2, j2, owner)
                if nd != d:
                    c += self.BEND
                    for o, axes in self.pts.get((i, j), ()):
                        if not self.shares(owner, o):
                            c += self.JUNCTION
                if (i2, j2) == (ib, jb) and nd != ed:
                    c += self.BEND
                ns = (i2, j2, nd)
                ng = g + c
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    prev[ns] = st
                    hh = abs(self.xs[i2] - goal_px[0]) + abs(self.ys[j2] - goal_px[1])
                    heapq.heappush(pq, (ng + hh, ng, ns))
        if end is None:
            return None
        cells = [end]
        while cells[-1] in prev:
            cells.append(prev[cells[-1]])
        cells.reverse()
        return [(self.xs[i], self.ys[j]) for i, j, _ in cells]

    def register(self, pts, owner):
        """Record the unit steps and points used by a polyline whose corners are on grid lines."""
        grid = [self.idx(x, y) for x, y in pts]
        for n, (i, j) in enumerate(grid):
            axes = set()
            if n > 0:
                pi, pj = grid[n - 1]
                axes.add("h" if pj == j else "v")
            if n + 1 < len(grid):
                ni, nj = grid[n + 1]
                axes.add("h" if nj == j else "v")
            if n in (0, len(grid) - 1):
                axes = {"h", "v"}
            self.pts.setdefault((i, j), []).append((owner, axes))
        for (i1, j1), (i2, j2) in zip(grid, grid[1:]):
            if j1 == j2:
                for i in range(min(i1, i2), max(i1, i2)):
                    self.steps.setdefault(("h", j1, i), []).append(owner)
            else:
                for j in range(min(j1, j2), max(j1, j2)):
                    self.steps.setdefault(("v", i1, j), []).append(owner)


def simplify(pts):
    out = []
    for p in pts:
        if out and abs(out[-1][0] - p[0]) < 0.5 and abs(out[-1][1] - p[1]) < 0.5:
            continue
        out.append(p)
    changed = True
    while changed:
        changed = False
        for k in range(1, len(out) - 1):
            a, b, c = out[k - 1], out[k], out[k + 1]
            if (abs(a[0] - b[0]) < 0.5 and abs(b[0] - c[0]) < 0.5) or (abs(a[1] - b[1]) < 0.5 and abs(b[1] - c[1]) < 0.5):
                del out[k]
                changed = True
                break
    return out


def default_sides(a: Inst, b: Inst):
    dc, dr = b.at[0] - a.at[0], b.at[1] - a.at[1]
    if dr == 0 and dc != 0:
        return ("right", "left") if dc > 0 else ("left", "right")
    if dc == 0:
        return ("bottom", "top") if dr > 0 else ("top", "bottom")
    ex = "right" if dc > 0 else "left"
    return ex, ("top" if dr > 0 else "bottom")


def route_scene(scene: Scene):
    """Fill in scene.edges[*]['pts'] (polyline in px) and the label position."""
    insts = scene.insts
    hard = []
    for i in insts:
        x1, y1, x2, y2 = i.rect
        hard.append((x1 - 12, y1 - 12, x2 + 12, y2 + 12))
        for blk in i.blocks:
            bx1, by1, bx2, by2 = block_rect(i, blk)
            hard.append((bx1 - 4, by1 - 4, bx2 + 4, by2 + 4))
    # geometry of every edge
    prepared = []
    req_x: list[float] = []
    req_y: list[float] = []
    for e in scene.edges:
        a, b = scene.by_id[e["from"]], scene.by_id[e["to"]]
        ds = default_sides(a, b)
        ex, en = e.get("exit") or ds[0], e.get("entry") or ds[1]
        p0, p1 = a.port(ex), b.port(en)
        d0 = SIDES[ex]
        ed = (SIDES[en] + 2) % 4
        a2 = (p0[0] + DIRS[d0][0] * STUB, p0[1] + DIRS[d0][1] * STUB)
        oe = SIDES[en]
        b2 = (p1[0] + DIRS[oe][0] * STUB, p1[1] + DIRS[oe][1] * STUB)
        vias = [scene.mapper(c, r) for c, r in (e.get("via") or [])]
        e["_g"] = (p0, a2, b2, p1, d0, ed, vias)
        poly = None
        if vias:
            poly = via_polyline(a2, vias, b2, d0, ed)
            for x, y in poly:
                req_x.append(x)
                req_y.append(y)
        e["_poly"] = poly
        for p in (a2, b2):
            req_x.append(p[0])
            req_y.append(p[1])
        prepared.append(e)
    xs = _lines(req_x, scene.hints_x, [(r[0], r[2]) for r in hard], [i.cx for i in insts])
    ys = _lines(req_y, scene.hints_y, [(r[1], r[3]) for r in hard], [i.cy for i in insts])
    groups = []
    for g in scene.groups:
        groups.append((g["rect"], set(g["members"])))
    router = Router(xs, ys, hard, groups)
    for e in prepared:
        if e["_poly"]:
            router.register(e["_poly"], (e["from"], e["to"], LINE[e.get("kind", "normal")][1]))
    pending = [e for e in prepared if not e["_poly"]]
    pending.sort(key=lambda e: abs(e["_g"][1][0] - e["_g"][2][0]) + abs(e["_g"][1][1] - e["_g"][2][1]))
    for e in pending:
        p0, a2, b2, p1, d0, ed, _ = e["_g"]
        owner = (e["from"], e["to"], LINE[e.get("kind", "normal")][1])
        poly = router.route(a2, b2, d0, ed, owner, frozenset(owner[:2]))
        if poly is None:
            poly = [a2, (b2[0], a2[1]), b2]  # unroutable: fall back to an L
            print(f"warning: could not route {e['from']} -> {e['to']} cleanly", file=sys.stderr)
        router.register(poly, owner)
        e["_poly"] = poly
    for e in prepared:
        p0, a2, b2, p1, d0, ed, _ = e["_g"]
        e["pts"] = simplify([p0] + e["_poly"] + [p1])


def via_polyline(a2, vias, b2, d0, ed):
    pts = [a2]
    horizontal = d0 in (0, 2)
    cur = a2
    dirn = d0
    seq = vias + [b2]
    for n, q in enumerate(seq):
        last = n == len(seq) - 1
        if abs(cur[0] - q[0]) < 0.5 or abs(cur[1] - q[1]) < 0.5:
            pts.append(q)
        else:
            if last:
                corner = (q[0], cur[1]) if ed in (0, 2) else (cur[0], q[1])
                # arrive along the entry axis
                corner = (cur[0], q[1]) if ed in (0, 2) else (q[0], cur[1])
            else:
                ahead = (q[0] - cur[0]) * DIRS[dirn][0] + (q[1] - cur[1]) * DIRS[dirn][1] > 0
                same_first = (q[0], cur[1]) if dirn in (0, 2) else (cur[0], q[1])
                turn_first = (cur[0], q[1]) if dirn in (0, 2) else (q[0], cur[1])
                corner = same_first if ahead else turn_first
            pts.extend([corner, q])
        prev = pts[-2]
        if abs(prev[0] - q[0]) > 0.5:
            dirn = 0 if q[0] > prev[0] else 2
        elif abs(prev[1] - q[1]) > 0.5:
            dirn = 1 if q[1] > prev[1] else 3
        cur = q
    return pts


def _lines(required, hints, spans, centres):
    out = sorted({round(v, 1) for v in required})
    extra = list(hints) + list(centres)
    lo = min([lo for lo, _ in spans] + required)
    hi = max([hi for _, hi in spans] + required)
    extra += [lo - 50, hi + 50, lo - 90, hi + 90]
    for lo_, hi_ in spans:
        extra += [lo_ - 22, hi_ + 22]
    for v in sorted(extra):
        v = round(v, 1)
        k = bisect_left(out, v)
        near = [out[m] for m in (k - 1, k) if 0 <= m < len(out)]
        if all(abs(v - x) >= 28 for x in near):
            out.insert(k, v)
    return out


# ============================================================================ drawio output
class Canvas:
    def __init__(self):
        self.cells: list[str] = []
        self.n = 1

    def vertex(self, style, x, y, w, h, value="", parent="1") -> str:
        self.n += 1
        cid = f"n{self.n}"
        self.cells.append(f'<mxCell id="{cid}" value="{attr(value)}" style="{style}" vertex="1" parent="{parent}">'
                          f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')
        return cid

    def edge(self, style, src, dst, pts) -> str:
        self.n += 1
        cid = f"n{self.n}"
        mid = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in pts[1:-1])
        self.cells.append(
            f'<mxCell id="{cid}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{pts[0][0]:.1f}" y="{pts[0][1]:.1f}" as="sourcePoint"/>'
            f'<mxPoint x="{pts[-1][0]:.1f}" y="{pts[-1][1]:.1f}" as="targetPoint"/>'
            f'<Array as="points">{mid}</Array></mxGeometry></mxCell>')
        return cid

    def xml(self) -> str:
        return ('<mxfile host="user-flow"><diagram name="Flow" id="flow"><mxGraphModel dx="1400" dy="900" grid="0" '
                'page="0" pageScale="1" background="#FFFFFF" math="0" shadow="0"><root><mxCell id="0"/>'
                '<mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram></mxfile>")


def text_style(size=FONT, bold=False, align="center", valign="middle", color=C_TEXT, fill=None):
    s = (f"text;html=1;whiteSpace=wrap;overflow=hidden;align={align};verticalAlign={valign};"
         f"fontSize={size};fontColor={color};spacing=0;")
    if bold:
        s += "fontStyle=1;"
    s += f"fillColor={fill};strokeColor=none;" if fill else "fillColor=none;strokeColor=none;"
    return s


def bullets(items) -> str:
    return "<br>".join("&#8226; " + h(x) for x in items)


def draw_screen(cv: Canvas, inst: Inst, image_b64: str | None) -> str:
    x1, y1, x2, y2 = inst.rect
    w, hh = inst.w, inst.h
    base = "rounded=1;arcSize=2;html=1;shadow=1;strokeWidth=2;"
    if image_b64:
        outer = cv.vertex(base + "fillColor=#FFFFFF;strokeColor=#D0D0D0;", x1, y1, w, hh)
        cv.vertex(f"shape=image;html=1;imageAspect=0;image=data:image/png,{image_b64};", x1, y1, w, hh)
        return outer
    dim = inst.type == "dialog"
    fill, bar, line = ("#9C9EA3", "#85878C", "#7E8085") if dim else ("#FFFFFF", "#E9EBEE", "#C8CCD1")
    outer = cv.vertex(base + f"fillColor={fill};strokeColor={line};", x1, y1, w, hh)
    cv.vertex(f"rounded=0;html=1;fillColor={bar};strokeColor=none;", x1 + 2, y1 + 2, w - 4, 30)
    for k in range(3):
        cv.vertex(f"ellipse;html=1;fillColor={'#B5B7BB' if dim else '#C4C8CE'};strokeColor=none;",
                  x1 + 14 + 18 * k, y1 + 12, 10, 10)
    if inst.type == "dialog":
        for k, frac in enumerate((0.55, 0.38, 0.62)):
            cv.vertex("rounded=1;arcSize=30;html=1;fillColor=#A9ABB0;strokeColor=none;",
                      x1 + 26, y1 + 54 + 28 * k, (w - 52) * frac, 14)
        dw, dh = w * 0.78, hh * 0.60
        dx, dy = x1 + (w - dw) / 2, y1 + hh * 0.30
        cv.vertex("rounded=1;arcSize=2;html=1;shadow=1;fillColor=#FFFFFF;strokeColor=#D0D0D0;strokeWidth=2;", dx, dy, dw, dh)
        cv.vertex(text_style(21, True, "left", "top"), dx + 22, dy + 16, dw - 44, 32, h(inst.title))
        cv.vertex(text_style(18, False, "left", "top", "#444444"), dx + 22, dy + 54, dw - 44, dh - 104, bullets(inst.shows))
        cv.vertex("rounded=1;arcSize=20;html=1;fillColor=#3A3A3A;strokeColor=none;", dx + dw - 100, dy + dh - 44, 78, 28)
        return outer
    cv.vertex(text_style(26, True, "left", "top"), x1 + 26, y1 + 46, w - 52, 42, h(inst.title))
    if inst.type == "loading":
        sx, sy = x1 + w / 2 - 36, y1 + hh * 0.38
        cv.vertex("ellipse;html=1;fillColor=none;strokeColor=#E1E4E8;strokeWidth=8;", sx, sy, 72, 72)
        cv.vertex("shape=mxgraph.basic.arc;html=1;fillColor=none;strokeColor=#6B7280;strokeWidth=8;"
                  "startAngle=0.75;endAngle=0.05;", sx, sy, 72, 72)
        if inst.shows:
            cv.vertex(text_style(20, False, "center", "top", "#444444"), x1 + 26, sy + 92, w - 52, hh - (sy - y1) - 100,
                      bullets(inst.shows))
        return outer
    cv.vertex(text_style(20, False, "left", "top", "#444444"), x1 + 26, y1 + 100, w - 52, hh - 110, bullets(inst.shows))
    return outer


def draw_node(cv: Canvas, inst: Inst, image_b64: str | None) -> str:
    t = inst.type
    x1, y1, x2, y2 = inst.rect
    w, hh = inst.w, inst.h
    if t in SCREEN_TYPES:
        return draw_screen(cv, inst, image_b64)
    if t == "start":
        return cv.vertex("ellipse;html=1;fillColor=#AFF4C6;strokeColor=#66B98A;strokeWidth=3;fontSize=20;"
                         f"fontColor={C_TEXT};", x1, y1, w, hh, h(inst.title or "Start"))
    if t == "decision":
        return cv.vertex("rhombus;html=1;fillColor=#FFEEBB;strokeColor=#D6C78C;strokeWidth=3;fontSize=18;fontStyle=1;"
                         f"fontColor=#333333;whiteSpace=wrap;", x1, y1, w, hh, h(inst.label))
    if t == "merge":
        return cv.vertex("rhombus;html=1;fillColor=#FFEEBB;strokeColor=#D6C78C;strokeWidth=3;", x1, y1, w, hh)
    if t == "note":
        return cv.vertex(f"rounded=1;arcSize=4;html=1;fillColor=#FFFFFF;strokeColor=#BDBDBD;strokeWidth=2;fontSize={FONT};"
                         f"fontColor={C_TEXT};whiteSpace=wrap;align=left;verticalAlign=middle;spacingLeft=12;spacingRight=10;",
                         x1, y1, w, hh, h(inst.text or inst.title))
    fill, stroke = CARD[t]
    title = inst.title or ("End" if t in END_TYPES else "")
    value = f"<b>{h(title)}</b>" + (f"<br>{h(inst.text)}" if inst.text else "")
    return cv.vertex(f"rounded=1;arcSize=8;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=3;fontSize=17;"
                     f"fontColor={C_TEXT};whiteSpace=wrap;align=center;verticalAlign=middle;", x1, y1, w, hh, value)


def draw_attachments(cv: Canvas, inst: Inst, bg_at):
    for blk in inst.blocks:
        kind, side, off, bw, bh, payload = blk
        x1, y1, x2, y2 = block_rect(inst, blk)
        if kind == "question":
            align = "left" if side == "right" else "right" if side == "left" else "center"
            cv.vertex(text_style(FONT, False, align, "middle"), x1, y1, bw, bh, "<br>".join(h(l) for l in wrap(payload, 250, FONT)))
        else:
            per = 3 if side in ("up", "down") else 2
            for n, code in enumerate(payload):
                r, c = divmod(n, per)
                cv.vertex(f"rounded=1;arcSize=14;html=1;fillColor=#E4CBFF;strokeColor=#B38AE0;strokeWidth=3;fontSize=17;"
                          f"fontColor={C_TEXT};", x1 + c * (TAG_W + 8), y1 + r * (TAG_H + 8), TAG_W, TAG_H, h(code))


def edge_style(kind, p0, p1, a: Inst, b: Inst, ex, en):
    color, dashed = LINE[kind]
    fx = {"left": (0, 0.5), "right": (1, 0.5), "top": (0.5, 0), "bottom": (0.5, 1)}
    s = (f"edgeStyle=none;rounded=1;arcSize=40;html=1;endArrow=open;endFill=0;endSize=12;strokeWidth=3;"
         f"strokeColor={color};exitX={fx[ex][0]};exitY={fx[ex][1]};exitDx=0;exitDy=0;"
         f"entryX={fx[en][0]};entryY={fx[en][1]};entryDx=0;entryDy=0;")
    if dashed:
        s += "dashed=1;dashPattern=8 6;"
    return s


def sides_of(scene: Scene, e) -> tuple[str, str]:
    a, b = scene.by_id[e["from"]], scene.by_id[e["to"]]
    ds = default_sides(a, b)
    return e.get("exit") or ds[0], e.get("entry") or ds[1]


def place_label(scene: Scene, e, all_edges, taken: list) -> tuple[float, float] | None:
    """Pick a spot for the edge label: on a long segment that is not shared with other edges."""
    text = e.get("label")
    if not text:
        return None
    lw, lh = tw(text, 17) + 22, 30
    pts = e["pts"]
    segs = []
    for k in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[k], pts[k + 1]
        length = abs(xa - xb) + abs(ya - yb)
        horiz = abs(ya - yb) < 0.5
        need = lw + 40 if horiz else lh + 30
        if k == 0 or k == len(pts) - 2:
            need += 0
        shared = 0
        for o in all_edges:
            if o is e or (o["from"] != e["from"] and o["to"] != e["to"]):
                continue
            op = o["pts"]
            for m in range(len(op) - 1):
                if _overlap((xa, ya, xb, yb), (op[m][0], op[m][1], op[m + 1][0], op[m + 1][1])):
                    shared += 1
        segs.append((shared, (0 if horiz else 1, -length), length >= need, k))
    rects = [i.rect for i in scene.insts]
    best = None
    for shared, neg, ok, k in sorted(segs, key=lambda s: (not s[2], s[0], s[1])):
        (xa, ya), (xb, yb) = pts[k], pts[k + 1]
        cx, cy = (xa + xb) / 2, (ya + yb) / 2
        r = (cx - lw / 2, cy - lh / 2, cx + lw / 2, cy + lh / 2)
        if any(_hit(r, q, 4) for q in rects) or any(_hit(r, q, 2) for q in taken):
            continue
        if any(_seg_in_rect(o, (r[0] - 4, r[1] - 4, r[2] + 4, r[3] + 4)) for o in all_edges if o is not e):
            continue
        best = (cx, cy, r)
        break
    if best is None:
        (xa, ya), (xb, yb) = pts[segs[0][3]], pts[segs[0][3] + 1]
        cx, cy = (xa + xb) / 2, (ya + yb) / 2
        best = (cx, cy, (cx - lw / 2, cy - lh / 2, cx + lw / 2, cy + lh / 2))
    taken.append(best[2])
    return best[0], best[1], lw, lh


def _seg_in_rect(edge, r) -> bool:
    pts = edge["pts"]
    for k in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[k], pts[k + 1]
        if min(xa, xb) < r[2] and max(xa, xb) > r[0] and min(ya, yb) < r[3] and max(ya, yb) > r[1]:
            return True
    return False


def _hit(a, b, m=0):
    return a[0] < b[2] + m and a[2] > b[0] - m and a[1] < b[3] + m and a[3] > b[1] - m


def _overlap(s1, s2) -> bool:
    ax1, ay1, ax2, ay2 = s1
    bx1, by1, bx2, by2 = s2
    if abs(ay1 - ay2) < 0.5 and abs(by1 - by2) < 0.5 and abs(ay1 - by1) < 0.5:
        return min(max(ax1, ax2), max(bx1, bx2)) - max(min(ax1, ax2), min(bx1, bx2)) > 1
    if abs(ax1 - ax2) < 0.5 and abs(bx1 - bx2) < 0.5 and abs(ax1 - bx1) < 0.5:
        return min(max(ay1, ay2), max(by1, by2)) - max(min(ay1, ay2), min(by1, by2)) > 1
    return False


def render_scene(scene: Scene, title_text: str) -> tuple[str, int, int]:
    flow = scene.flow
    cv = Canvas()
    insts = scene.insts
    # group rectangles
    for g in scene.groups:
        rs = []
        for m in g["members"]:
            i = scene.by_id[m]
            x1, y1, x2, y2 = i.rect
            rs.append((x1 - i.ext["left"], y1 - i.ext["up"], x2 + i.ext["right"], y2 + i.ext["down"]))
        g["rect"] = (min(r[0] for r in rs) - GROUP_PAD, min(r[1] for r in rs) - GROUP_PAD - GROUP_TAB * 0,
                     max(r[2] for r in rs) + GROUP_PAD, max(r[3] for r in rs) + GROUP_PAD)
    route_scene(scene)
    # bounding box
    xs1 = [i.rect[0] - i.ext["left"] for i in insts]
    ys1 = [i.rect[1] - i.ext["up"] for i in insts]
    xs2 = [i.rect[2] + i.ext["right"] for i in insts]
    ys2 = [i.rect[3] + i.ext["down"] for i in insts]
    for g in scene.groups:
        xs1.append(g["rect"][0]); ys1.append(g["rect"][1] - GROUP_TAB)
        xs2.append(g["rect"][2]); ys2.append(g["rect"][3])
    for e in scene.edges:
        for x, y in e["pts"]:
            xs1.append(x - 30); xs2.append(x + 30); ys1.append(y - 30); ys2.append(y + 30)
    margin = 80
    fx, fy = min(xs1) - margin, min(ys1) - margin
    fw, fh = max(xs2) + margin - fx, max(ys2) + margin - fy
    tab_w = max(520, tw(title_text, 26) + 60)
    cv.vertex(f"rounded=1;arcSize=1;html=1;fillColor={C_BG};strokeColor={C_FRAME};strokeWidth=2;", fx, fy, fw, fh)
    cv.vertex(f"rounded=1;arcSize=10;html=1;fillColor={C_TAB};strokeColor=#B5A8AA;fontSize=26;fontColor={C_TEXT};"
              "align=left;spacingLeft=16;whiteSpace=wrap;", fx, fy - 62, tab_w, 62, h(title_text))
    for g in scene.groups:
        x1, y1, x2, y2 = g["rect"]
        cv.vertex(f"rounded=1;arcSize=2;html=1;fillColor={C_GROUP};strokeColor={C_GROUP_LINE};strokeWidth=2;", x1, y1, x2 - x1, y2 - y1)
        gw = max(200, tw(g["title"], 19, True) + 40)
        cv.vertex(f"rounded=1;arcSize=14;html=1;fillColor={C_GROUP_TAB};strokeColor={C_GROUP_LINE};strokeWidth=2;"
                  f"fontSize=19;fontStyle=1;fontColor={C_TEXT};align=left;spacingLeft=14;", x1, y1 - 36, gw, 36, h(g["title"]))
    ids = {}
    for i in insts:
        b64 = None
        if i.image:
            with open(i.image, "rb") as fp:
                b64 = base64.b64encode(fp.read()).decode()
        ids[i.id] = draw_node(cv, i, b64)
    for e in scene.edges:
        a, b = scene.by_id[e["from"]], scene.by_id[e["to"]]
        ex, en = sides_of(scene, e)
        cv.edge(edge_style(e.get("kind", "normal"), None, None, a, b, ex, en), ids[a.id], ids[b.id], e["pts"])
    taken: list = []
    for e in scene.edges:
        pos = place_label(scene, e, scene.edges, taken)
        if pos:
            cx, cy, lw, lh = pos
            fill = C_BG
            for g in scene.groups:
                gx1, gy1, gx2, gy2 = g["rect"]
                if gx1 < cx < gx2 and gy1 < cy < gy2:
                    fill = C_GROUP
            cv.vertex(text_style(17, False, "center", "middle", fill=fill), cx - lw / 2, cy - lh / 2, lw, lh, h(e["label"]))
    for i in insts:
        draw_attachments(cv, i, None)
    return cv.xml(), int(fw), int(fh + 62)


# ============================================================================ scene builders
def build_flow_scene(flow: Flow, no_screens: bool) -> Scene:
    scene = Scene(flow.title, flow)
    sw = flow.screen_width
    sh = int(round(sw * flow.ratio()))
    for nid, n in flow.nodes.items():
        inst = Inst(nid, n, nid)
        if not no_screens and n.get("type") in SCREEN_TYPES:
            inst.image = flow.image_path(n.get("image"))
        measure(inst, sw, sh)
        scene.add(inst)
    for gid, g in flow.groups.items():
        scene.groups.append({"title": g.get("title", gid), "members": [m for m in g.get("nodes", [])]})
    label_w = {}
    for e in flow.edges:
        if e.get("hidden"):
            continue
        ed = {"from": e["from"], "to": e["to"], "label": e.get("label", ""), "kind": e.get("kind", "normal"),
              "exit": e.get("exit"), "entry": e.get("entry"), "via": e.get("via")}
        scene.edges.append(ed)
        label_w[id(ed)] = tw(ed["label"], 17) if ed["label"] else 0
    layout_grid(scene, label_w)
    return scene


def build_path_scene(flow: Flow, pid: str, no_screens: bool) -> Scene:
    p = flow.paths[pid]
    scene = Scene(f"{pid}  {p.get('title', '')}".strip(), flow)
    sw = flow.screen_width
    sh = int(round(sw * flow.ratio()))
    steps = [s for s in p["steps"] if flow.ntype(s) != "merge"]
    hops = []
    for a, b in zip(steps, steps[1:]):
        chain = flow.resolve(a, b)
        hops.append(flow.chain_style(chain))
    overrides = p.get("images") or {}
    code_over = p.get("codes") or {}
    for k, nid in enumerate(steps):
        n = flow.nodes[nid]
        inst = Inst(f"{nid}#{k}", n, nid)
        over = overrides.get(nid)
        if isinstance(over, list):
            over = over[steps[:k].count(nid)]
        rel = over or n.get("image")
        if not no_screens and n.get("type") in SCREEN_TYPES:
            inst.image = flow.image_path(rel)
        if k >= len(hops) or hops[k][1] != "fail":
            inst.codes = []
        elif nid in code_over:
            inst.codes = list(code_over[nid])
        inst.question_at = "above"
        inst.codes_at = "below"
        measure(inst, sw, sh)
        scene.add(inst)
    if p.get("note"):
        note = Inst("note#path", {"type": "note", "text": p["note"]}, "note")
        measure(note, sw, sh)
        scene.add(note)
    label_w = {}
    for k, (label, kind) in enumerate(hops):
        scene.edges.append({"from": scene.insts[k].id, "to": scene.insts[k + 1].id, "label": label, "kind": kind,
                            "exit": None, "entry": None, "via": None})
        label_w[k] = tw(label, 17) if label else 0
    layout_rows(scene, label_w)
    # exits and entries: straight along a row, down and up when the line wraps
    for k, e in enumerate(scene.edges):
        a, b = scene.insts[k], scene.insts[k + 1]
        if abs(a.cy - b.cy) < 1:
            e["exit"], e["entry"] = "right", "left"
        else:
            e["exit"] = "bottom" if a.ext["down"] == 0 else "right"
            e["entry"] = "top" if b.ext["up"] == 0 else "left"
    scene.mapper = lambda c, r: (c, r)
    return scene


# ============================================================================ export
def find_drawio() -> str | None:
    for p in DRAWIO_PATHS:
        if os.path.exists(p):
            return p
    return shutil.which("drawio") or shutil.which("draw.io")


def export_png(drawio: str, png: str, w: int, hh: int) -> bool:
    exe = find_drawio()
    if not exe:
        return False
    scale = min(2.0, math.sqrt(MAX_PIXELS / max(1, w * hh)))
    scale = math.floor(scale * 100) / 100
    if os.path.exists(png):
        os.remove(png)
    cmd = [exe, "-x", "-f", "png", "-s", str(scale), "-b", "10", "-o", png, drawio]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    except OSError as exc:
        print(f"PNG export failed: {exc}", file=sys.stderr)
        return False
    # The desktop app can keep running after it wrote the file: wait for the size to settle, then stop it.
    deadline = time.time() + 240
    last, stable = -1, 0
    while time.time() < deadline and proc.poll() is None:
        time.sleep(0.5)
        size = os.path.getsize(png) if os.path.exists(png) else -1
        stable = stable + 1 if size > 0 and size == last else 0
        last = size
        if stable >= 4:
            break
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    ok = os.path.exists(png) and os.path.getsize(png) > 0
    if not ok:
        err = proc.stderr.read().strip()[:300] if proc.stderr else ""
        print(f"PNG export failed: {err}", file=sys.stderr)
    return ok


def write_scene(scene: Scene, title_text: str, out_dir: str, stem: str) -> None:
    xml, w, hh = render_scene(scene, title_text)
    os.makedirs(out_dir, exist_ok=True)
    drawio = os.path.join(out_dir, f"{stem}.drawio")
    with open(drawio, "w", encoding="utf-8") as fh:
        fh.write(xml)
    png = os.path.join(out_dir, f"{stem}.png")
    if export_png(drawio, png, w, hh):
        print(f"wrote {drawio} and {png}")
    else:
        print(f"wrote {drawio} (draw.io not found or failed: open it there to export the PNG)")


# ============================================================================ commands
def precheck(flow: Flow) -> bool:
    errors, _ = check_flow(flow)
    if errors:
        print(f"The flow has {len(errors)} error(s); run `check` for details:", file=sys.stderr)
        for e in errors[:10]:
            print(f"  - {e}", file=sys.stderr)
        return False
    return True


def cmd_draw(flow: Flow, out: str, no_screens: bool) -> int:
    if not precheck(flow):
        return 1
    scene = build_flow_scene(flow, no_screens)
    write_scene(scene, scene.title, out, "flow")
    return 0


def cmd_paths(flow: Flow, out: str, only: str | None, no_screens: bool) -> int:
    if not precheck(flow):
        return 1
    ids = list(flow.paths)
    if only:
        want = [s.strip() for s in only.split(",") if s.strip()]
        unknown = [w for w in want if w not in flow.paths]
        if unknown:
            print(f"unknown scenario(s): {', '.join(unknown)}", file=sys.stderr)
            return 1
        ids = want
    for pid in ids:
        scene = build_path_scene(flow, pid, no_screens)
        write_scene(scene, scene.title, out, pid)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="user_flow", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "paths", "check", "screens"):
        sp = sub.add_parser(name)
        sp.add_argument("flow")
        if name in ("draw", "paths"):
            sp.add_argument("--out", required=True)
            sp.add_argument("--no-screens", action="store_true")
        if name == "paths":
            sp.add_argument("--only")
    args = ap.parse_args(argv)
    try:
        flow = Flow.load(args.flow)
        if args.cmd == "check":
            return cmd_check(flow)
        if args.cmd == "screens":
            return cmd_screens(flow)
        if args.cmd == "draw":
            return cmd_draw(flow, args.out, args.no_screens)
        return cmd_paths(flow, args.out, args.only, args.no_screens)
    except FlowError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
