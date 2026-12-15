import importlib.util
import io
import json
import pathlib
import re
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

SCRIPT = (
    pathlib.Path(__file__).resolve().parents[1]
    / "plugins/kings-workspace/skills/board/scripts/board.py"
)
spec = importlib.util.spec_from_file_location("board", SCRIPT)
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)

PROFILE = {
    "tool": "notion-ntn",
    "epic": {
        "source": "EPICS", "id_property": "ID", "id_prefix": "FT", "required": ["title", "project", "summary"],
        "properties": {
            "title": {"name": "Name", "type": "title"},
            "status": {"name": "Status", "type": "status", "default": "Backlog",
                       "values": ["Backlog", "Doing", "Done", "Dropped"]},
            "project": {"name": "Project", "type": "relation"},
            "summary": {"name": "Goal", "type": "rich_text"},
        },
    },
    "item": {
        "source": "ITEMS", "id_property": "ID", "id_prefix": "KTK", "required": ["title", "type", "project", "summary"],
        "properties": {
            "title": {"name": "Name", "type": "title"},
            "type": {"name": "Type", "type": "select", "values": ["Task", "Bug"]},
            "status": {"name": "Status", "type": "status", "default": "Backlog",
                       "values": ["Backlog", "Doing", "Review", "Done", "Dropped"]},
            "stage": {"name": "Stage", "type": "rich_text"},
            "epic": {"name": "Epic", "type": "relation"},
            "project": {"name": "Project", "type": "relation"},
            "parent": {"name": "Parent", "type": "relation"},
            "blocked": {"name": "Blocked", "type": "checkbox"},
            "blocked_reason": {"name": "Reason", "type": "rich_text"},
            "pr": {"name": "PR", "type": "url"},
            "summary": {"name": "Summary", "type": "rich_text"},
        },
    },
    "status_map": {"done": ["Done"], "in progress": ["Doing", "Review"], "to do": ["Backlog"],
                   "skipped": ["Dropped"]},
    "flow": {"heading": "Flow", "language": "mermaid"},
}


def text(value):
    return [{"plain_text": value}] if value else []


def item_page(number, title, status="Backlog", epic=None, stage=""):
    return {"id": f"item-{number}", "url": f"https://n/{number}", "properties": {
        "ID": {"unique_id": {"prefix": "KTK", "number": number}},
        "Name": {"title": text(title)}, "Type": {"select": {"name": "Task"}},
        "Status": {"status": {"name": status}}, "Stage": {"rich_text": text(stage)},
        "Epic": {"relation": [{"id": epic}] if epic else []}, "Project": {"relation": []},
        "Parent": {"relation": []}, "Blocked": {"checkbox": False}, "Reason": {"rich_text": []},
        "PR": {"url": None}, "Summary": {"rich_text": []}}}


def epic_page(number, title, status="Backlog"):
    return {"id": f"epic-{number}", "url": f"https://n/e{number}", "properties": {
        "ID": {"unique_id": {"prefix": "FT", "number": number}}, "Name": {"title": text(title)},
        "Status": {"status": {"name": status}}, "Project": {"relation": []}, "Goal": {"rich_text": []}}}


class Fake:
    """Stands in for ntn(): answers queries from `tables` and records every call."""

    def __init__(self, tables=None, blocks=None):
        self.tables, self.blocks, self.calls = tables or {}, blocks or [], []

    def __call__(self, path, body=None, method=None):
        self.calls.append((method or ("POST" if body is not None else "GET"), path, body))
        query = re.fullmatch(r"/v1/data_sources/(\w+)/query", path)
        if query:
            return {"results": self.select(query[1], body.get("filter")), "has_more": False}
        if path == "/v1/pages":
            return {"id": "new", "url": "https://n/new", "properties": {
                "ID": {"unique_id": {"prefix": "KTK", "number": 99}}}}
        if path.startswith("/v1/pages/"):
            found = next((p for t in self.tables.values() for p in t if p["id"] == path.split("/")[-1]), {})
            page = json.loads(json.dumps(found))
            if body is None:
                return page
            for name, value in body["properties"].items():
                kind = next(iter(value))
                if kind in ("rich_text", "title"):
                    page["properties"][name] = {kind: [{"plain_text": "".join(c["text"]["content"] for c in value[kind])}]}
                else:
                    page["properties"][name] = value
            return page
        if path.startswith("/v1/blocks/") and "/children" in path and method != "PATCH":
            return {"results": self.blocks, "has_more": False}
        return {"results": [{"id": "created"}]}

    def select(self, source, where):
        pages = self.tables.get(source, [])
        return [p for p in pages if self.matches(p, where)]

    def matches(self, page, where):
        if not where:
            return True
        if "and" in where:
            return all(self.matches(page, w) for w in where["and"])
        name = where["property"]
        if "unique_id" in where:
            return page["properties"][name]["unique_id"]["number"] == where["unique_id"]["equals"]
        if "title" in where:
            joined = "".join(t["plain_text"] for t in page["properties"][name]["title"])
            return joined == where["title"]["equals"] if "equals" in where["title"] else where["title"]["contains"] in joined
        if "relation" in where:
            if "is_not_empty" in where["relation"]:
                return bool(page["properties"][name]["relation"])
            return where["relation"]["contains"] in [r["id"] for r in page["properties"][name]["relation"]]
        return True

    def writes(self):
        return [c for c in self.calls if c[0] in ("POST", "PATCH", "DELETE") and "/query" not in c[1]]


