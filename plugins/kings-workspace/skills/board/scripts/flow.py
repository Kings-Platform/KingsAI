#!/usr/bin/env python3
"""Prints the Mermaid flowchart of an epic from JSON on stdin (or a file path argument).

Input:
  stages: [{id, label, kind?: "stage"|"decision", skipped?: bool, status?: str}]
  edges:  [{from, to, label?}]
  cards:  [{id, stage, status}]

A stage's status comes from its cards: all done -> done, any in progress -> in progress,
none started -> to do. A skipped stage is dashed. A stage without cards (a decision, for
instance) can carry its own "status".
"""
import json
import re
import sys

DONE, DOING, TODO, SKIPPED = "done", "in progress", "to do", "skipped"

CLASSES = {
    DONE: "fill:#d4edda,stroke:#2e7d32,color:#1b5e20",
    DOING: "fill:#d6e9ff,stroke:#1565c0,color:#0d47a1",
    TODO: "fill:#eeeeee,stroke:#757575,color:#424242",
    SKIPPED: "fill:#ffffff,stroke:#9e9e9e,color:#757575,stroke-dasharray: 5 5",
}
CLASS_NAMES = {DONE: "done", DOING: "doing", TODO: "todo", SKIPPED: "skipped"}

_STATUS_ALIASES = {
    "done": DONE, "closed": DONE, "complete": DONE, "completed": DONE,
    "in progress": DOING, "in_progress": DOING, "doing": DOING, "review": DOING,
}
_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def normalize(status):
    """Maps a board status to done / in progress / to do (anything unknown is to do)."""
    return _STATUS_ALIASES.get(str(status).strip().lower(), TODO)


def stage_status(stage, cards):
    """Derives a stage's status from its cards."""
    if stage.get("skipped"):
        return SKIPPED
    statuses = [normalize(c.get("status", "")) for c in cards]
    if not statuses:
        return normalize(stage["status"]) if "status" in stage else TODO
    if all(s == DONE for s in statuses):
        return DONE
    if any(s in (DONE, DOING) for s in statuses):
        return DOING
    return TODO


def _text(value):
    return str(value).replace('"', "'").replace("\n", " ")


def _node(stage, cards):
    label = _text(stage["label"])
    if cards:
        label += "<br/>" + ", ".join(_text(c["id"]) for c in cards)
    sid = stage["id"]
    if stage.get("kind") == "decision":
        return f'  {sid}{{"{label}"}}'
    return f'  {sid}["{label}"]'


def render(data):
    stages = data.get("stages", [])
    ids = [s["id"] for s in stages]
    for sid in ids:
        if not _ID.match(sid):
            raise ValueError(f"invalid stage id: {sid!r}")
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate stage id")
    by_stage = {sid: [] for sid in ids}
    for card in data.get("cards", []):
        if card["stage"] not in by_stage:
            raise ValueError(f"card {card['id']} points to unknown stage {card['stage']!r}")
        by_stage[card["stage"]].append(card)

    lines = ["flowchart LR"]
    lines += [_node(s, by_stage[s["id"]]) for s in stages]
    for edge in data.get("edges", []):
        for end in (edge["from"], edge["to"]):
            if end not in by_stage:
                raise ValueError(f"edge points to unknown stage {end!r}")
        arrow = f' -- {_text(edge["label"])} -->' if edge.get("label") else " -->"
        lines.append(f'  {edge["from"]}{arrow} {edge["to"]}')
    for status, style in CLASSES.items():
        lines.append(f"  classDef {CLASS_NAMES[status]} {style}")
    for stage in stages:
        status = stage_status(stage, by_stage[stage["id"]])
        lines.append(f'  class {stage["id"]} {CLASS_NAMES[status]}')
    return "\n".join(lines)


def main(argv):
    raw = open(argv[1]).read() if len(argv) > 1 else sys.stdin.read()
    try:
        print(render(json.loads(raw)))
    except (ValueError, KeyError) as error:
        sys.exit(f"flow.py: {error}")


if __name__ == "__main__":
    main(sys.argv)
