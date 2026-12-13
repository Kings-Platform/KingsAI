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

    def test_chain_style_takes_last_label_and_first_special_kind(self):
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
                    if i.id in (e["from"], e["to"]):
                        continue
                    x1, y1, x2, y2 = i.rect
                    hit = min(xa, xb) < x2 - 1 and max(xa, xb) > x1 + 1 and min(ya, yb) < y2 - 1 and max(ya, yb) > y1 + 1
                    self.assertFalse(hit, f"{e['from']}->{e['to']} crosses {i.id}")


def segments(edge):
    p = edge["pts"]
    return list(zip(p, p[1:]))


def parallel_runs(scene, min_gap=22):
    """Pairs of arrows whose parallel stretches overlap and sit closer than min_gap (identical lines included),
    leaving out arrows of one colour that end at the same port: they may join right before it."""
    bad = []
    for n, e1 in enumerate(scene.edges):
        for e2 in scene.edges[n + 1:]:
            joined = (e1["to"] == e2["to"] and e1["kind"] == e2["kind"]
                      and e1.get("_entry_key") == e2.get("_entry_key"))
            for (a, b) in segments(e1):
                for (c, d) in segments(e2):
                    for axis in (0, 1):
                        o = 1 - axis  # axis 0: vertical stretches (same x), compare x and overlap in y
                        if abs(a[axis] - b[axis]) < .5 and abs(c[axis] - d[axis]) < .5:
                            overlap = min(max(a[o], b[o]), max(c[o], d[o])) - max(min(a[o], b[o]), min(c[o], d[o]))
                            gap = abs(a[axis] - c[axis])
                            if overlap > 1 and gap < min_gap and not (joined and gap < .5):
                                bad.append((e1["from"], e1["to"], e2["from"], e2["to"], gap))
    return bad


def dense_flow(n=7):
    """n arrows from a column of cards to a column of cards in reverse order: they all cross one corridor."""
    nodes = {"start": {"type": "start", "at": [0, 0]}}
    edges = [{"from": "start", "to": "a0"}]
    for k in range(n):
        nodes[f"a{k}"] = {"type": "step", "title": f"A{k}", "at": [1, k]}
        nodes[f"b{k}"] = {"type": "end_ok", "title": f"B{k}", "at": [3, k]}
        edges.append({"from": f"a{k}", "to": f"b{n - 1 - k}", "exit": "right", "entry": "left"})
        if k:
            edges.append({"from": "a0", "to": f"a{k}", "exit": "bottom", "entry": "top"} if False else
                         {"from": f"a{k - 1}", "to": f"a{k}", "exit": "bottom", "entry": "top"})
    return {"title": "Dense", "nodes": nodes, "edges": edges, "paths": {}}