def run(fake, *argv, profile=PROFILE):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(profile, handle)
    out = io.StringIO()
    with mock.patch.object(board, "ntn", fake), redirect_stdout(out):
        code = board.main(["--profile", handle.name, *argv])
    return code, out.getvalue()


def write_json(data):
    handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(data, handle)
    handle.close()
    return handle.name


ITEM = {"title": "New thing", "type": "Task", "summary": "s", "project": "proj-1", "epic": "FT-1", "stage": "s3"}


class ProfileTests(unittest.TestCase):
    def test_unknown_tool_fails_clearly(self):
        code, out = run(Fake(), "find", profile={**PROFILE, "tool": "jira"})
        self.assertEqual(code, 1)
        self.assertIn("'jira' is not implemented", out)
        self.assertTrue(out.rstrip().endswith("STATUS: ERROR"))

    def test_missing_profile(self):
        with mock.patch.dict("os.environ", {}, clear=True), redirect_stdout(io.StringIO()) as out:
            code = board.main(["find"])
        self.assertEqual(code, 1)
        self.assertIn("no board profile", out.getvalue())


class StatusTests(unittest.TestCase):
    def test_status_map(self):
        self.assertEqual(board.status_class(PROFILE, "Review"), "in progress")
        self.assertEqual(board.status_class(PROFILE, "Dropped"), "skipped")
        self.assertTrue(board.is_open(PROFILE, "Backlog"))
        self.assertFalse(board.is_open(PROFILE, "Done"))

    def test_unmapped_status_raises(self):
        with self.assertRaises(board.BoardError):
            board.status_class(PROFILE, "Mystery")


