#!/usr/bin/env python3
"""Board operations in one command each, driven by a board profile (board.json).

    board.py item <item.json> [--check]            creates one item; --check only validates
    board.py epic <epic.json> [--check]            creates one epic; --check only validates
    board.py evidence <evidence.json> [--check]    creates the evidence page of one item's PR
    board.py set <ID> field=value ...              changes fields of one item (or epic) by its human id
    board.py find [--epic ID] [--open] [--title TEXT] [--epics]
    board.py flow <EPIC-ID> --stages stages.json   redraws the epic's flow diagram on its page
    board.py close-check <EPIC-ID>                 says whether every child is done or skipped
    board.py audit --project PAGE | --epic ID [--no-body]   lists what is missing or wrong, changes nothing
    board.py body <ID> <body.md> [--check]         adds text at the end of a page, never over what is there

The profile is the file named by --profile or by the KINGS_BOARD_FILE environment variable; its schema
is in the board skill. Output lines start with `+` created, `~` changed, `=` unchanged, `!` refused or
failed, and the last line is `STATUS: OK` or `STATUS: ERROR`.
"""

import argparse
import importlib.util
import json
import mimetypes
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = ("notion-ntn",)
SET_FIELDS = {"item": ("status", "stage", "pr", "branch", "version", "blocked", "blocked_reason", "parent", "epic",
                       "project", "type", "summary", "priority"),
              "epic": ("status", "summary", "project")}
RELATIONS = {"epic": "epic", "parent": "item", "item": "item"}  # concept -> kind its human id points to
TEXT_LIMIT = 1900
CHILDREN_LIMIT = 100


class BoardError(RuntimeError):
    pass


# Notion through the ntn CLI

def ntn(path, body=None, method=None):
    # A POST that creates is never repeated after a 5xx: Notion may have created the page already.
    creating = (method or ("POST" if body is not None else "GET")) == "POST" and not path.endswith(("/query", "/search"))
    command = ["ntn", "api", path]
    if body is not None:
        command += ["-X", method or "POST", "-d", "@-"]
    elif method:
        command += ["-X", method]
    for attempt in range(4):
        try:
            result = subprocess.run(command, input=json.dumps(body) if body is not None else None,
                                    stdin=subprocess.DEVNULL if body is None else None,
                                    capture_output=True, text=True, timeout=90)
        except FileNotFoundError:
            raise BoardError("the `ntn` CLI is not installed")
        except subprocess.TimeoutExpired:
            raise BoardError(f"{path}: no answer in 90 s (a write may have been applied: check before repeating)")
        try:
            data = json.loads(result.stdout)
        except ValueError:
            data = {"object": "error", "message": (result.stderr or result.stdout).strip()[:300]}
        if data.get("object") != "error":
            time.sleep(0.35)
            return data
        status = data.get("status")
        if creating and status in (500, 502, 503, 504):
            raise BoardError(f"{path}: {data.get('message')} (the page may have been created: look for it before trying again)")
        if status not in (429, 500, 502, 503, 504):
            break
        time.sleep(2 ** attempt)
    raise BoardError(f"{path}: {data.get('message')}")


def rows(source, where=None):
    cursor, found = None, []
    while True:
        body = {"page_size": 100, **({"filter": where} if where else {}), **({"start_cursor": cursor} if cursor else {})}
        data = ntn(f"/v1/data_sources/{source}/query", body)
        found += data["results"]
        if not data.get("has_more"):
            return found
        cursor = data["next_cursor"]


def children(page):
    cursor, found = None, []
    while True:
        data = ntn(f"/v1/blocks/{page}/children?page_size=100" + (f"&start_cursor={cursor}" if cursor else ""))
        found += data["results"]
        if not data.get("has_more"):
            return found
        cursor = data["next_cursor"]


def append(page, blocks, after=None):
    """Adds blocks at the end of a page, or right after one block. The `kids` of a toggle go in a second
    request: Notion refuses this many levels at once."""
    for start in range(0, len(blocks), CHILDREN_LIMIT):
        part = blocks[start:start + CHILDREN_LIMIT]
        body = {"children": [{key: value for key, value in block.items() if key != "kids"} for block in part]}
        if after:
            body["position"] = {"type": "after_block", "after_block": {"id": after}}
        created = ntn(f"/v1/blocks/{page}/children", body, "PATCH")
        if after and created.get("results"):
            after = created["results"][-1]["id"]
        for block, result in zip(part, created.get("results", [])):
            if block.get("kids"):
                append(result["id"], block["kids"])