class ArrowTests(unittest.TestCase):
    def test_yes_no_are_green_and_red_after_a_decision(self):
        d = base_data()
        d["edges"][3] = {"from": "d", "to": "done", "label": "Sim"}
        d["edges"][4] = {"from": "d", "to": "err", "label": "Não."}
        flow = make_flow(d)
        self.assertEqual([flow.kind(3), flow.kind(4)], ["ok", "fail"])
        for yes, no in (("Yes", "No"), ("yes", "NO"), ("sim", "nao")):
            d["edges"][3]["label"], d["edges"][4]["label"] = yes, no
            flow = make_flow(d)
            self.assertEqual([flow.kind(3), flow.kind(4)], ["ok", "fail"])

    def test_explicit_kind_wins_and_other_labels_stay_grey(self):
        d = base_data()
        d["edges"][3] = {"from": "d", "to": "done", "label": "Yes", "kind": "normal"}
        d["edges"][4] = {"from": "d", "to": "err", "label": "No, cancel"}
        d["edges"][2]["label"] = "No"          # not after a decision: stays grey
        flow = make_flow(d)
        self.assertEqual([flow.kind(2), flow.kind(3), flow.kind(4)], ["normal", "normal", "normal"])
        d["edges"][4]["kind"] = "special"
        self.assertEqual(make_flow(d).kind(4), "special")

    def test_scenarios_use_the_default_colour_and_codes_follow_the_failure(self):
        d = base_data()
        d["nodes"]["d"]["codes"] = ["E1"]
        d["edges"][3] = {"from": "d", "to": "done", "label": "Yes"}
        d["edges"][4] = {"from": "d", "to": "err", "label": "No"}
        flow = make_flow(d)
        ok = uf.build_path_scene(flow, "T-1", True)
        bad = uf.build_path_scene(flow, "T-2", True)
        self.assertEqual([e["kind"] for e in ok.edges], ["normal", "normal", "ok"])
        self.assertEqual(next(i for i in ok.insts if i.nid == "d").codes, [])
        self.assertEqual([e["kind"] for e in bad.edges], ["normal", "fail", "normal"])
        self.assertEqual(next(i for i in bad.insts if i.nid == "d").codes, ["E1"])

    def test_arrows_on_one_side_leave_from_separate_points(self):
        d = base_data()
        d["nodes"]["x"] = {"type": "step", "title": "X", "at": [4, 1]}
        d["nodes"]["y"] = {"type": "step", "title": "Y", "at": [4, 2]}
        d["edges"] += [{"from": "d", "to": "x", "exit": "right", "entry": "left"},
                       {"from": "d", "to": "y", "exit": "right", "entry": "left"},
                       {"from": "x", "to": "done"}, {"from": "y", "to": "done"}]
        scene = uf.build_flow_scene(make_flow(d), True)
        uf.render_scene(scene, "t")
        starts = [e["_p0"] for e in scene.edges if e["from"] == "d" and e["_ex"] == "right"]
        self.assertEqual(len(starts), 3)
        self.assertEqual(len(set(starts)), 3)
        ys = sorted(p[1] for p in starts)
        self.assertTrue(all(b - a >= uf.PORT - 0.5 for a, b in zip(ys, ys[1:])))

    def test_same_colour_arrows_into_one_node_share_a_port_and_other_colours_do_not(self):
        d = base_data()
        d["nodes"]["x"] = {"type": "step", "title": "X", "at": [0, 2]}
        d["nodes"]["y"] = {"type": "step", "title": "Y", "at": [0, 3]}
        d["edges"] += [{"from": "s", "to": "x"}, {"from": "x", "to": "m", "exit": "right", "entry": "left"},
                       {"from": "d", "to": "y"}, {"from": "y", "to": "m", "exit": "right", "entry": "left", "kind": "fail"}]
        scene = uf.build_flow_scene(make_flow(d), True)
        uf.render_scene(scene, "t")
        left = {e["from"]: e["_p1"] for e in scene.edges if e["to"] == "m" and e["_en"] == "left"}
        self.assertEqual(set(left), {"start", "x", "y"})
        self.assertEqual(left["start"], left["x"])      # both grey: they join right before the merge
        self.assertNotEqual(left["start"], left["y"])   # red: its own point

    def test_a_busy_corridor_is_widened_and_lanes_keep_their_distance(self):
        flow = make_flow(dense_flow(7))
        scene = uf.build_flow_scene(flow, True)
        uf.render_scene(scene, "t")
        self.assertEqual(scene.forced, [])
        self.assertEqual(parallel_runs(scene), [])

    def test_a_corridor_where_arrows_had_to_share_a_line_is_widened(self):
        scene = uf.build_flow_scene(make_flow(base_data()), True)
        calls, widths = [], []
        real_layout, real_route = scene.layout_fn, uf.route_scene

        def layout(gx, gy):
            calls.append((dict(gx), dict(gy)))
            real_layout(gx, gy)
            widths.append(scene.gaps_x[0][1] - scene.gaps_x[0][0])

        def route(sc):
            real_route(sc)
            lo, hi = sc.gaps_x[0]
            sc.forced = [("v", (lo + hi) / 2)] if len(calls) == 1 else []

        scene.layout_fn = layout
        uf.route_scene = route
        try:
            uf.lay_out_and_route(scene)
        finally:
            uf.route_scene = real_route
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1][0], {(None, 0): uf.LANE})
        self.assertAlmostEqual(widths[1] - widths[0], uf.LANE)

    def test_real_flows_have_no_arrows_on_top_of_each_other(self):
        flow = uf.Flow.load(EXAMPLE)
        scene = uf.build_flow_scene(flow, True)
        uf.render_scene(scene, "t")
        self.assertEqual(parallel_runs(scene), [])
        for pid in flow.paths:
            sc = uf.build_path_scene(flow, pid, True)
            uf.render_scene(sc, "t")
            self.assertEqual(parallel_runs(sc), [], pid)


class NoteTests(unittest.TestCase):
    def test_a_note_belongs_to_a_step_and_is_joined_by_a_dotted_line(self):
        d = base_data()
        d["nodes"]["s"]["note"] = "Rule: three tries."
        xml, _, _ = uf.render_scene(uf.build_flow_scene(make_flow(d), True), "t")
        root, ids = parse(xml)
        values = [c.get("value") for c in root.iter("mxCell")]
        self.assertIn("Rule: three tries.", values)
        dotted = [c for c in root.iter("mxCell") if "dashPattern=2 4" in (c.get("style") or "")]
        self.assertEqual(len(dotted), 1)
        self.assertIn(dotted[0].get("source"), ids)
        self.assertIn(dotted[0].get("target"), ids)

    def test_a_note_node_is_refused(self):
        d = base_data()
        d["nodes"]["n"] = {"type": "note", "text": "loose", "at": [5, 5]}
        self.assertTrue(any("'note' is no longer a node type" in e for e in errors_of(d)))

    def test_the_note_never_overlaps_a_neighbour(self):
        d = base_data()
        d["nodes"]["s"]["note"] = "A long rule that wraps over several lines because it explains something."
        scene = uf.build_flow_scene(make_flow(d), True)
        uf.render_scene(scene, "t")
        boxes = []
        for i in scene.insts:
            x1, y1, x2, y2 = i.rect
            boxes.append((i.id, (x1, y1, x2, y2)))
            boxes.extend((i.id + ":" + b[0], uf.block_rect(i, b)) for b in i.blocks)
        for n, (ia, a) in enumerate(boxes):
            for ib, b in boxes[n + 1:]:
                if ia.split(":")[0] == ib.split(":")[0]:
                    continue
                self.assertFalse(uf._hit(a, b), f"{ia} overlaps {ib}")

    def test_notes_of_steps_stay_out_of_scenarios(self):
        d = base_data()
        d["nodes"]["s"]["note"] = "Rule of the step."
        scene = uf.build_path_scene(make_flow(d), "T-1", True)
        self.assertTrue(all(not i.note for i in scene.insts))
        d["paths"]["T-1"]["note"] = "Rule of the scenario."
        scene = uf.build_path_scene(make_flow(d), "T-1", True)
        self.assertEqual([i.note for i in scene.insts], ["", "", "", "Rule of the scenario."])

    def test_a_scenario_note_hangs_from_the_last_step(self):
        d = base_data()
        d["paths"]["T-1"]["note"] = "Why this matters."
        scene = uf.build_path_scene(make_flow(d), "T-1", True)
        self.assertEqual(scene.insts[-1].note, "Why this matters.")
        self.assertEqual(len(scene.insts), 4)