class CreateTests(unittest.TestCase):
    def tables(self, *items):
        return {"EPICS": [epic_page(1, "Epic one")], "ITEMS": list(items)}

    def test_check_rejects_bad_values_without_writing(self):
        fake = Fake(self.tables())
        bad = {"title": "x", "type": "Nope", "status": "Mystery", "wat": 1}
        code, out = run(fake, "item", write_json(bad), "--check")
        self.assertEqual(code, 1)
        for part in ("missing 'summary'", "missing 'project'", "unknown field 'wat'", "type: 'Nope'", "status: 'Mystery'"):
            self.assertIn(part, out)
        self.assertEqual(fake.writes(), [])

    def test_check_ok_writes_nothing(self):
        fake = Fake(self.tables())
        code, out = run(fake, "item", write_json(ITEM), "--check")
        self.assertEqual(code, 0)
        self.assertEqual(fake.writes(), [])

    def test_item_payload(self):
        fake = Fake(self.tables())
        code, out = run(fake, "item", write_json(ITEM))
        self.assertEqual(code, 0, out)
        self.assertIn("+  KTK-99 | New thing", out)
        _, _, body = next(c for c in fake.calls if c[1] == "/v1/pages")
        self.assertEqual(body["parent"], {"type": "data_source_id", "data_source_id": "ITEMS"})
        props = body["properties"]
        self.assertEqual(props["Epic"], {"relation": [{"id": "epic-1"}]})
        self.assertEqual(props["Project"], {"relation": [{"id": "proj-1"}]})
        self.assertEqual(props["Status"], {"status": {"name": "Backlog"}})
        self.assertEqual(props["Type"], {"select": {"name": "Task"}})
        self.assertEqual(props["Stage"]["rich_text"][0]["text"]["content"], "s3")

    def test_open_duplicate_under_same_epic_is_refused(self):
        fake = Fake(self.tables(item_page(5, "New thing", "Doing", epic="epic-1")))
        code, out = run(fake, "item", write_json(ITEM))
        self.assertEqual(code, 1)
        self.assertIn("already exists, open: KTK-5", out)
        self.assertEqual(fake.writes(), [])

    def test_closed_or_other_epic_duplicate_is_allowed(self):
        fake = Fake(self.tables(item_page(5, "New thing", "Done", epic="epic-1"),
                                item_page(6, "New thing", "Doing", epic="epic-2"),
                                item_page(7, "New thing extra", "Doing", epic="epic-1")))
        code, out = run(fake, "item", write_json(ITEM))
        self.assertEqual(code, 0, out)

    def test_body_callout_and_plain_fallback(self):
        blocks = board.body_blocks("> [!🎯 blue]\n> **Why:** because\n\nplain line\n", module=False)
        self.assertEqual(blocks[0]["type"], "callout")
        self.assertEqual(blocks[0]["callout"]["color"], "blue_background")
        self.assertEqual(blocks[0]["callout"]["icon"]["emoji"], "🎯")
        self.assertEqual(blocks[1]["type"], "paragraph")

    def body(self, markdown, **files):
        base = pathlib.Path(tempfile.mkdtemp())
        for name in files:
            (base / f"{name}.png").write_bytes(b"png")
        return board.body_blocks(markdown, module=False, base=base)

    def test_body_toggles_keep_their_content_apart(self):
        heading, plain = self.body("<details><summary>## States</summary>\n\ninside\n\n<details>\n<summary>Inner</summary>\n"
                                   "deep\n</details>\n</details>\n<details><summary>One line</summary>x</details>")
        self.assertTrue(heading["heading_2"]["is_toggleable"])
        self.assertEqual([b["type"] for b in heading["kids"]], ["paragraph", "toggle"])
        self.assertEqual(heading["kids"][1]["kids"][0]["paragraph"]["rich_text"][0]["text"]["content"], "deep")
        self.assertEqual(plain["toggle"]["rich_text"][0]["text"]["content"], "One line")

    def test_body_pictures_side_by_side_go_two_a_row(self):
        alone, first, second = self.body("![Main](a.png)\n\n![A](a.png)\n![B](b.png)\n![C](https://x/c.png)", a=1, b=1)
        self.assertEqual((alone["type"], alone["image"]["caption"][0]["text"]["content"]), ("image", "Main"))
        self.assertEqual([len(r["column_list"]["children"]) for r in (first, second)], [2, 2])

    def test_side_puts_the_picture_on_the_left_and_its_text_on_the_right(self):
        before, pair, after = self.body("above\n\n<side>\n![Bug](https://x.test/b.png)\n\n**What happens:** cut\n\n- one\n</side>\nbelow")
        self.assertEqual((before["type"], after["type"]), ("paragraph", "paragraph"))
        left, right = [c["column"]["children"] for c in pair["column_list"]["children"]]
        self.assertEqual([b["type"] for b in left], ["image"])
        self.assertEqual(right[0]["type"], "paragraph")

    def test_a_side_without_picture_text_or_end_is_refused(self):
        picture = "![Bug](https://x.test/b.png)"
        for markdown, message in ((f"<side>\n{picture}", "without </side>"), (f"<side>\n{picture}\n</side>", "one picture first"),
                                  ("<side>\ntext\n</side>", "one picture first"), ("<side>\n</side>", "one picture first"),
                                  (f"<side>\n{picture}\n<details><summary>a</summary>x</details>\n</side>", "not tables, toggles")):
            with self.subTest(markdown), self.assertRaisesRegex(board.BoardError, message):
                self.body(markdown)

    def test_body_code_and_todo(self):
        code, done, todo = self.body("```python\n# a\n</details>\n```\n- [x] one\n- [ ] two")
        self.assertEqual((code["code"]["language"], code["code"]["rich_text"][0]["text"]["content"]), ("python", "# a\n</details>"))
        self.assertEqual([done["to_do"]["checked"], todo["to_do"]["checked"]], [True, False])

    def test_broken_body_is_refused(self):
        for markdown, problem in (("![x](none.png)", "image not found"), ("```\nx", "closing"),
                                  ("<details><summary>a</summary>", "without </details>"), ("<details>x</details>", "needs a <summary>")):
            with self.subTest(markdown), self.assertRaisesRegex(board.BoardError, problem):
                self.body(markdown)

    def test_pictures_are_uploaded_before_the_card_exists(self):
        base = pathlib.Path(tempfile.mkdtemp())
        (base / "a.png").write_bytes(b"png")
        item = {"title": "T", "type": "Task", "project": "p", "summary": "s", "body": "![A](a.png)"}
        (base / "item.json").write_text(json.dumps(item))
        with mock.patch.object(board, "ntn", side_effect=lambda path, body=None, method=None: {"results": [], "has_more": False}) as ntn, \
                mock.patch.object(board, "upload", side_effect=OSError("down")), redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(board.BoardError, "nothing was created"):
            board.create(PROFILE, "item", base / "item.json", False)
        self.assertNotIn("/v1/pages", [call.args[0] for call in ntn.call_args_list])

    def test_toggle_content_is_appended_inside_the_toggle(self):
        with mock.patch.object(board, "ntn", side_effect=[{"results": [{"id": "t"}]}, {"results": [{"id": "k"}]}]) as ntn:
            board.append("page", self.body("<details><summary>a</summary>x</details>"))
        self.assertEqual([call.args[0] for call in ntn.call_args_list], ["/v1/blocks/page/children", "/v1/blocks/t/children"])
        self.assertNotIn("kids", ntn.call_args_list[0].args[1]["children"][0])

    def test_card_that_is_not_ready_says_why(self):
        for markdown, expected in (("text", "done when"), ("> [!✅ green]\n> ok\n\n> [!❓ yellow]\n> which?", "1 open question")):
            out = io.StringIO()
            with redirect_stdout(out):
                board.body_notes(self.body(markdown))
            self.assertEqual(out.getvalue().count("!  "), 1)
            self.assertIn(expected, out.getvalue())

    def evidence(self, data, profile=None):
        base = {"source": "EVIDENCE", "id_property": "ID", "id_prefix": "EVD", "required": ["title", "item"], "properties": {
            "title": {"name": "Name", "type": "title"}, "item": {"name": "Card", "type": "relation"},
            "status": {"name": "Status", "type": "status", "default": "Waiting", "values": ["Waiting", "Approved"]}}}
        card = item_page(7, "Card")
        card["properties"]["Project"]["relation"] = [{"id": "proj-1"}]
        project = {"id": "proj-1", "icon": {"type": "emoji", "emoji": "🍫"}, "properties": {}}
        fake = Fake({"ITEMS": [card], "PROJECTS": [project]})
        return fake, *run(fake, "evidence", write_json(data), profile=profile or {**PROFILE, "evidence": base})

    def test_evidence_is_linked_to_its_card_and_waits_for_the_user(self):
        fake, code, out = self.evidence({"title": "Shot", "item": "KTK-7", "body": "text"})
        self.assertEqual(code, 0, out)
        body = next(c[2] for c in fake.calls if c[1] == "/v1/pages")
        self.assertEqual(body["parent"]["data_source_id"], "EVIDENCE")
        self.assertEqual((body["properties"]["Card"], body["properties"]["Status"], body["icon"]["emoji"]),
                         ({"relation": [{"id": "item-7"}]}, {"status": {"name": "Waiting"}}, "🍫"))

    def test_evidence_cannot_be_born_approved(self):
        fake, code, out = self.evidence({"title": "Shot", "item": "KTK-7", "status": "Approved"})
        self.assertEqual((code, fake.writes()), (1, []))
        self.assertIn("only one to approve", out)

    def test_board_without_evidence_base_says_so(self):
        _, code, out = self.evidence({"title": "Shot", "item": "KTK-7"}, PROFILE)
        self.assertEqual(code, 1)
        self.assertIn("no 'evidence' base", out)

    def test_epic_payload(self):
        fake = Fake(self.tables())
        data = {"title": "Big", "project": "proj-1", "summary": "goal"}
        code, out = run(fake, "epic", write_json(data))
        self.assertEqual(code, 0, out)
        _, _, body = next(c for c in fake.calls if c[1] == "/v1/pages")
        self.assertEqual(body["parent"]["data_source_id"], "EPICS")
        self.assertEqual(body["properties"]["Goal"]["rich_text"][0]["text"]["content"], "goal")


    def test_new_pages_take_the_icon_of_the_project(self):
        epic = {"title": "Big", "project": "proj-1", "summary": "goal"}
        emoji = {"type": "emoji", "emoji": "🧪"}
        custom = {"type": "custom_emoji", "custom_emoji": {"id": "e1", "name": "logo", "url": "https://n/e1"}}
        for kind, data, icon, expected in (
                ("item", ITEM, emoji, emoji), ("epic", epic, emoji, emoji), ("item", ITEM, None, None),
                ("item", ITEM, custom, {"type": "custom_emoji", "custom_emoji": {"id": "e1"}})):
            with self.subTest(kind=kind, icon=icon):
                fake = Fake({**self.tables(), "PROJECTS": [{"id": "proj-1", "icon": icon}]})
                code, out = run(fake, kind, write_json(data))
                self.assertEqual(code, 0, out)
                _, _, body = next(c for c in fake.calls if c[1] == "/v1/pages")
                self.assertEqual(body.get("icon"), expected)

    def test_uploaded_project_icon_is_uploaded_again(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = b"png"
        answer.__enter__.return_value.headers.get_content_type.return_value = "image/png"
        page = {"icon": {"type": "file", "file": {"url": "https://n/logo.png"}}}
        with mock.patch.object(board, "ntn", return_value=page), \
                mock.patch.object(board.urllib.request, "urlopen", return_value=answer), \
                mock.patch.object(board.subprocess, "run", return_value=mock.Mock(stdout=b'{"id": "up-1"}')) as upload:
            self.assertEqual(board.project_icon("proj-1"), {"type": "file_upload", "file_upload": {"id": "up-1"}})
        self.assertEqual(upload.call_args.kwargs["input"], b"png")

    def test_icon_that_cannot_be_copied_creates_nothing(self):
        fake = Fake({**self.tables(), "PROJECTS": [
            {"id": "proj-1", "icon": {"type": "file", "file": {"url": "https://n/logo.png"}}}]})
        with mock.patch.object(board.urllib.request, "urlopen", side_effect=OSError("offline")):
            code, out = run(fake, "item", write_json(ITEM))
        self.assertEqual(code, 1)
        self.assertIn("nothing was created", out)
        self.assertEqual(fake.writes(), [])


class SetTests(unittest.TestCase):
    def fake(self):
        return Fake({"ITEMS": [item_page(7, "Thing", "Backlog"), item_page(8, "Other")],
                     "EPICS": [epic_page(1, "Epic one")]})

    def test_set_payload(self):
        fake = self.fake()
        code, out = run(fake, "set", "KTK-7", "status=Review", "pr=https://x/1", "blocked=true",
                        "blocked_reason=why", "parent=KTK-8")
        self.assertEqual(code, 0, out)
        _, path, body = next(c for c in fake.calls if c[0] == "PATCH")
        self.assertEqual(path, "/v1/pages/item-7")
        self.assertEqual(body["properties"], {
            "Status": {"status": {"name": "Review"}}, "PR": {"url": "https://x/1"},
            "Blocked": {"checkbox": True}, "Reason": {"rich_text": [{"type": "text", "text": {"content": "why"}}]},
            "Parent": {"relation": [{"id": "item-8"}]}})
        self.assertTrue(out.startswith("~  KTK-7 | Thing"))

    def test_set_epic_links_an_existing_item(self):
        fake = self.fake()
        code, out = run(fake, "set", "KTK-7", "epic=FT-1")
        self.assertEqual(code, 0, out)
        _, _, body = next(c for c in fake.calls if c[0] == "PATCH")
        self.assertEqual(list(body["properties"].values()), [{"relation": [{"id": "epic-1"}]}])

    def test_set_project_also_gives_the_icon_when_there_is_none(self):
        fake = self.fake()
        with mock.patch.object(board, "project_icon", return_value={"type": "emoji", "emoji": "x"}):
            code, out = run(fake, "set", "KTK-7", "project=proj-1", "summary=why")
        self.assertEqual(code, 0, out)
        _, _, body = next(c for c in fake.calls if c[0] == "PATCH")
        self.assertEqual(body["properties"]["Project"], {"relation": [{"id": "proj-1"}]})
        self.assertEqual(body["icon"], {"type": "emoji", "emoji": "x"})

    def test_set_the_same_project_fills_only_a_missing_icon(self):
        page = item_page(7, "Thing")
        page["properties"]["Project"] = {"relation": [{"id": "proj-1"}]}
        with mock.patch.object(board, "project_icon", return_value={"type": "emoji", "emoji": "x"}):
            fake = Fake({"ITEMS": [page]})
            self.assertIn("icon: - -> the project's", run(fake, "set", "KTK-7", "project=proj-1")[1])
            self.assertEqual(fake.writes()[0][2], {"properties": {}, "icon": {"type": "emoji", "emoji": "x"}})
            fake = Fake({"ITEMS": [{**page, "icon": {"type": "emoji", "emoji": "own"}}]})
            self.assertIn("no change", run(fake, "set", "KTK-7", "project=proj-1")[1])
            run(fake, "set", "KTK-7", "project=proj-2")
            self.assertNotIn("icon", fake.writes()[0][2])

    def test_project_id_is_sent_with_its_dashes(self):
        fake = self.fake()
        with mock.patch.object(board, "project_icon", return_value=None):
            code, out = run(fake, "set", "KTK-7", "project=0123456789abcdef0123456789abcdef")
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.writes()[0][2]["properties"]["Project"],
                         {"relation": [{"id": "01234567-89ab-cdef-0123-456789abcdef"}]})

    def test_unchanged_is_skipped(self):
        fake = self.fake()
        code, out = run(fake, "set", "KTK-7", "status=Backlog")
        self.assertIn("=  KTK-7 | Thing | no change", out)
        self.assertEqual(fake.writes(), [])

    def test_invalid_status_and_field(self):
        fake = self.fake()
        self.assertIn("status: 'Mystery'", run(fake, "set", "KTK-7", "status=Mystery")[1])
        self.assertIn("accept only", run(fake, "set", "KTK-7", "title=x")[1])
        self.assertEqual(fake.writes(), [])

    def test_epic_status_by_prefix(self):
        fake = self.fake()
        code, out = run(fake, "set", "FT-1", "status=Dropped")
        self.assertEqual(code, 0, out)
        self.assertEqual(next(c for c in fake.calls if c[0] == "PATCH")[1], "/v1/pages/epic-1")

    def test_wrong_prefix_or_missing(self):
        self.assertEqual(run(self.fake(), "set", "ZZZ-1", "status=Done")[0], 1)
        self.assertEqual(run(self.fake(), "set", "KTK-404", "status=Done")[0], 1)


