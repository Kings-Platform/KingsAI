"""Tests for user_flow.py. Standard library only; draw.io is not needed."""
import contextlib
import copy
import io
import json
import os
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import user_flow as uf  # noqa: E402

EXAMPLE = os.path.join(HERE, "..", "examples", "sign-in", "flow.json")


def tiny_png(path, w=108, h=75):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def base_data():
    """A valid flow: start -> screen -> decision -> (end_ok | dialog -> merge -> screen)."""
    return {
        "title": "Test flow",
        "nodes": {
            "start": {"type": "start", "at": [0, 0]},
            "m": {"type": "merge", "at": [1, 0]},
            "s": {"type": "screen", "title": "Form", "shows": ["Field"], "at": [2, 0]},
            "d": {"type": "decision", "label": "OK?", "at": [3, 0]},
            "done": {"type": "end_ok", "title": "Done", "at": [4, 0]},
            "err": {"type": "dialog", "title": "Error", "shows": ["Message"], "at": [3, 1]},
        },
        "edges": [
            {"from": "start", "to": "m"},
            {"from": "m", "to": "s"},
            {"from": "s", "to": "d", "label": "Send"},
            {"from": "d", "to": "done", "kind": "ok"},
            {"from": "d", "to": "err", "kind": "fail", "label": "No"},
            {"from": "err", "to": "m", "label": "OK"},
        ],
        "groups": {},
        "paths": {
            "T-1": {"title": "Happy", "steps": ["start", "s", "d", "done"]},
            "T-2": {"title": "Retry", "steps": ["s", "d", "err", "s"]},
        },
    }


def make_flow(data, base=None):
    return uf.Flow(data, base or tempfile.gettempdir())


def errors_of(data, base=None):
    return uf.check_flow(make_flow(data, base))[0]