def parallel_data():
    d = base_data()
    d["nodes"]["a1"] = {"type": "backend", "title": "Call A", "text": "GET /a", "at": [2, 0]}
    d["nodes"]["a2"] = {"type": "backend", "title": "Call B", "text": "GET /b", "at": [2, 0]}
    d["nodes"]["s"]["at"] = [1, 0]
    d["nodes"]["m"]["at"] = [0, 1]
    d["nodes"]["start"]["at"] = [0, 0]
    d["nodes"]["d"]["at"] = [3, 0]
    d["nodes"]["done"]["at"] = [4, 0]
    d["nodes"]["err"]["at"] = [3, 1]
    d["groups"]["par"] = {"title": "In parallel", "parallel": True, "nodes": ["a1", "a2"], "note": "Both must answer."}
    d["edges"] = [
        {"from": "start", "to": "m"}, {"from": "m", "to": "s"},
        {"from": "s", "to": "par", "label": "Send"},
        {"from": "par", "to": "d"},
        {"from": "d", "to": "done", "label": "Yes"},
        {"from": "d", "to": "err", "label": "No"},
        {"from": "err", "to": "m", "label": "OK", "exit": "left", "entry": "bottom"}]
    d["paths"] = {"P-1": {"title": "Both calls", "steps": ["start", "s", "par", "d", "done"]},
                  "P-2": {"title": "Failure", "steps": ["s", "par", "d", "err", "s"]}}
    return d


class ParallelGroupTests(unittest.TestCase):
    def test_the_members_of_a_parallel_group_share_a_cell_and_the_group_is_a_valid_end_of_an_arrow(self):
        errs, cov = uf.check_flow(make_flow(parallel_data()))
        self.assertEqual(errs, [])
        self.assertEqual(cov["uncovered"], [])

    def test_members_in_different_cells_are_an_error(self):
        d = parallel_data()
        d["nodes"]["a2"]["at"] = [2, 1]
        self.assertTrue(any("share one 'at'" in e for e in errors_of(d)))

    def test_a_member_with_no_arrow_in_is_reached_through_the_group(self):
        d = parallel_data()
        flow = make_flow(d)
        pairs = {(a, b) for a, b, _ in flow.expanded_edges()}
        self.assertIn(("s", "a1"), pairs)
        self.assertIn(("s", "a2"), pairs)
        self.assertIn(("a1", "d"), pairs)
        self.assertIn(("a2", "d"), pairs)

    def test_the_group_is_entered_once_and_left_once(self):
        scene = uf.build_flow_scene(make_flow(parallel_data()), True)
        xml, _, _ = uf.render_scene(scene, "t")
        into = [e for e in scene.edges if e["to"] == "par"]
        out = [e for e in scene.edges if e["from"] == "par"]
        self.assertEqual((len(into), len(out)), (1, 1))
        a1, a2 = scene.by_id["a1"], scene.by_id["a2"]
        self.assertGreater(a2.cy, a1.cy)                       # stacked in one cell
        self.assertAlmostEqual(a1.cx, a2.cx)
        box = scene.groups[0]["rect"]
        self.assertLess(box[0], a1.rect[0])
        self.assertAlmostEqual(into[0]["pts"][-1][0], box[0], places=0)   # ends on the box, not on a card
        self.assertAlmostEqual(out[0]["pts"][0][0], box[2], places=0)
        parse(xml)

    def test_a_parallel_group_can_be_a_step_of_a_scenario(self):
        flow = make_flow(parallel_data())
        scene = uf.build_path_scene(flow, "P-1", True)
        self.assertEqual([i.nid for i in scene.insts], ["start", "s", "par", "d", "done"])
        pg = scene.insts[2]
        self.assertEqual(pg.type, "pgroup")
        self.assertEqual(len(pg.children), 2)
        xml, _, _ = uf.render_scene(scene, "t")
        values = [c.get("value") for c in parse(xml)[0].iter("mxCell")]
        self.assertIn("In parallel", values)
        self.assertTrue(any("Call A" in (v or "") for v in values))

    def test_only_a_parallel_group_can_be_a_step(self):
        d = parallel_data()
        d["groups"]["plain"] = {"title": "Plain", "nodes": ["done"]}
        d["paths"]["P-3"] = {"title": "x", "steps": ["s", "plain"]}
        self.assertTrue(any("only a parallel group can be a step" in e for e in errors_of(d)))