class FlowTests(unittest.TestCase):
    LAYOUT = {"stages": [{"id": "s3", "label": "3 Prototype"}, {"id": "s6", "label": "6 Build"}],
              "edges": [{"from": "s3", "to": "s6"}]}

    def tables(self):
        return {"EPICS": [epic_page(1, "Epic one")],
                "ITEMS": [item_page(1, "a", "Done", "epic-1", "s3"), item_page(2, "b", "Doing", "epic-1", "6 Build"),
                          item_page(3, "c", "Backlog", "epic-2", "s3")]}

    def heading(self, text_):
        return {"id": "h", "type": "heading_2", "heading_2": {"rich_text": text(text_)}}

    def code(self, content):
        return {"id": "c", "type": "code", "code": {"language": "mermaid", "rich_text": text(content)}}

    def test_replaces_only_the_code_block(self):
        fake = Fake(self.tables(), [self.heading("Intro"), self.heading("Flow"), self.code("old"),
                                    {"id": "p", "type": "paragraph", "paragraph": {"rich_text": text("keep")}}])
        code, out = run(fake, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        self.assertEqual(code, 0, out)
        writes = fake.writes()
        self.assertEqual(len(writes), 1)
        method, path, body = writes[0]
        self.assertEqual((method, path), ("PATCH", "/v1/blocks/c"))
        mermaid = body["code"]["rich_text"][0]["text"]["content"]
        self.assertIn('s3["3 Prototype<br/>KTK-1"]', mermaid)
        self.assertIn('s6["6 Build<br/>KTK-2"]', mermaid)
        self.assertIn("class s3 done", mermaid)
        self.assertIn("class s6 doing", mermaid)
        self.assertNotIn("KTK-3", mermaid)
        self.assertEqual(body["code"]["language"], "mermaid")

    def test_identical_block_is_left_alone(self):
        fake = Fake(self.tables())
        run(fake, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        mermaid = fake.writes()[-1][2]["children"][1]["code"]["rich_text"][0]["text"]["content"]
        again = Fake(self.tables(), [self.heading("Flow"), self.code(mermaid)])
        code, out = run(again, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        self.assertEqual(again.writes(), [])
        self.assertIn("=  FT-1", out)

    def test_missing_heading_is_appended_with_block(self):
        fake = Fake(self.tables(), [self.heading("Other")])
        code, out = run(fake, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        self.assertEqual(code, 0, out)
        (method, path, body), = fake.writes()
        self.assertEqual((method, path), ("PATCH", "/v1/blocks/epic-1/children"))
        self.assertEqual([b["type"] for b in body["children"]], ["heading_2", "code"])
        self.assertNotIn("position", body)

    def test_heading_without_code_inserts_after_heading(self):
        fake = Fake(self.tables(), [self.heading("Flow")])
        run(fake, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        (_, _, body), = fake.writes()
        self.assertEqual(body["position"], {"type": "after_block", "after_block": {"id": "h"}})

    def test_item_with_unknown_stage_is_reported(self):
        tables = self.tables()
        tables["ITEMS"].append(item_page(4, "d", "Backlog", "epic-1", "nowhere"))
        code, out = run(Fake(tables), "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        self.assertIn("!  KTK-4 | stage 'nowhere'", out)

    def test_all_dropped_stage_is_skipped(self):
        tables = self.tables()
        tables["ITEMS"] = [item_page(1, "a", "Dropped", "epic-1", "s3"), item_page(2, "b", "Doing", "epic-1", "s6")]
        fake = Fake(tables, [self.heading("Flow"), self.code("old")])
        run(fake, "flow", "FT-1", "--stages", write_json(self.LAYOUT))
        self.assertIn("class s3 skipped", fake.writes()[0][2]["code"]["rich_text"][0]["text"]["content"])


class CloseCheckTests(unittest.TestCase):
    def test_lists_open_children(self):
        tables = {"EPICS": [epic_page(1, "Epic one")],
                  "ITEMS": [item_page(1, "a", "Done", "epic-1"), item_page(2, "b", "Review", "epic-1"),
                            item_page(3, "c", "Dropped", "epic-1")]}
        fake = Fake(tables)
        code, out = run(fake, "close-check", "FT-1")
        self.assertIn("!  KTK-2 | Review | b", out)
        self.assertIn("1 of 3 children not done or skipped", out)
        self.assertEqual(fake.writes(), [])

    def test_all_closed(self):
        tables = {"EPICS": [epic_page(1, "Epic one")], "ITEMS": [item_page(1, "a", "Done", "epic-1")]}
        code, out = run(Fake(tables), "close-check", "FT-1")
        self.assertIn("waits for the user's confirmation", out)


    def test_an_idea_for_later_does_not_hold_the_epic(self):
        idea = item_page(2, "later", "Backlog", "epic-1")
        idea["properties"]["Type"] = {"select": {"name": "Idea"}}
        tables = {"EPICS": [epic_page(1, "Epic one")], "ITEMS": [item_page(1, "a", "Done", "epic-1"), idea]}
        out = run(Fake(tables), "close-check", "FT-1", profile=REVIEW)[1]
        self.assertIn("=  KTK-2 | later | an idea for later", out)
        self.assertIn("1 children done or skipped, 1 for later", out)
        self.assertIn("1 of 2 children not done", run(Fake(tables), "close-check", "FT-1")[1])


REVIEW = {**PROFILE, "item": {**PROFILE["item"], "optional_types": ["Idea"],
                              "delivery": {"heading": "Delivery", "statuses": ["Done"]}}}


def heading(value):
    return {"id": f"h-{value}", "type": "heading_2", "heading_2": {"rich_text": text(value)}}


def paragraph(value):
    return {"id": f"p-{value}", "type": "paragraph", "paragraph": {"rich_text": text(value)}}


def complete(page, project="proj-1"):
    page["icon"] = {"type": "emoji", "emoji": "x"}
    page["properties"]["Project"] = {"relation": [{"id": project}]}
    for name in ("Summary", "Goal"):
        if name in page["properties"]:
            page["properties"][name] = {"rich_text": text("s")}
    return page


class AuditTests(unittest.TestCase):
    def audit(self, items, epic=None, blocks=None, *flags):
        fake = Fake({"EPICS": [epic or complete(epic_page(1, "Epic one", "Doing"))], "ITEMS": items},
                    [heading("Delivery"), paragraph("x")] if blocks is None else blocks)
        code, out = run(fake, "audit", "--epic", "FT-1", *flags, profile=REVIEW)
        self.assertEqual(code, 0, out)
        self.assertEqual(fake.writes(), [])
        return out

    def test_complete_item_is_not_listed(self):
        out = self.audit([complete(item_page(1, "a", "Done", "epic-1")), complete(item_page(2, "b", "Doing", "epic-1"))])
        self.assertIn("1 epics and 2 items read, 0 with something", out)

    def test_missing_fields_and_wrong_project(self):
        out = self.audit([item_page(1, "bare", "Backlog", "epic-1"),
                          complete(item_page(2, "lost", "Backlog", "epic-1"), "proj-2")])
        self.assertIn("KTK-1 | Backlog | bare | no summary; no project; no icon", out)
        self.assertIn("KTK-2 | Backlog | lost | project is not the one of FT-1", out)

    def test_body_is_checked_only_when_work_started(self):
        items = [complete(item_page(1, "a", "Done", "epic-1")), complete(item_page(2, "b", "Backlog", "epic-1"))]
        self.assertIn("KTK-1 | Done | a | empty page", out := self.audit(items, None, []))
        self.assertNotIn("KTK-2", out)
        self.assertIn("no 'Delivery' section", self.audit(items, None, [heading("Other")]))
        self.assertNotIn("KTK-1", self.audit(items, None, [], "--no-body"))

    def test_epic_and_children_that_disagree(self):
        done = complete(item_page(1, "a", "Done", "epic-1"))
        self.assertIn("FT-1 | Doing | Epic one | open, with every child done", self.audit([done]))
        late = complete(item_page(2, "b", "Doing", "epic-1"))
        self.assertIn("open, but FT-1 is closed", self.audit([late], complete(epic_page(1, "Epic one", "Done"))))


    def project(self, items, epics, project="proj-1"):
        fake = Fake({"EPICS": epics, "ITEMS": items}, [heading("Delivery"), paragraph("x")])
        return run(fake, "audit", "--project", project, profile=REVIEW)

    def test_project_finds_its_cards_wherever_they_are(self):
        epics = [complete(epic_page(1, "Ours", "Doing")), complete(epic_page(2, "Theirs", "Doing"), "proj-2")]
        items = [complete(item_page(1, "fine", "Doing", "epic-1")), complete(item_page(2, "lost", "Doing", "epic-1"), "proj-2"),
                 complete(item_page(3, "under another", "Doing", "epic-2")),
                 complete(item_page(4, "not ours", "Doing", "epic-2"), "proj-2")]
        code, out = self.project(items, epics)
        self.assertEqual(code, 0, out)
        self.assertIn("KTK-2 | Doing | lost | project is not the one of FT-1", out)
        self.assertIn("KTK-3 | Doing | under another | project is not the one of FT-2", out)
        self.assertIn("1 epics and 3 items read, 2 with something", out)

    def test_project_with_nothing_is_an_error(self):
        code, out = self.project([], [], "wrong")
        self.assertEqual(code, 1)
        self.assertIn("check the page id", out)

    def test_every_epic_of_an_item_is_checked(self):
        item = complete(item_page(1, "a", "Doing", "epic-1"))
        item["properties"]["Epic"]["relation"].append({"id": "epic-2"})
        out = self.project([item], [complete(epic_page(1, "One", "Doing")), complete(epic_page(2, "Two", "Done"))])[1]
        self.assertIn("open, but FT-2 is closed", out)

    def test_one_bad_status_does_not_hide_the_others(self):
        out = self.audit([complete(item_page(1, "odd", "Mystery", "epic-1")), item_page(2, "bare", "Backlog", "epic-1")])
        self.assertIn("KTK-1 | Mystery | odd | its status is not in", out)
        self.assertIn("KTK-2 | Backlog | bare", out)

    def test_epic_base_without_some_concepts(self):
        lean = json.loads(json.dumps(REVIEW))
        del lean["epic"]["properties"]["summary"], lean["epic"]["properties"]["project"]
        fake = Fake({"EPICS": [complete(epic_page(1, "E", "Doing"))], "ITEMS": [item_page(1, "a", "Backlog", "epic-1")]})
        self.assertEqual(run(fake, "audit", "--epic", "FT-1", "--no-body", profile=lean)[0], 0)

    def test_ideas_neither_hold_nor_contradict_the_epic(self):
        idea = complete(item_page(2, "later", "Backlog", "epic-1"))
        idea["properties"]["Type"] = {"select": {"name": "Idea"}}
        done = complete(item_page(1, "a", "Done", "epic-1"))
        self.assertIn("open, with every child done", self.audit([done, idea]))
        self.assertIn("0 with something", self.audit([done, idea], complete(epic_page(1, "E", "Done")),
                                                     [heading("Delivery"), paragraph("x")]))

    def test_bare_epic_and_empty_paragraphs(self):
        out = self.audit([complete(item_page(1, "a", "Doing", "epic-1"))], epic_page(1, "E", "Doing"), [paragraph("")])
        self.assertIn("E | no summary; no project; no icon; empty page", out)
        self.assertIn("KTK-1 | Doing | a | empty page", out)

    def test_empty_epic_id_is_refused(self):
        self.assertIn("STATUS: ERROR", run(Fake({}), "audit", "--epic", "", profile=REVIEW)[1])

    def test_delivery_without_heading_is_refused(self):
        broken = {**REVIEW, "item": {**REVIEW["item"], "delivery": {"statuses": ["Done"]}}}
        self.assertIn("'item.delivery' needs", run(Fake({}), "find", profile=broken)[1])


class BodyTests(unittest.TestCase):
    class Page(Fake):
        def __call__(self, path, body=None, method=None):
            answer = super().__call__(path, body, method)
            if method == "PATCH" and path.endswith("/children"):
                self.blocks = self.blocks + [{**b, "id": f"new-{n}"} for n, b in enumerate(body["children"])]
            return answer

    def add(self, markdown, blocks, *flags):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
            handle.write(markdown)
        fake = self.Page({"ITEMS": [item_page(1, "a", "Done")]}, blocks)
        return fake, *run(fake, "body", "KTK-1", handle.name, *flags)

    def test_adds_after_what_is_there(self):
        fake, code, out = self.add("## Delivery\n\nDone in one PR", [heading("Other")])
        self.assertEqual(code, 0, out)
        self.assertEqual([w[0] for w in fake.writes()], ["PATCH"])
        self.assertEqual(fake.blocks[0]["id"], "h-Other")

    def test_a_section_that_exists_is_refused(self):
        fake, code, out = self.add("## Delivery\n\nAgain", [heading("Delivery")])
        self.assertEqual((code, fake.writes()), (1, []))
        self.assertIn("already has the section delivery", out)

    def test_the_same_section_with_other_accents_or_no_converter(self):
        with mock.patch.object(board, "converter", return_value=None):
            fake, code, out = self.add("## Decisa\u0303o\n\nAgain", [heading("Decisão")])
        self.assertEqual((code, fake.writes()), (1, []), out)

    def test_stopping_midway_says_how_much_was_added(self):
        class Breaks(self.Page):
            def __call__(self, path, body=None, method=None):
                if method == "PATCH" and len(self.blocks) >= 100:
                    raise board.BoardError("boom")
                return super().__call__(path, body, method)
        with mock.patch.object(self, "Page", Breaks):
            _, code, out = self.add("\n".join(f"- line {n}" for n in range(150)), [])
        self.assertEqual(code, 1)
        self.assertIn("stopped midway, 100 of 150 blocks", out)

    def test_a_page_without_what_was_sent_is_an_error(self):
        with mock.patch.object(self, "Page", Fake):
            _, code, out = self.add("text", [])
        self.assertEqual(code, 1)
        self.assertIn("does not have what was sent", out)

    def test_pictures_are_uploaded(self):
        with mock.patch.object(board, "with_uploads", side_effect=lambda blocks: blocks) as uploads:
            self.add("text", [])
        uploads.assert_called_once()

    def test_empty_or_unreadable_file(self):
        self.assertIn("has no text", self.add("\n", [])[2])
        with tempfile.NamedTemporaryFile("wb", suffix=".md", delete=False) as handle:
            handle.write(b"\xff\xfe\xff")
        self.assertIn("cannot read", run(Fake({"ITEMS": [item_page(1, "a")]}), "body", "KTK-1", handle.name)[1])

    def test_check_writes_nothing(self):
        fake, code, out = self.add("text", [], "--check")
        self.assertEqual((code, fake.writes()), (0, []))


class NtnTests(unittest.TestCase):
    bad_gateway = {"object": "error", "status": 502, "message": "bad gateway"}

    def call(self, answers, *args):
        replies = [subprocess.CompletedProcess([], 0, json.dumps(a), "") for a in answers]
        with mock.patch.object(board.subprocess, "run", side_effect=replies) as run, mock.patch.object(board.time, "sleep"):
            try:
                outcome = board.ntn(*args)
            except board.BoardError as error:
                outcome = error
        return outcome, run.call_count

    def test_a_creating_post_is_never_repeated_after_a_5xx(self):
        outcome, calls = self.call([self.bad_gateway, {"id": "p"}], "/v1/pages", {"properties": {}})
        self.assertEqual(calls, 1)
        self.assertIn("may have been created", str(outcome))

    def test_a_creating_post_is_repeated_after_a_429(self):
        outcome, calls = self.call([{"object": "error", "status": 429, "message": "slow"}, {"id": "p"}], "/v1/pages", {"properties": {}})
        self.assertEqual((outcome, calls), ({"id": "p"}, 2))

    def test_reads_and_patches_are_repeated_after_a_5xx(self):
        self.assertEqual(self.call([self.bad_gateway, {"id": "p"}], "/v1/pages/p")[1], 2)
        self.assertEqual(self.call([self.bad_gateway, {"id": "p"}], "/v1/pages/p", {"properties": {}}, "PATCH")[1], 2)
        self.assertEqual(self.call([self.bad_gateway, {"results": []}], "/v1/data_sources/x/query", {"page_size": 1})[1], 2)


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.home = pathlib.Path(tempfile.mkdtemp())
        # A dev checkout and an NOTION_BLOCKS override must not hide what the installed plugin gives.
        patches = [mock.patch.object(board, "HERE", self.home / "none/a/b/c"),
                   mock.patch.dict(board.os.environ, {"NOTION_BLOCKS": "", "HOME": str(self.home)})]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def install(self, *versions):
        plugins = {}
        for version in versions:
            root = self.home / f"cache/kings-general/{version}"
            script = root / "skills/notion-manage/scripts/notion_blocks.py"
            script.parent.mkdir(parents=True)
            script.write_text(f"VERSION = '{version}'\n")
            plugins.setdefault("kings-general@kingsai", []).append({"version": version, "installPath": str(root)})
        (self.home / ".claude/plugins").mkdir(parents=True)
        (self.home / ".claude/plugins/installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": plugins}))

    def test_the_newest_installed_version_wins(self):
        self.install("1.3.0", "1.10.0", "1.2.0")
        self.assertEqual(board.converter().VERSION, "1.10.0")

    def test_no_converter_prints_a_warning(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertIsNone(board.converter())
        self.assertTrue(out.getvalue().startswith("! "))


class FindTests(unittest.TestCase):
    def test_find_open_in_epic(self):
        tables = {"EPICS": [epic_page(1, "Epic one")],
                  "ITEMS": [item_page(1, "a", "Done", "epic-1", "s3"), item_page(2, "b", "Doing", "epic-1", "s6")]}
        code, out = run(Fake(tables), "find", "--epic", "FT-1", "--open")
        self.assertIn("KTK-2 | Doing | s6 | b", out)
        self.assertNotIn("KTK-1", out)


if __name__ == "__main__":
    unittest.main()