class CheckTests(unittest.TestCase):
    def test_valid_flow_has_no_errors(self):
        self.assertEqual(errors_of(base_data()), [])

    def test_example_has_no_errors_and_full_coverage(self):
        flow = uf.Flow.load(EXAMPLE)
        errors, cov = uf.check_flow(flow)
        self.assertEqual(errors, [])
        self.assertEqual(cov["uncovered"], [])

    def test_unknown_edge_reference(self):
        d = base_data()
        d["edges"].append({"from": "s", "to": "ghost"})
        self.assertTrue(any("unknown node 'ghost'" in e for e in errors_of(d)))

    def test_unknown_path_step_and_group_member(self):
        d = base_data()
        d["paths"]["T-1"]["steps"].append("ghost")
        d["groups"]["g"] = {"title": "G", "nodes": ["ghost2"]}
        errs = errors_of(d)
        self.assertTrue(any("unknown step 'ghost'" in e for e in errs))
        self.assertTrue(any("unknown node 'ghost2'" in e for e in errs))

    def test_unreachable_step(self):
        d = base_data()
        d["nodes"]["lost"] = {"type": "screen", "title": "Lost", "at": [5, 0]}
        d["edges"].append({"from": "lost", "to": "done"})
        self.assertTrue(any("'lost' cannot be reached" in e for e in errors_of(d)))

    def test_dead_end_that_is_not_an_end(self):
        d = base_data()
        d["edges"] = [e for e in d["edges"] if e["from"] != "err"]
        d["paths"] = {}
        self.assertTrue(any("'err' has no way out" in e for e in errors_of(d)))

    def test_end_nodes_may_have_no_exit(self):
        d = base_data()
        d["nodes"]["bad"] = {"type": "end_bad", "title": "Stop", "at": [4, 1]}
        d["edges"].append({"from": "err", "to": "bad"})
        self.assertFalse(any("'bad'" in e for e in errors_of(d)))

    def test_decision_needs_two_exits(self):
        d = base_data()
        d["edges"] = [e for e in d["edges"] if not (e["from"] == "d" and e["to"] == "err")]
        d["edges"].append({"from": "err", "to": "done"})
        d["paths"] = {}
        self.assertTrue(any("decision 'd' has 1 exit" in e for e in errors_of(d)))

    def test_path_with_missing_edge(self):
        d = base_data()
        d["paths"]["T-3"] = {"title": "Jump", "steps": ["s", "done"]}
        self.assertTrue(any("path 'T-3': no edge between 's' and 'done'" in e for e in errors_of(d)))

    def test_missing_image_file(self):
        d = base_data()
        d["nodes"]["s"]["image"] = "nope.png"
        d["paths"]["T-1"]["images"] = {"s": "nope2.png"}
        errs = errors_of(d)
        self.assertTrue(any("node 's': image file not found" in e for e in errs))
        self.assertTrue(any("path 'T-1': image file not found" in e for e in errs))

    def test_one_image_per_appearance(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("a.png", "b.png"):
                tiny_png(os.path.join(tmp, name))
            d = base_data()
            d["paths"]["T-2"]["images"] = {"s": ["a.png", "b.png"]}
            self.assertEqual(errors_of(d, tmp), [])
            scene = uf.build_path_scene(make_flow(d, tmp), "T-2", False)
            shown = [os.path.basename(i.image) for i in scene.insts if i.image]
            self.assertEqual(shown, ["a.png", "b.png"])
            d["paths"]["T-2"]["images"] = {"s": ["a.png"]}
            self.assertTrue(any("1 images for 's', which appears 2" in e for e in errors_of(d, tmp)))

    def test_existing_image_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            tiny_png(os.path.join(tmp, "a.png"))
            d = base_data()
            d["nodes"]["s"]["image"] = "a.png"
            self.assertEqual(errors_of(d, tmp), [])

    def test_missing_start_bad_type_and_duplicate_position(self):
        d = base_data()
        d["nodes"]["start"]["type"] = "screen"
        d["nodes"]["err"]["at"] = [3, 0]
        d["nodes"]["x"] = {"type": "blob", "at": [9, 9]}
        errs = errors_of(d)
        self.assertTrue(any("no start node" in e for e in errs))
        self.assertTrue(any("same 'at'" in e for e in errs))
        self.assertTrue(any("unknown type 'blob'" in e for e in errs))

    def test_bad_side_and_kind(self):
        d = base_data()
        d["edges"][0]["exit"] = "middle"
        d["edges"][1]["kind"] = "purple"
        errs = errors_of(d)
        self.assertTrue(any("'exit' must be" in e for e in errs))
        self.assertTrue(any("unknown kind" in e for e in errs))


class CoverageTests(unittest.TestCase):
    def test_uncovered_edges_are_listed_by_readable_names(self):
        d = base_data()
        del d["paths"]["T-2"]
        flow = make_flow(d)
        errors, cov = uf.check_flow(flow)
        names = [flow.edge_name(i) for i in cov["uncovered"]]
        self.assertEqual(errors, [])
        self.assertEqual(sorted(names), ["Error -> m [OK]", "OK? -> Error [No]"])

    def test_check_command_prints_coverage_and_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = base_data()
            del d["paths"]["T-2"]
            p = os.path.join(tmp, "f.json")
            with open(p, "w") as fh:
                json.dump(d, fh)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = uf.main(["check", p])
            self.assertEqual(code, 0)
            self.assertIn("Edges no scenario goes through", out.getvalue())
            d["edges"].append({"from": "s", "to": "ghost"})
            with open(p, "w") as fh:
                json.dump(d, fh)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(uf.main(["check", p]), 1)


class ResolveTests(unittest.TestCase):
    def test_path_goes_through_merges(self):
        flow = make_flow(base_data())
        chain = flow.resolve("err", "s")
        self.assertEqual([flow.edges[i]["to"] for i in chain], ["m", "s"])
        self.assertEqual(flow.chain_style(chain), ("OK", "normal"))

    def test_direct_edge_and_missing_edge(self):
        flow = make_flow(base_data())
        self.assertEqual(len(flow.resolve("s", "d")), 1)
        self.assertIsNone(flow.resolve("s", "done"))

    def test_chain_style_takes_first_label_and_first_special_kind(self):
        d = base_data()
        d["edges"][4]["kind"] = "restart"
        flow = make_flow(d)
        self.assertEqual(flow.chain_style(flow.resolve("d", "err")), ("No", "restart"))

    def test_merges_are_not_drawn_in_paths(self):
        flow = make_flow(base_data())
        scene = uf.build_path_scene(flow, "T-2", True)
        self.assertEqual([i.nid for i in scene.insts], ["s", "d", "err", "s"])
        self.assertEqual([(e["label"], e["kind"]) for e in scene.edges],
                         [("Send", "normal"), ("No", "fail"), ("OK", "normal")])

    def test_codes_show_only_when_the_failure_is_taken(self):
        d = base_data()
        d["nodes"]["d"]["codes"] = ["E1", "E2"]
        d["paths"]["T-2"]["codes"] = {"d": ["E1"]}
        flow = make_flow(d)
        ok = uf.build_path_scene(flow, "T-1", True)
        fail = uf.build_path_scene(flow, "T-2", True)
        self.assertEqual(next(i for i in ok.insts if i.nid == "d").codes, [])
        self.assertEqual(next(i for i in fail.insts if i.nid == "d").codes, ["E1"])


def parse(xml):
    root = ET.fromstring(xml)
    ids = [c.get("id") for c in root.iter("mxCell")]
    return root, ids


class DrawTests(unittest.TestCase):
    def render(self, flow, no_screens=False, path=None):
        scene = uf.build_path_scene(flow, path, no_screens) if path else uf.build_flow_scene(flow, no_screens)
        return uf.render_scene(scene, scene.title)

    def test_placeholder_mode_draws_no_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            tiny_png(os.path.join(tmp, "a.png"))
            d = base_data()
            d["nodes"]["s"]["image"] = "a.png"
            flow = make_flow(d, tmp)
            with_img, _, _ = self.render(flow)
            without, _, _ = self.render(flow, no_screens=True)
            self.assertIn("shape=image", with_img)
            self.assertNotIn("shape=image", without)

    def test_placeholder_has_title_bullets_and_window_frame(self):
        xml, _, _ = self.render(make_flow(base_data()), no_screens=True)
        self.assertIn("Form", xml)
        self.assertIn("&amp;#8226; Field", xml.replace("&#8226;", "&amp;#8226;"))
        self.assertIn("fillColor=#9C9EA3", xml)  # dimmed frame behind the dialog

    def test_placeholder_has_the_size_of_the_screen_with_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            tiny_png(os.path.join(tmp, "a.png"), 1080, 752)
            d = base_data()
            d["nodes"]["s"]["image"] = "a.png"
            flow = make_flow(d, tmp)
            sizes = []
            for no in (False, True):
                scene = uf.build_flow_scene(flow, no)
                inst = scene.by_id["s"]
                sizes.append((inst.w, inst.h))
            self.assertEqual(sizes[0], sizes[1])
            self.assertEqual(sizes[0], (520, round(520 * 752 / 1080)))

    def test_xml_is_valid_with_unique_ids_and_connected_edges(self):
        with open(EXAMPLE, encoding="utf-8") as fh:
            example = json.load(fh)
        for data in (base_data(), example):
            flow = make_flow(data, os.path.dirname(EXAMPLE))
            for path in [None] + list(flow.paths):
                xml, w, h = self.render(flow, True, path)
                root, ids = parse(xml)
                self.assertEqual(len(ids), len(set(ids)))
                for c in root.iter("mxCell"):
                    for key in ("source", "target"):
                        if c.get(key):
                            self.assertIn(c.get(key), ids)
                self.assertGreater(w, 0)
                self.assertGreater(h, 0)

    def test_special_characters_are_escaped(self):
        d = base_data()
        d["title"] = 'A & B <flow> "x"'
        d["nodes"]["s"]["title"] = "Tom & <Jerry>"
        d["nodes"]["s"]["shows"] = ["Línea con acentuação & <b>"]
        d["edges"][2]["label"] = "Enviar & fechar"
        xml, _, _ = self.render(make_flow(d), True)
        root, _ = parse(xml)
        values = [c.get("value") for c in root.iter("mxCell")]
        self.assertTrue(any("Tom &amp; &lt;Jerry&gt;" in (v or "") for v in values))
        self.assertTrue(any("acentuação &amp; &lt;b&gt;" in (v or "") for v in values))
        self.assertIn("Enviar &amp; fechar", values)

    def test_text_is_at_least_16px(self):
        xml, _, _ = self.render(make_flow(base_data()), True)
        import re
        sizes = [int(m) for m in re.findall(r"fontSize=(\d+)", xml)]
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 16)

    def test_edges_are_orthogonal(self):
        scene = uf.build_flow_scene(make_flow(base_data()), True)
        uf.render_scene(scene, "t")
        for e in scene.edges:
            for (xa, ya), (xb, yb) in zip(e["pts"], e["pts"][1:]):
                self.assertTrue(abs(xa - xb) < 0.5 or abs(ya - yb) < 0.5, e["pts"])

    def test_no_edge_crosses_a_node(self):
        flow = uf.Flow.load(EXAMPLE)
        scene = uf.build_flow_scene(flow, True)
        uf.render_scene(scene, "t")
        for e in scene.edges:
            for (xa, ya), (xb, yb) in zip(e["pts"], e["pts"][1:]):
                for i in scene.insts:
                    x1, y1, x2, y2 = i.rect
                    hit = min(xa, xb) < x2 - 1 and max(xa, xb) > x1 + 1 and min(ya, yb) < y2 - 1 and max(ya, yb) > y1 + 1
                    self.assertFalse(hit, f"{e['from']}->{e['to']} crosses {i.id}")