class ScreenCodeTests(unittest.TestCase):
    def data(self):
        d = base_data()
        d["nodes"]["err"]["codes"] = ["E1", "E2", "E3"]
        return d

    def test_a_screen_or_dialog_carries_its_codes_in_the_full_flow(self):
        scene = uf.build_flow_scene(make_flow(self.data()), True)
        err = scene.by_id["err"]
        self.assertEqual(err.codes, ["E1", "E2", "E3"])
        self.assertEqual([b[0] for b in err.blocks], ["codes"])
        xml, _, _ = uf.render_scene(scene, "t")
        values = [c.get("value") for c in parse(xml)[0].iter("mxCell")]
        for code in ("E1", "E2", "E3"):
            self.assertIn(code, values)

    def test_scenarios_show_the_codes_on_the_screen_that_is_reached(self):
        flow = make_flow(self.data())
        scene = uf.build_path_scene(flow, "T-2", True)
        self.assertEqual(next(i for i in scene.insts if i.nid == "err").codes, ["E1", "E2", "E3"])
        scene = uf.build_path_scene(flow, "T-1", True)   # never reaches the dialog: no tags
        self.assertTrue(all(not i.codes for i in scene.insts))

    def test_a_path_chooses_which_codes_of_the_screen_it_shows(self):
        d = self.data()
        d["paths"]["T-2"]["codes"] = {"err": ["E2"]}
        scene = uf.build_path_scene(make_flow(d), "T-2", True)
        self.assertEqual(next(i for i in scene.insts if i.nid == "err").codes, ["E2"])

    def test_codes_of_a_decision_still_follow_the_failure_taken(self):
        d = self.data()
        d["nodes"]["d"]["codes"] = ["D1"]
        flow = make_flow(d)
        self.assertEqual(next(i for i in uf.build_path_scene(flow, "T-1", True).insts if i.nid == "d").codes, [])
        self.assertEqual(next(i for i in uf.build_path_scene(flow, "T-2", True).insts if i.nid == "d").codes, ["D1"])

    def test_codes_on_the_side_keep_the_arrow_free(self):
        d = self.data()
        d["nodes"]["err"]["codes_at"] = "right"
        scene = uf.build_flow_scene(make_flow(d), True)
        uf.render_scene(scene, "t")
        for e in scene.edges:
            if e["to"] == "err":
                self.assertEqual(e["_en"], "top")
                for (xa, ya), (xb, yb) in zip(e["pts"], e["pts"][1:]):
                    for i in scene.insts:
                        if i.nid == "err":
                            for blk in i.blocks:
                                x1, y1, x2, y2 = uf.block_rect(i, blk)
                                self.assertFalse(min(xa, xb) < x2 and max(xa, xb) > x1 and min(ya, yb) < y2 and max(ya, yb) > y1)


class CrowdWarningTests(unittest.TestCase):
    def crowded(self, arriving=3, leaving=4):
        nodes = {"start": {"type": "start", "at": [0, 0]},
                 "hub": {"type": "merge", "title": "Hub", "at": [3, 2]}}
        edges = []
        for k in range(arriving):
            nodes[f"in{k}"] = {"type": "step", "title": f"In {k}", "at": [1, k]}
            edges.append({"from": "start", "to": f"in{k}"} if k == 0 else {"from": f"in{k - 1}", "to": f"in{k}"})
            edges.append({"from": f"in{k}", "to": "hub"})
        for k in range(leaving):
            nodes[f"out{k}"] = {"type": "end_ok", "title": f"Out {k}", "at": [5, k]}
            edges.append({"from": "hub", "to": f"out{k}", "label": f"Go {k}"})
        return {"title": "t", "nodes": nodes, "edges": edges, "paths": {}}

    def warnings(self, data):
        return uf.check_flow(make_flow(data))[1]["warnings"]

    def test_more_than_two_arriving_or_three_leaving_is_a_warning_naming_the_node(self):
        w = self.warnings(self.crowded())
        self.assertEqual(len(w), 2)
        self.assertTrue(any("Hub" in x and "3 arrows arriving" in x for x in w))
        self.assertTrue(any("Hub" in x and "4 arrows leaving" in x for x in w))

    def test_two_arriving_and_three_leaving_are_fine(self):
        self.assertEqual(self.warnings(self.crowded(2, 3)), [])

    def test_hidden_arrows_are_not_counted(self):
        d = self.crowded(2, 3)
        d["edges"].append({"from": "hub", "to": "out0", "hidden": True})
        d["edges"].append({"from": "in0", "to": "hub", "hidden": True})
        self.assertEqual(self.warnings(d), [])

    def test_a_warning_does_not_fail_the_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "f.json")
            with open(p, "w") as fh:
                json.dump(self.crowded(), fh)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = uf.main(["check", p])
            self.assertEqual(code, 0)
            self.assertIn("WARNINGS (2)", out.getvalue())

    def test_the_sample_flows_are_not_crowded(self):
        with open(EXAMPLE, encoding="utf-8") as fh:
            self.assertEqual(self.warnings(json.load(fh)), [])


class SpacingTests(unittest.TestCase):
    def test_gap_x_tightens_or_loosens_the_columns(self):
        d = base_data()
        wide = uf.build_flow_scene(make_flow(d), True)
        wide.layout_fn({}, {})
        d["gap_x"] = 90
        tight = uf.build_flow_scene(make_flow(d), True)
        tight.layout_fn({}, {})
        far = lambda sc: max(i.cx for i in sc.insts)
        self.assertLess(far(tight), far(wide))