def upload(name, mime, data):
    result = subprocess.run(["ntn", "files", "create", "--filename", name, "--content-type", mime, "--json"],
                            input=data, capture_output=True, timeout=180)
    return {"type": "file_upload", "file_upload": {"id": json.loads(result.stdout)["id"]}}


# Profile

def load_profile(path):
    if not path:
        raise BoardError("no board profile: pass --profile or set KINGS_BOARD_FILE")
    try:
        profile = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BoardError(f"cannot read the profile {path}: {error}")
    if profile.get("tool") not in TOOLS:
        raise BoardError(f"tool '{profile.get('tool')}' is not implemented; this script supports: {', '.join(TOOLS)}")
    for part in ("epic", "item"):
        for key in ("source", "id_property", "id_prefix", "properties"):
            if not profile.get(part, {}).get(key):
                raise BoardError(f"profile: '{part}.{key}' is missing")
    delivery = profile["item"].get("delivery")
    if delivery and not (delivery.get("heading") and delivery.get("statuses")):
        raise BoardError("profile: 'item.delivery' needs 'heading' and 'statuses'")
    if not isinstance(profile.get("status_map"), dict):
        raise BoardError("profile: 'status_map' is missing")
    return profile


def prop(profile, kind, concept):
    config = profile[kind]["properties"].get(concept)
    if not config:
        raise BoardError(f"the profile has no '{concept}' property for {kind}s")
    return config


def status_class(profile, status):
    """done / in progress / to do / skipped, from the profile's status map."""
    for name, members in profile["status_map"].items():
        if status in members:
            return name
    raise BoardError(f"status '{status}' is not in the profile's status_map")


def is_open(profile, status):
    return status_class(profile, status) not in ("done", "skipped")


# Property values

def chunks(value):
    pieces = [value[i:i + TEXT_LIMIT] for i in range(0, len(value), TEXT_LIMIT)]
    return [{"type": "text", "text": {"content": piece}} for piece in pieces]


def flag(value):
    return value if isinstance(value, bool) else str(value).strip().lower() in ("true", "yes", "1", "on")


def encode(config, value):
    kind = config["type"]
    if kind == "title":
        return {"title": chunks(value)}
    if kind == "rich_text":
        return {"rich_text": chunks(value)}
    if kind in ("select", "status"):
        return {kind: {"name": value} if value else None}
    if kind == "relation":
        return {"relation": [{"id": i} for i in value]}
    if kind == "checkbox":
        return {"checkbox": value}
    if kind == "url":
        return {"url": value or None}
    raise BoardError(f"property type '{kind}' is not supported")


def decode(page, config):
    value = page["properties"][config["name"]]
    kind = config["type"]
    if kind in ("title", "rich_text"):
        return "".join(t["plain_text"] for t in value[kind])
    if kind in ("select", "status"):
        return (value[kind] or {}).get("name", "")
    if kind == "relation":
        return [r["id"] for r in value["relation"]]
    if kind == "checkbox":
        return value["checkbox"]
    if kind == "url":
        return value["url"] or ""
    raise BoardError(f"property type '{kind}' is not supported")


def human_id(profile, kind, page):
    unique = page["properties"][profile[kind]["id_property"]]["unique_id"]
    return f"{unique['prefix'] or profile[kind]['id_prefix']}-{unique['number']}"


def title_of(profile, kind, page):
    return decode(page, prop(profile, kind, "title"))


def lookup(profile, human, kind=None):
    """Page of a human id such as KTK-12. `kind` restricts which base it may belong to."""
    match = re.fullmatch(r"([A-Za-z]+)-(\d+)", str(human).strip())
    if not match:
        raise BoardError(f"'{human}' is not an id like KTK-12")
    prefix = match[1].upper()
    found = next((k for k in ("epic", "item") if profile[k]["id_prefix"].upper() == prefix), None)
    if not found or (kind and found != kind):
        raise BoardError(f"'{human}' is not {'an ' + kind if kind else 'a board'} id (prefixes: "
                         f"{profile['epic']['id_prefix']} epics, {profile['item']['id_prefix']} items)")
    config = profile[found]
    pages = rows(config["source"], {"property": config["id_property"], "unique_id": {"equals": int(match[2])}})
    if len(pages) != 1:
        raise BoardError(f"{human}: {len(pages)} pages found")
    return found, pages[0]


# Creating

def check_value(profile, kind, concept, value):
    config = prop(profile, kind, concept)
    values = config.get("values")
    if values and value and value not in values:
        return f"{concept}: '{value}' is not one of {', '.join(values)}"
    return None