class CommandTests(unittest.TestCase):
    def test_draw_without_drawio_writes_the_file_and_says_so(self):
        orig = uf.find_drawio
        uf.find_drawio = lambda: None
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = uf.main(["draw", EXAMPLE, "--out", tmp, "--no-screens"])
                self.assertEqual(code, 0)
                self.assertTrue(os.path.exists(os.path.join(tmp, "flow.drawio")))
                self.assertFalse(os.path.exists(os.path.join(tmp, "flow.png")))
                self.assertIn("draw.io not found", out.getvalue())
                with contextlib.redirect_stdout(io.StringIO()):
                    uf.main(["paths", EXAMPLE, "--out", tmp, "--only", "SIGNIN-2"])
                self.assertTrue(os.path.exists(os.path.join(tmp, "SIGNIN-2.drawio")))
                self.assertFalse(os.path.exists(os.path.join(tmp, "SIGNIN-1.drawio")))
        finally:
            uf.find_drawio = orig

    def test_draw_refuses_a_flow_with_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = base_data()
            d["edges"].append({"from": "s", "to": "ghost"})
            p = os.path.join(tmp, "f.json")
            with open(p, "w") as fh:
                json.dump(d, fh)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(uf.main(["draw", p, "--out", tmp]), 1)
            self.assertFalse(os.path.exists(os.path.join(tmp, "flow.drawio")))

    def test_screens_table(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            uf.main(["screens", EXAMPLE])
        text = out.getvalue()
        self.assertIn("| Screen | Type | What it shows | Image | Reached from |", text)
        self.assertIn("| Sign in | screen |", text)
        self.assertIn("Wrong password (OK)", text)  # reached through a merge
        self.assertIn("| Account locked | dialog |", text)

    def test_png_size_and_scale_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "a.png")
            tiny_png(p, 40, 30)
            self.assertEqual(uf.png_size(p), (40, 30))
        w, h = 12000, 5000
        scale = min(2.0, (uf.MAX_PIXELS / (w * h)) ** 0.5)
        self.assertLess(w * scale * h * scale, 30_000_000)


if __name__ == "__main__":
    unittest.main()