class EdgeCodeTests(unittest.TestCase):
    def data(self):
        d = base_data()
        d["edges"][4]["codes"] = ["E1", "E2", "E3", "E4", "E5"]
        return d

    def tags_of(self, scene):
        return [e["codes"] for e in scene.edges]

    def test_the_codes_of_an_arrow_are_drawn_once_beside_it(self):
        flow = make_flow(self.data())
        scene = uf.build_flow_scene(flow, True)
        xml, _, _ = uf.render_scene(scene, "t")
        values = [c.get("value") for c in parse(xml)[0].iter("mxCell")]
        for code in ("E1", "E2", "E3", "E4", "E5"):
            self.assertEqual(values.count(code), 1)

    def test_the_tags_keep_clear_of_nodes_and_arrows(self):
        scene = uf.build_flow_scene(make_flow(self.data()), True)
        uf.render_scene(scene, "t")
        edge = next(e for e in scene.edges if e["codes"])
        bw, bh = uf.tags_size(len(edge["codes"]))
        rects = []
        for i in scene.insts:
            rects.append(i.rect)
            rects.extend(uf.block_rect(i, b) for b in i.blocks)
        taken = []
        r = uf.place_tags(edge, scene.edges, taken, rects)
        self.assertEqual((round(r[2] - r[0]), round(r[3] - r[1])), (round(bw), round(bh)))
        self.assertFalse(any(uf._hit(r, q) for q in rects))
        self.assertFalse(any(uf._seg_in_rect(e, r) for e in scene.edges))

    def test_a_scenario_shows_the_codes_of_the_arrow_it_takes_and_may_choose_some(self):
        d = self.data()
        d["paths"]["T-2"]["codes"] = {"d": ["E2"]}
        flow = make_flow(d)
        scene = uf.build_path_scene(flow, "T-2", True)
        self.assertEqual(self.tags_of(scene), [[], ["E2"], []])
        d["paths"]["T-2"].pop("codes")
        scene = uf.build_path_scene(make_flow(d), "T-2", True)
        self.assertEqual(self.tags_of(scene)[1], ["E1", "E2", "E3", "E4", "E5"])
        self.assertTrue(all(not i.codes for i in scene.insts))   # the decision itself carries none
        self.assertEqual(self.tags_of(uf.build_path_scene(make_flow(d), "T-1", True)), [[], [], []])

    def test_a_scenario_with_codes_leaves_room_for_the_tags(self):
        d = self.data()
        scene = uf.build_path_scene(make_flow(d), "T-2", True)
        uf.render_scene(scene, "t")
        a, b = scene.insts[1], scene.insts[2]
        self.assertGreaterEqual(b.cx - a.cx - (a.w + b.w) / 2, uf.tags_size(5)[0] + 50)

    def test_two_screens_with_the_same_codes_are_a_warning(self):
        d = base_data()
        d["nodes"]["err"]["codes"] = ["E1", "E2"]
        d["nodes"]["other"] = {"type": "dialog", "title": "Other", "codes": ["E2", "E1"], "at": [2, 1]}
        d["edges"].append({"from": "d", "to": "other", "label": "Maybe"})
        d["edges"].append({"from": "other", "to": "m", "label": "OK"})
        w = uf.check_flow(make_flow(d))[1]["warnings"]
        self.assertTrue(any("err, other" in x and "same codes" in x for x in w))
        d["nodes"]["other"]["codes"] = ["E3"]
        self.assertFalse(any("same codes" in x for x in uf.check_flow(make_flow(d))[1]["warnings"]))

    def test_codes_must_be_a_list_of_strings(self):
        d = base_data()
        d["edges"][4]["codes"] = "E1"
        self.assertTrue(any("'codes' must be a list" in e for e in errors_of(d)))


class UnlabeledExitTests(unittest.TestCase):
    def warnings(self, d):
        return [w for w in uf.check_flow(make_flow(d))[1]["warnings"] if "no label" in w]

    def fork(self, kind_a=None, label_a=None, node_label=""):
        d = base_data()
        d["nodes"]["q"] = {"type": "decision", "label": node_label, "title": "Which?", "at": [3, 2]}
        d["nodes"]["x"] = {"type": "step", "title": "X", "at": [4, 2]}
        d["nodes"]["y"] = {"type": "step", "title": "Y", "at": [4, 3]}
        d["edges"] += [{"from": "x", "to": "m"}, {"from": "y", "to": "m"}]
        d["edges"] += [{"from": "err", "to": "q", "label": "More"}]
        a = {"from": "q", "to": "x"}
        if kind_a:
            a["kind"] = kind_a
        if label_a:
            a["label"] = label_a
        d["edges"] += [a, {"from": "q", "to": "y", "label": "Other"}]
        return d

    def test_a_diamond_exit_without_a_label_is_a_warning(self):
        w = self.warnings(self.fork())
        self.assertEqual(len(w), 1)
        self.assertIn("Which?", w[0])
        self.assertIn("Which? -> X", w[0])

    def test_labelled_exits_are_fine(self):
        self.assertEqual(self.warnings(self.fork(label_a="One")), [])

    def test_the_green_and_red_exits_of_an_ok_diamond_need_no_label(self):
        d = base_data()   # d is the "OK?" diamond: one green, one red
        d["edges"][4].pop("label")
        self.assertEqual(self.warnings(d), [])

    def test_green_or_red_does_not_excuse_a_diamond_without_the_ok_label(self):
        self.assertEqual(len(self.warnings(self.fork(kind_a="ok"))), 1)

    def test_an_arrow_into_an_end_needs_no_label(self):
        d = self.fork(label_a="One")
        d["nodes"]["y"] = {"type": "end_ok", "title": "Y", "at": [4, 3]}
        d["edges"] = [e for e in d["edges"] if e["from"] != "y"]
        for e in d["edges"]:
            if e["from"] == "q" and e["to"] == "y":
                e.pop("label")
        self.assertEqual(self.warnings(d), [])

    def test_a_merge_with_several_exits_must_label_them_and_hidden_ones_do_not_count(self):
        d = base_data()
        d["edges"].append({"from": "m", "to": "err"})
        self.assertEqual(len(self.warnings(d)), 2)   # m -> s and m -> err
        d["edges"][-1]["hidden"] = True
        self.assertEqual(self.warnings(d), [])