def validate(profile, kind, data, base):
    config = profile[kind]
    known = set(config["properties"]) | {"body", "body_file"}
    errors = [f"missing '{key}'" for key in config.get("required", []) if not data.get(key)]
    errors += [f"unknown field '{key}'" for key in data if key not in known]
    if kind == "evidence" and "status" in data:
        errors.append("status: an evidence is born waiting for the user, who is the only one to approve it")
    for concept, value in data.items():
        if concept in config["properties"] and isinstance(value, str):
            problem = check_value(profile, kind, concept, value)
            if problem:
                errors.append(problem)
    if kind == "item" and "blocked" in data and not isinstance(data["blocked"], (bool, str)):
        errors.append("blocked must be true or false")
    if data.get("body_file") and not (base / data["body_file"]).is_file():
        errors.append(f"body file not found: {data['body_file']}")
    return errors


def open_duplicate(profile, kind, title, epic_id):
    title_config = prop(profile, kind, "title")
    status_config = prop(profile, kind, "status")
    where = {"property": title_config["name"], "title": {"equals": title}}
    for page in rows(profile[kind]["source"], where):
        same_epic = kind == "epic" or decode(page, prop(profile, "item", "epic")) == ([epic_id] if epic_id else [])
        if same_epic and decode(page, title_config) == title and is_open(profile, decode(page, status_config)):
            return page
    return None


def callout(rich, emoji, color, lines):
    return {"type": "callout", "callout": {"rich_text": rich("\n".join(lines)), "color": f"{color}_background",
                                           "icon": {"type": "emoji", "emoji": emoji}}}


def installed_converters():
    """notion_blocks.py of every installed kings-general, the newest version first."""
    try:
        plugins = json.loads((Path.home() / ".claude/plugins/installed_plugins.json").read_text()).get("plugins", {})
    except (OSError, ValueError):
        return []
    found = []
    for name, entries in plugins.items():
        if name.split("@")[0] != "kings-general":
            continue
        for entry in entries:
            version = tuple(int(n) if n.isdigit() else 0 for n in re.split(r"[.+-]", str(entry.get("version", ""))))
            found.append((version, Path(entry.get("installPath", "")) / "skills/notion-manage/scripts/notion_blocks.py"))
    return [path for _, path in sorted(found, key=lambda pair: pair[0], reverse=True)]