class DiamondSizeTests(unittest.TestCase):
    def test_only_two_diamond_sizes_whatever_the_text_or_the_arrows(self):
        d = base_data()
        d["nodes"]["d"]["label"] = "Long?"
        d["nodes"]["q"] = {"type": "decision", "label": "", "question": "A rather long question to answer?", "at": [3, 2]}
        d["nodes"]["x"] = {"type": "end_ok", "title": "X", "at": [4, 2]}
        d["nodes"]["m2"] = {"type": "merge", "at": [2, 1]}
        d["edges"] += [{"from": "err", "to": "q", "label": "More"}, {"from": "q", "to": "x", "label": "A"},
                       {"from": "q", "to": "m2", "label": "B"}, {"from": "q", "to": "m", "label": "C", "exit": "bottom"},
                       {"from": "m2", "to": "s", "label": "R"}, {"from": "m2", "to": "m", "label": "S"}]
        scene = uf.build_flow_scene(make_flow(d), True)
        uf.render_scene(scene, "t")
        sizes = {(i.type, i.w, i.h) for i in scene.insts if i.type in ("decision", "merge")}
        self.assertEqual(sizes, {("decision", uf.DECISION_SIZE, uf.DECISION_SIZE), ("merge", uf.MERGE_SIZE, uf.MERGE_SIZE)})

    def test_a_label_too_long_for_the_diamond_is_a_warning(self):
        d = base_data()
        d["nodes"]["d"]["label"] = "Certificate valid?"
        w = uf.check_flow(make_flow(d))[1]["warnings"]
        self.assertTrue(any("does not fit in the diamond" in x for x in w))


class SpacingTests2(unittest.TestCase):
    def test_a_question_does_not_widen_the_column_much(self):
        d = base_data()
        d["nodes"]["d"].update({"label": "", "question": "Is there a payment pending today?"})
        scene = uf.build_flow_scene(make_flow(d), True)
        d_inst = scene.by_id["d"]
        self.assertLessEqual(d_inst.hover, uf.QUESTION_W / 2 + 10)

    def test_the_last_label_of_a_hop_through_merges_names_it(self):
        d = base_data()
        d["edges"][5]["label"] = "Retry"    # err -> m
        d["edges"][1]["label"] = "Open"     # m -> s
        flow = make_flow(d)
        self.assertEqual(flow.chain_style(flow.resolve("err", "s"))[0], "Open")


class ReturnCardTests(unittest.TestCase):
    def data(self):
        d = base_data()
        d["nodes"]["back"] = {"type": "return", "title": "Back to the form", "text": "Nothing changes", "at": [4, 1]}
        d["edges"][5] = {"from": "err", "to": "back", "label": "OK"}
        d["edges"].append({"from": "back", "to": "s", "hidden": True})
        d["paths"]["T-2"] = {"title": "Retry", "steps": ["s", "d", "err", "back", "s"]}
        return d

    def test_a_return_card_may_stop_the_flow_and_a_hidden_edge_lets_scenarios_go_on(self):
        d = self.data()
        self.assertEqual(errors_of(d), [])
        d["edges"].pop()   # without the hidden edge the scenario cannot continue after it
        self.assertTrue(any("no edge between 'back' and 's'" in e for e in errors_of(d)))

    def test_a_return_card_is_a_dashed_neutral_card_with_two_lines(self):
        scene = uf.build_flow_scene(make_flow(self.data()), True)
        xml, _, _ = uf.render_scene(scene, "t")
        cells = [c for c in parse(xml)[0].iter("mxCell") if "Back to the form" in (c.get("value") or "")]
        self.assertEqual(len(cells), 1)
        self.assertIn("dashed=1", cells[0].get("style"))
        self.assertIn("Nothing changes", cells[0].get("value"))

    def test_a_scenario_draws_the_return_card(self):
        scene = uf.build_path_scene(make_flow(self.data()), "T-2", True)
        self.assertEqual([i.nid for i in scene.insts], ["s", "d", "err", "back", "s"])