def converter():
    """The kings-general notion_blocks.py; None (after a warning) means plain paragraphs."""
    candidates = [os.environ.get("NOTION_BLOCKS", ""),
                  str(HERE.parents[3] / "kings-general/skills/notion-manage/scripts/notion_blocks.py"),
                  *map(str, installed_converters())]
    for path in candidates:
        if path and Path(path).is_file():
            spec = importlib.util.spec_from_file_location("notion_blocks", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    print("! kings-general is not installed: the body goes as plain paragraphs, with no tables, headings or toggles")
    return None


def closing(lines, start):
    """Index of the `</details>` that closes the `<details>` at `start`; one inside a code block doesn't count."""
    depth, fenced = 0, False
    for index in range(start, len(lines)):
        line = lines[index].strip()
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced:
            depth += line.startswith("<details>")
            depth -= line.endswith("</details>")
            if depth == 0:
                return index
    raise BoardError(f"body: <details> without </details>: {lines[start].strip()}")


def toggle(module, base, inside):
    match = re.match(r"\s*<summary>(##\s+)?(.+?)</summary>\s*", inside)
    if not match:
        raise BoardError("body: <details> needs a <summary>title</summary>")
    title = {"rich_text": chunks(match[2])}
    block = {"type": "heading_2", "heading_2": {**title, "is_toggleable": True}} if match[1] else \
        {"type": "toggle", "toggle": title}
    return {**block, "kids": body_blocks(inside[match.end():], module, base)}


def picture(base, caption, source):
    shown = {"caption": chunks(caption) if caption else []}
    if re.match(r"https?://", source):
        return {"type": "image", "image": {"type": "external", "external": {"url": source}, **shown}}
    path = Path(base) / source
    if not path.is_file():
        raise BoardError(f"body: image not found: {source}")
    if not (mimetypes.guess_type(path.name)[0] or "").startswith("image/"):
        raise BoardError(f"body: not an image: {source}")
    return {"type": "image", "local": str(path), "image": shown}


def gallery(pictures):
    """Two pictures a row; one alone takes the whole width."""
    if len(pictures) == 1:
        return pictures
    empty = {"type": "paragraph", "paragraph": {"rich_text": []}}
    pairs = [(pictures[i:i + 2] + [empty])[:2] for i in range(0, len(pictures), 2)]
    return [{"type": "column_list", "column_list": {"children": [
        {"type": "column", "column": {"children": [item]}} for item in pair]}} for pair in pairs]


def side(module, base, inside):
    """A picture on the left and what it shows on the right."""
    shown, *told = body_blocks(inside, module, base) or [{}]
    if shown.get("type") != "image" or not told:
        raise BoardError("body: <side> needs one picture first, then its text")
    if any("kids" in block or block["type"] in ("table", "column_list") for block in told):
        raise BoardError("body: <side> takes plain text and lists, not tables, toggles or more pictures side by side")
    return {"type": "column_list", "column_list": {"children": [
        {"type": "column", "column": {"children": children}} for children in ([shown], told)]}}


def with_uploads(value):
    """Copies the blocks, sending each local picture to Notion."""
    if isinstance(value, list):
        return [with_uploads(item) for item in value]
    if not isinstance(value, dict):
        return value
    if "local" not in value:
        return {key: with_uploads(item) for key, item in value.items()}
    path = Path(value["local"])
    try:
        sent = upload(path.name, mimetypes.guess_type(path.name)[0], path.read_bytes())
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise BoardError(f"could not upload {path.name}, nothing was created: {error}")
    return {"type": "image", "image": {**sent, **value["image"]}}


def body_blocks(markdown, module=None, base="."):
    """Markdown into blocks; what a card takes beyond plain markdown is in references/card-body.md."""
    module = module if module is not None else converter()
    rich = module.rich if module else chunks
    blocks, plain, lines = [], [], markdown.splitlines()
    image = re.compile(r"!\[(.*?)\]\((.+)\)")

    def flush():
        text = "\n".join(plain).strip()
        plain.clear()
        if not text:
            return
        if module:
            blocks.extend(module.blocks(text))
        else:
            blocks.extend({"type": "paragraph", "paragraph": {"rich_text": chunks(line)}}
                          for line in text.splitlines() if line.strip())

    index = 0
    while index < len(lines):
        line = lines[index].strip()
        opening = re.fullmatch(r">\s*\[!(\S+)\s+([a-z]+)\]", line)
        todo = re.fullmatch(r"- \[([ xX])\] (.+)", line)
        if not (opening or todo or line.startswith(("```", "<details>")) or line == "<side>" or image.fullmatch(line)):
            plain.append(lines[index])
            index += 1
            continue
        flush()
        if opening:
            inner, index = [], index + 1
            while index < len(lines) and lines[index].strip().startswith(">"):
                inner.append(re.sub(r"^>\s?", "", lines[index].strip()))
                index += 1
            blocks.append(callout(rich, opening[1], opening[2], inner))
        elif todo:
            blocks.append({"type": "to_do", "to_do": {"rich_text": rich(todo[2]), "checked": todo[1] != " "}})
            index += 1
        elif line.startswith("```"):
            end = next((i for i in range(index + 1, len(lines)) if lines[i].strip() == "```"), None)
            if end is None:
                raise BoardError("body: code block without its closing ```")
            blocks.append({"type": "code", "code": {"language": line[3:].strip() or "plain text",
                                                    "rich_text": chunks("\n".join(lines[index + 1:end]))}})
            index = end + 1
        elif line.startswith("<details>"):
            end = closing(lines, index)
            inside = "\n".join(lines[index:end + 1]).strip()
            blocks.append(toggle(module, base, inside[len("<details>"):-len("</details>")]))
            index = end + 1
        elif line == "<side>":
            end = next((i for i in range(index + 1, len(lines)) if lines[i].strip() == "</side>"), None)
            if end is None:
                raise BoardError("body: <side> without </side>")
            blocks.append(side(module, base, "\n".join(lines[index + 1:end])))
            index = end + 1
        else:
            pictures = []
            while index < len(lines) and (found := image.fullmatch(lines[index].strip())):
                pictures.append(picture(base, found[1], found[2]))
                index += 1
            blocks += gallery(pictures)
    flush()
    return blocks


def body_notes(blocks):
    """What keeps a card from being ready, said without refusing it."""
    icons = [block["callout"]["icon"]["emoji"] for block in blocks if block["type"] == "callout"]
    if "✅" not in icons:
        print('!  the body has no "done when" callout (✅): nobody can tell when the card is finished')
    if icons.count("❓"):
        print(f"!  {icons.count('❓')} open question(s): the card is not ready to start")


def project_icon(project):
    """The icon of the project's page, ready for a new page. An uploaded image has a temporary URL: upload it again."""
    icon = ntn(f"/v1/pages/{project}").get("icon") if project else None
    if not icon:
        return None
    kind = icon["type"]
    if kind == "custom_emoji":
        return {"type": kind, kind: {"id": icon[kind]["id"]}}
    if kind != "file":
        return {"type": kind, kind: icon[kind]}
    try:
        with urllib.request.urlopen(icon["file"]["url"], timeout=60) as answer:
            image, mime = answer.read(), answer.headers.get_content_type()
        return upload("icon" + (mimetypes.guess_extension(mime) or ".png"), mime, image)
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise BoardError(f"could not copy the project's icon, nothing was created: {error}")


def create(profile, kind, file, check):
    if kind not in profile:
        raise BoardError(f"profile: this board has no '{kind}' base")
    path = Path(file)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BoardError(f"cannot read {file}: {error}")
    errors = validate(profile, kind, data, path.parent)
    if errors:
        raise BoardError("\n".join(errors))
    config = profile[kind]
    values, project = {}, None
    for concept, setting in config["properties"].items():
        value = data.get(concept, setting.get("default"))
        if value in (None, ""):
            continue
        if concept in RELATIONS and kind != "epic":
            page = lookup(profile, value, RELATIONS[concept])[1]
            if kind == "evidence":
                project = next(iter(decode(page, prop(profile, "item", "project"))), None)
            value = [page["id"]]
        elif setting["type"] == "relation":
            value = [value]
        elif setting["type"] == "checkbox":
            value = flag(value)
        values[concept] = value
    epic_id = values.get("epic", [None])[0]
    twin = None if kind == "evidence" else open_duplicate(profile, kind, data["title"], epic_id)
    if twin:
        raise BoardError(f"already exists, open: {human_id(profile, kind, twin)} | "
                         f"{decode(twin, prop(profile, kind, 'status'))} | {data['title']}\n{twin['url']}")
    blocks = []
    if data.get("body_file") or data.get("body"):
        text = (path.parent / data["body_file"]).read_text(encoding="utf-8") if data.get("body_file") else data["body"]
        blocks = body_blocks(text, base=path.parent)
        if kind == "item":
            body_notes(blocks)
    if check:
        print(f"=  {kind} ok: {data['title']} ({len(blocks)} body blocks)")
        return
    properties = {config["properties"][c]["name"]: encode(config["properties"][c], v) for c, v in values.items()}
    body = {"parent": {"type": "data_source_id", "data_source_id": config["source"]}, "properties": properties}
    blocks = with_uploads(blocks)
    icon = project_icon(project or values.get("project", [None])[0])
    if icon:
        body["icon"] = icon
    page = ntn("/v1/pages", body)
    print(f"+  {human_id(profile, kind, page)} | {data['title']} | {page['url']}")
    if blocks:
        append(page["id"], blocks)


# Changing and reading

def parse_pairs(pairs):
    fields = {}
    for pair in pairs:
        name, sign, value = pair.partition("=")
        if not sign or not name:
            raise BoardError(f"'{pair}' is not field=value")
        fields[name.strip()] = value
    return fields


def set_fields(profile, human, pairs):
    kind, page = lookup(profile, human)
    fields = parse_pairs(pairs)
    config = profile[kind]
    label = f"{human_id(profile, kind, page)} | {title_of(profile, kind, page)}"
    changes, payload, wanted = [], {}, {}
    for concept, raw in fields.items():
        if concept not in SET_FIELDS[kind]:
            raise BoardError(f"{kind}s accept only: {', '.join(SET_FIELDS[kind])} (got '{concept}')")
        setting = prop(profile, kind, concept)
        problem = check_value(profile, kind, concept, raw)
        if problem:
            raise BoardError(problem)
        if setting["type"] == "relation":
            if concept in RELATIONS:
                raw = lookup(profile, raw, RELATIONS[concept])[1]["id"] if raw else ""
            value = [page_id(raw)] if raw else []
        elif setting["type"] == "checkbox":
            value = flag(raw)
        else:
            value = raw
        old = decode(page, setting)
        if old != value:
            changes.append(f"{concept}: {old if old != [] else '-'} -> {raw or '-'}")
            payload[setting["name"]] = encode(setting, value)
            wanted[concept] = (setting, value)
    body = {"properties": payload}
    if fields.get("project") and not page.get("icon"):
        icon = project_icon(page_id(fields["project"]))
        if icon:
            body["icon"] = icon
            changes.append("icon: - -> the project's")
    if not changes:
        print(f"=  {label} | no change")
        return
    updated = ntn(f"/v1/pages/{page['id']}", body, "PATCH")
    for concept, (setting, value) in wanted.items():
        if decode(updated, setting) != value:
            raise BoardError(f"{label}: '{concept}' did not stick after writing")
    print(f"~  {label} | " + "; ".join(changes))


def page_id(value):
    """A page id with its dashes, so that it compares equal to what the API returns."""
    digits = value.replace("-", "").lower()
    return "-".join((digits[:8], digits[8:12], digits[12:16], digits[16:20], digits[20:])) \
        if re.fullmatch(r"[0-9a-f]{32}", digits) else value


def find(profile, epic, only_open, title, epics):
    kind = "epic" if epics else "item"
    filters = []
    if epic:
        filters.append({"property": prop(profile, "item", "epic")["name"],
                        "relation": {"contains": lookup(profile, epic, "epic")[1]["id"]}})
    if title:
        filters.append({"property": prop(profile, kind, "title")["name"], "title": {"contains": title}})
    where = {"and": filters} if len(filters) > 1 else (filters[0] if filters else None)
    for page in rows(profile[kind]["source"], where):
        status = decode(page, prop(profile, kind, "status"))
        if only_open and not is_open(profile, status):
            continue
        columns = [human_id(profile, kind, page), status]
        if kind == "item":
            columns.append(decode(page, prop(profile, "item", "stage")))
        print(" | ".join(columns + [title_of(profile, kind, page)]))


def epic_items(profile, epic):
    _, page = lookup(profile, epic, "epic")
    where = {"property": prop(profile, "item", "epic")["name"], "relation": {"contains": page["id"]}}
    return page, rows(profile["item"]["source"], where)


def close_check(profile, epic):
    page, items = epic_items(profile, epic)
    label = f"{human_id(profile, 'epic', page)} | {title_of(profile, 'epic', page)}"
    still_open = [i for i in items if is_open(profile, decode(i, prop(profile, "item", "status")))]
    ideas = [i for i in still_open if is_idea(profile, i)]
    pending = [i for i in still_open if i not in ideas]
    for item in ideas:
        print(f"=  {human_id(profile, 'item', item)} | {title_of(profile, 'item', item)} | an idea for later: "
              "doesn't hold the epic")
    for item in pending:
        print(f"!  {human_id(profile, 'item', item)} | {decode(item, prop(profile, 'item', 'status'))} | "
              f"{title_of(profile, 'item', item)}")
    if pending:
        print(f"=  {label} | {len(pending)} of {len(items)} children not done or skipped: keep it open")
    elif items:
        rest = f", {len(ideas)} for later" if ideas else ""
        print(f"+  {label} | {len(items) - len(ideas)} children done or skipped{rest}: "
              "closing waits for the user's confirmation")
    else:
        print(f"=  {label} | no children")


# Reviewing what exists

def is_idea(profile, item):
    """An item of a type that the profile keeps linked to an epic without any commitment to do it."""
    types = profile["item"].get("optional_types")
    return bool(types) and decode(item, prop(profile, "item", "type")) in types


def has_content(blocks):
    empty_without_text = ("paragraph", "heading_1", "heading_2", "heading_3")
    return any(block["type"] != "divider" and (block["type"] not in empty_without_text or plain(block).strip())
               for block in blocks)


def same(text):
    """Text ready to compare: an accent typed as one character or as two is the same word."""
    return unicodedata.normalize("NFC", text).strip().lower()


def headings(blocks):
    return {same(plain(block)) for block in blocks if block["type"].startswith("heading_")}


def group_of(profile, kind, page):
    """Status class of a page, or None when its status is not in the profile's status map."""
    try:
        return status_class(profile, decode(page, prop(profile, kind, "status")))
    except BoardError:
        return None


def missing(profile, kind, page, concepts):
    """`no <concept>` for each of the concepts that the base has and the page left empty."""
    known = profile[kind]["properties"]
    return [f"no {concept}" for concept in concepts if concept in known and not decode(page, known[concept])]


def item_problems(profile, item, epics, read_body):
    """What is missing or contradictory in one item, from its fields and, when asked, its page."""
    known = profile["item"]["properties"]
    problems = missing(profile, "item", item, ("summary", "type", "project"))
    if not item.get("icon"):
        problems.append("no icon")
    group = group_of(profile, "item", item)
    if group is None:
        problems.append("its status is not in the profile's status_map")
    project = decode(item, known["project"]) if "project" in known else []
    for epic in epics:
        name = human_id(profile, "epic", epic)
        owner = decode(epic, prop(profile, "epic", "project")) if "project" in profile["epic"]["properties"] else []
        if owner and project and not set(owner) & set(project):
            problems.append(f"project is not the one of {name}")
        if group in ("to do", "in progress") and not is_idea(profile, item) \
                and group_of(profile, "epic", epic) in ("done", "skipped"):
            problems.append(f"open, but {name} is closed")
    if read_body and group in ("done", "in progress"):
        blocks = children(item["id"])
        delivery = profile["item"].get("delivery") or {}
        if not has_content(blocks):
            problems.append("empty page")
        elif decode(item, prop(profile, "item", "status")) in delivery.get("statuses", []) \
                and same(delivery["heading"]) not in headings(blocks):
            problems.append(f"no '{delivery['heading']}' section")
    return problems


def epic_problems(profile, epic, items, read_body):
    problems = missing(profile, "epic", epic, ("summary", "project"))
    if not epic.get("icon"):
        problems.append("no icon")
    group = group_of(profile, "epic", epic)
    if group is None:
        problems.append("its status is not in the profile's status_map")
    committed = [i for i in items if not is_idea(profile, i)]
    if group in ("to do", "in progress") and committed \
            and all(group_of(profile, "item", i) in ("done", "skipped") for i in committed):
        problems.append("open, with every child done or skipped")
    if read_body and group in ("done", "in progress") and not has_content(children(epic["id"])):
        problems.append("empty page")
    return problems


def audit(profile, project, epic, read_body):
    """Read only: one line per epic or item with something missing or wrong, printed as it is found."""
    link = prop(profile, "item", "epic")
    if epic is not None:
        page, items = epic_items(profile, epic)
        epics = [page]
    else:
        target = page_id(project)
        epics, items = (rows(profile[kind]["source"], {"property": prop(profile, kind, "project")["name"],
                                                       "relation": {"contains": target}}) for kind in ("epic", "item"))
        if not epics and not items:
            raise BoardError(f"no epic or item in the project {project}: check the page id")
        # An item in the wrong project is only found through its epic.
        known, ours = {i["id"] for i in items}, {e["id"] for e in epics}
        items += [i for i in rows(profile["item"]["source"], {"property": link["name"],
                                                              "relation": {"is_not_empty": True}})
                  if i["id"] not in known and ours & set(decode(i, link))]
    by_id, wrong = {e["id"]: e for e in epics}, 0

    def report(kind, page, problems):
        if problems:
            print(f"!  {human_id(profile, kind, page)} | {decode(page, prop(profile, kind, 'status')) or '-'} | "
                  f"{title_of(profile, kind, page)} | {'; '.join(problems)} | {page['url']}", flush=True)
        return bool(problems)

    for one in epics:
        own = [i for i in items if one["id"] in decode(i, link)]
        wrong += report("epic", one, epic_problems(profile, one, own, read_body))
    for item in items:
        for other in decode(item, link):
            if other not in by_id:
                by_id[other] = ntn(f"/v1/pages/{other}")
        wrong += report("item", item, item_problems(profile, item, [by_id[e] for e in decode(item, link)], read_body))
    print(f"=  {len(epics)} epics and {len(items)} items read, {wrong} with something to look at")


def add_body(profile, human, file, check):
    """Adds markdown at the end of an existing page. What is already there is never touched."""
    kind, page = lookup(profile, human)
    label = f"{human_id(profile, kind, page)} | {title_of(profile, kind, page)}"
    path = Path(file)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        raise BoardError(f"cannot read {file}: {error}")
    blocks = body_blocks(text, base=path.parent)
    if not blocks:
        raise BoardError(f"{file} has no text")
    before = children(page["id"])
    titles = {same(line.lstrip("#")) for line in text.splitlines() if re.match(r"#{1,4} ", line)}
    twice = headings(before) & (titles | headings(blocks_as_read(blocks)))
    if twice:
        raise BoardError(f"{label}: the page already has the section {', '.join(sorted(twice))}; nothing was added")
    if check:
        print(f"=  {label} | ok to add {len(blocks)} blocks after the {len(before)} there")
        return
    ready = with_uploads(blocks)
    try:
        append(page["id"], ready)
    except BoardError as error:
        there = len(children(page["id"])) - len(before)
        raise BoardError(f"{label}: stopped midway, {there} of {len(blocks)} blocks were added; read the page and "
                         f"finish or remove them before trying again\n{error}")
    after = children(page["id"])
    if [b["id"] for b in after[:len(before)]] != [b["id"] for b in before] or len(after) != len(before) + len(blocks):
        raise BoardError(f"{label}: the page does not have what was sent; read it before trying again")
    print(f"~  {label} | {len(blocks)} blocks added | {page['url']}")


def blocks_as_read(blocks):
    """Blocks about to be sent, with the `plain_text` the API returns, so both sides compare alike."""
    return [{"type": b["type"], b["type"]: {"rich_text": [{"plain_text": t["text"]["content"]}
                                                          for t in b[b["type"]].get("rich_text", [])]}}
            for b in blocks if b["type"].startswith("heading_")]


# Flow diagram

def load_flow():
    spec = importlib.util.spec_from_file_location("flow", HERE / "flow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def flow_input(profile, items, layout):
    """Stages and edges from the file; cards from the epic's items, statuses through the status map."""
    stages = [dict(s) for s in layout.get("stages", [])]
    names = {}
    for stage in stages:
        names[stage["id"]] = stage["id"]
        names.setdefault(stage["label"], stage["id"])
    cards, skipped, lost = [], {}, []
    for item in items:
        stage = decode(item, prop(profile, "item", "stage"))
        klass = status_class(profile, decode(item, prop(profile, "item", "status")))
        number = human_id(profile, "item", item)
        if stage not in names:
            lost.append(f"{number} | stage '{stage or '-'}' matches no stage of the file")
            continue
        skipped.setdefault(names[stage], []).append(klass == "skipped")
        cards.append({"id": number, "stage": names[stage], "status": klass})
    for stage in stages:
        flags = skipped.get(stage["id"], [])
        if flags and all(flags):
            stage["skipped"] = True
    live = [c for c in cards if c["status"] != "skipped"
            or all(c2["status"] == "skipped" for c2 in cards if c2["stage"] == c["stage"])]
    return {"stages": stages, "edges": layout.get("edges", []), "cards": live}, lost


def plain(block):
    return "".join(t["plain_text"] for t in block[block["type"]].get("rich_text", []))


def store_flow(profile, page_id, mermaid):
    """Replaces the mermaid block under the flow heading (creating either when missing); nothing else moves."""
    heading, language = profile["flow"]["heading"], profile["flow"].get("language", "mermaid")
    code = {"type": "code", "code": {"language": language, "rich_text": chunks(mermaid)}}
    blocks = children(page_id)
    for index, block in enumerate(blocks):
        if not (block["type"].startswith("heading_") and plain(block) == heading):
            continue
        for later in blocks[index + 1:]:
            if later["type"].startswith("heading_"):
                break
            if later["type"] == "code" and later["code"]["language"] == language:
                if plain(later) == mermaid:
                    return "="
                ntn(f"/v1/blocks/{later['id']}", {"code": {"language": language, "rich_text": chunks(mermaid)}},
                    "PATCH")
                return "~"
        append(page_id, [code], after=block["id"])
        return "+"
    append(page_id, [{"type": "heading_2", "heading_2": {"rich_text": chunks(heading)}}, code])
    return "+"


def flow(profile, epic, stages_file):
    try:
        layout = json.loads(Path(stages_file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BoardError(f"cannot read {stages_file}: {error}")
    page, items = epic_items(profile, epic)
    data, lost = flow_input(profile, items, layout)
    for line in lost:
        print(f"!  {line}")
    try:
        mermaid = load_flow().render(data)
    except (ValueError, KeyError) as error:
        raise BoardError(f"flow: {error}")
    mark = store_flow(profile, page["id"], mermaid)
    print(f"{mark}  {human_id(profile, 'epic', page)} | flow of {len(data['cards'])} cards | {page['url']}")


# Command line

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", default=os.environ.get("KINGS_BOARD_FILE"))
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("item", "epic", "evidence"):
        one = commands.add_parser(name)
        one.add_argument("file")
        one.add_argument("--check", action="store_true")
    one = commands.add_parser("set")
    one.add_argument("id")
    one.add_argument("pairs", nargs="+")
    one = commands.add_parser("find")
    one.add_argument("--epic")
    one.add_argument("--open", action="store_true")
    one.add_argument("--title")
    one.add_argument("--epics", action="store_true")
    one = commands.add_parser("flow")
    one.add_argument("id")
    one.add_argument("--stages", required=True)
    commands.add_parser("close-check").add_argument("id")
    one = commands.add_parser("audit")
    scope = one.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project")
    scope.add_argument("--epic")
    one.add_argument("--no-body", action="store_true")
    one = commands.add_parser("body")
    one.add_argument("id")
    one.add_argument("file")
    one.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        profile = load_profile(args.profile)
        if args.command in ("item", "epic", "evidence"):
            create(profile, args.command, args.file, args.check)
        elif args.command == "set":
            set_fields(profile, args.id, args.pairs)
        elif args.command == "find":
            find(profile, args.epic, args.open, args.title, args.epics)
        elif args.command == "flow":
            flow(profile, args.id, args.stages)
        elif args.command == "audit":
            audit(profile, args.project, args.epic, not args.no_body)
        elif args.command == "body":
            add_body(profile, args.id, args.file, args.check)
        else:
            close_check(profile, args.id)
    except (BoardError, KeyError) as error:
        for line in str(error).splitlines():
            print(f"!  {line}")
        print("STATUS: ERROR")
        return 1
    print("STATUS: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