class CompactGroupTests(unittest.TestCase):
    def data(self, compact):
        nodes = {"start": {"type": "start", "at": [0, 0]},
                 "big": {"type": "screen", "title": "Big", "at": [1, 0]},
                 "tall": {"type": "screen", "title": "Tall", "at": [1, 1]},
                 "a": {"type": "step", "title": "A", "at": [3, 1]},
                 "b": {"type": "step", "title": "B", "at": [3, 2]},
                 "c": {"type": "step", "title": "C", "at": [4, 2]},
                 "end": {"type": "end_ok", "title": "End", "at": [5, 2]}}
        edges = [{"from": "start", "to": "big"}, {"from": "big", "to": "tall", "label": "Next", "exit": "bottom", "entry": "top"},
                 {"from": "tall", "to": "a", "label": "Go"}, {"from": "a", "to": "b", "label": "Then"},
                 {"from": "b", "to": "c"}, {"from": "c", "to": "end"}]
        g = {"title": "Box", "nodes": ["a", "b", "c"]}
        if compact:
            g.update({"compact": True, "anchor": "a"})
        return {"title": "t", "nodes": nodes, "edges": edges, "groups": {"box": g}, "paths": {}}

    def laid(self, compact):
        scene = uf.build_flow_scene(make_flow(self.data(compact)), True)
        scene.layout_fn({}, {})
        return scene

    def test_a_compact_group_does_not_take_the_height_of_the_screens_in_its_rows(self):
        loose, tight = self.laid(False), self.laid(True)
        gap = lambda sc: sc.by_id["b"].cy - sc.by_id["a"].cy
        self.assertLess(gap(tight), gap(loose))

    def test_the_anchor_stays_on_its_row_and_members_keep_their_order(self):
        sc = self.laid(True)
        self.assertAlmostEqual(sc.by_id["a"].cy, sc.by_id["tall"].cy)
        self.assertGreater(sc.by_id["b"].cy, sc.by_id["a"].cy)
        self.assertGreater(sc.by_id["c"].cx, sc.by_id["b"].cx)
        self.assertEqual(sc.by_id["b"].cx, sc.by_id["a"].cx)

    def test_a_compact_group_does_not_push_the_rows_when_nothing_is_in_its_way(self):
        def rows(with_group):
            d = self.data(with_group)
            d["nodes"]["dlg"] = {"type": "dialog", "title": "Tall member", "at": [4, 1]}   # taller than the row above it
            d["edges"].append({"from": "a", "to": "dlg", "label": "Dlg", "exit": "top", "entry": "bottom"})
            d["groups"]["box"]["nodes"].append("dlg")
            if not with_group:
                d["groups"] = {}
            sc = uf.build_flow_scene(make_flow(d), True)
            sc.layout_fn({}, {})
            return sc.by_id["tall"].cy - sc.by_id["big"].cy
        self.assertEqual(rows(True), rows(False))

    def test_a_compact_group_pushes_the_row_when_it_would_touch_a_node(self):
        d = self.data(True)
        d["nodes"]["blocker"] = {"type": "screen", "title": "In the way", "at": [3, 0]}
        d["edges"].append({"from": "big", "to": "blocker", "label": "X"})
        sc = uf.build_flow_scene(make_flow(d), True)
        sc.layout_fn({}, {})
        blocker, a = sc.by_id["blocker"], sc.by_id["a"]
        self.assertGreaterEqual(a.cy - a.ext["up"] - blocker.cy, blocker.h / 2)

    def test_a_compact_group_renders_without_overlap(self):
        sc = uf.build_flow_scene(make_flow(self.data(True)), True)
        xml, _, _ = uf.render_scene(sc, "t")
        parse(xml)
        rects = [i.rect for i in sc.insts]
        for n, r in enumerate(rects):
            for q in rects[n + 1:]:
                self.assertFalse(uf._hit(r, q))


class SeveralBlocksTests(unittest.TestCase):
    """Two frameless compact groups: each lane has its own column widths, left-aligned and never overlapping."""
    def data(self):
        nodes = {"s": {"type": "start", "at": [0, 0]}, "m": {"type": "merge", "at": [1, 1]},
                 "a1": {"type": "screen", "title": "A1", "at": [2, 0]}, "a2": {"type": "step", "title": "A2", "at": [3, 0]},
                 "a3": {"type": "end_ok", "title": "A3", "at": [3, 1]},
                 "b1": {"type": "step", "title": "B1", "at": [2, 2]}, "b2": {"type": "screen", "title": "B2", "at": [3, 2]},
                 "b3": {"type": "end_ok", "title": "B3", "at": [3, 3]}}
        edges = [{"from": "s", "to": "m"}, {"from": "m", "to": "a1", "exit": "top", "entry": "left"},
                 {"from": "m", "to": "b1", "exit": "bottom", "entry": "left"}, {"from": "a1", "to": "a2"},
                 {"from": "a2", "to": "a3", "exit": "bottom", "entry": "top"}, {"from": "b1", "to": "b2"},
                 {"from": "b2", "to": "b3", "exit": "bottom", "entry": "top"}]
        groups = {"ga": {"nodes": ["a1", "a2", "a3"], "compact": True, "frame": False, "anchor": "a1"},
                  "gb": {"nodes": ["b1", "b2", "b3"], "compact": True, "frame": False, "anchor": "b1"}}
        return {"title": "t", "nodes": nodes, "edges": edges, "groups": groups, "paths": {}}

    def laid(self, d=None):
        sc = uf.build_flow_scene(make_flow(d or self.data()), True)
        sc.layout_fn({}, {})
        return sc

    def test_members_of_different_groups_may_share_a_cell(self):
        d = self.data()
        d["nodes"]["b1"]["at"] = [2, 0]
        d["groups"]["gb"]["anchor"] = "b1"
        d["nodes"]["b2"]["at"] = [3, 0]
        d["nodes"]["b3"]["at"] = [3, 1]
        self.assertEqual(errors_of(d), [])

    def test_blocks_start_on_the_same_left_edge(self):
        sc = self.laid()
        left = lambda ids: min(sc.by_id[k].cx - sc.by_id[k].w / 2 for k in ids)
        self.assertAlmostEqual(left(("a1", "a2", "a3")), left(("b1", "b2", "b3")))

    def test_blocks_do_not_overlap_vertically(self):
        sc = self.laid()
        a = [sc.by_id[k] for k in ("a1", "a2", "a3")]
        b = [sc.by_id[k] for k in ("b1", "b2", "b3")]
        self.assertLess(max(i.cy + i.h / 2 for i in a), min(i.cy - i.h / 2 for i in b))

    def test_a_block_beside_another_starts_after_it_and_may_share_its_rows(self):
        d = self.data()
        d["groups"]["gb"]["beside"] = "ga"
        d["nodes"]["b1"]["at"] = [2, 0]
        d["nodes"]["b2"]["at"] = [3, 0]
        d["nodes"]["b3"]["at"] = [3, 1]
        d["edges"][2] = {"from": "m", "to": "b1", "exit": "right", "entry": "left"}
        sc = self.laid(d)
        a_right = max(sc.by_id[k].cx + sc.by_id[k].w / 2 for k in ("a1", "a2", "a3"))
        b_left = min(sc.by_id[k].cx - sc.by_id[k].w / 2 for k in ("b1", "b2", "b3"))
        self.assertGreaterEqual(b_left, a_right + uf.GAP_X - 1)
        self.assertEqual(sc.by_id["b1"].cy, sc.by_id["a1"].cy)

    def test_beside_must_name_another_compact_group(self):
        d = self.data()
        d["groups"]["gb"]["beside"] = "nope"
        self.assertTrue(any("beside" in e for e in errors_of(d)))

    def test_blocks_are_pushed_apart_only_where_their_members_collide(self):
        d = self.data()
        for k in ("b1", "b2", "b3"):
            d["nodes"][k]["at"][1] -= 1   # same rows as the first block: anchors one row apart
        d["nodes"]["b1"]["at"] = [2, 1]
        sc = self.laid(d)
        a = [sc.by_id[k] for k in ("a1", "a2", "a3")]
        b = [sc.by_id[k] for k in ("b1", "b2", "b3")]
        for i in a:
            for j in b:
                self.assertFalse(uf._hit((i.cx - i.w / 2, i.cy - i.h / 2, i.cx + i.w / 2, i.cy + i.h / 2),
                                         (j.cx - j.w / 2, j.cy - j.h / 2, j.cx + j.w / 2, j.cy + j.h / 2)))

    def test_a_frameless_group_draws_no_box_and_keeps_the_arrows(self):
        sc = uf.build_flow_scene(make_flow(self.data()), True)
        xml, _, _ = uf.render_scene(sc, "t")
        self.assertNotIn(uf.C_GROUP, xml)
        self.assertNotIn(uf.C_GROUP_TAB, xml)
        self.assertEqual(xml.count('edge="1"'), 7)


class PortPositionTests(unittest.TestCase):
    def data(self, exit_at=None):
        d = {"title": "t", "nodes": {"a": {"type": "screen", "title": "A", "at": [1, 1]},
                                     "b": {"type": "step", "title": "B", "at": [0, 0]},
                                     "c": {"type": "step", "title": "C", "at": [0, 1]}},
             "edges": [{"from": "c", "to": "a", "exit": "right", "entry": "left"},
                       {"from": "a", "to": "b", "exit": "left", "entry": "bottom"}],
             "groups": {}, "paths": {}}
        if exit_at is not None:
            d["edges"][1]["exit_at"] = exit_at
        return d

    def ports(self, exit_at=None):
        sc = uf.build_flow_scene(make_flow(self.data(exit_at)), True)
        uf.lay_out_and_route(sc)
        return sc.edges[0]["_p1"], sc.edges[1]["_p0"], sc.by_id["a"].rect

    def test_exit_at_puts_the_exit_on_a_fraction_of_the_side(self):
        arrive, leave, (x1, y1, x2, y2) = self.ports(0.25)
        self.assertAlmostEqual(leave[1], y1 + 0.25 * (y2 - y1))
        self.assertLess(leave[1], arrive[1])   # above the arrow that arrives on the same side
        self.assertEqual(leave[0], x1)

    def test_the_other_arrows_do_not_move_when_one_is_placed(self):
        arrive, _, (x1, y1, x2, y2) = self.ports(0.25)
        self.assertAlmostEqual(arrive[1], (y1 + y2) / 2)

    def test_exit_at_must_be_a_fraction(self):
        self.assertTrue(any("exit_at" in e for e in errors_of(self.data(1.5))))
        self.assertFalse(any("exit_at" in e for e in errors_of(self.data(0.5))))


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


class ExportRetryTests(unittest.TestCase):
    def run_export(self, results):
        calls = []
        orig_once, orig_find = uf._export_once, uf.find_drawio
        uf._export_once = lambda *a: calls.append(a) or results[len(calls) - 1]
        uf.find_drawio = lambda: "/bin/true"
        try:
            ok = uf.export_png("a.drawio", "a.png", 100, 100)
        finally:
            uf._export_once, uf.find_drawio = orig_once, orig_find
        return ok, len(calls)

    def test_one_failure_is_retried_once(self):
        self.assertEqual(self.run_export([False, True]), (True, 2))

    def test_success_is_not_repeated(self):
        self.assertEqual(self.run_export([True]), (True, 1))

    def test_two_failures_give_up(self):
        self.assertEqual(self.run_export([False, False]), (False, 2))


if __name__ == "__main__":
    unittest.main()
