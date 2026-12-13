import importlib.util
import pathlib
import unittest

SCRIPT = (
    pathlib.Path(__file__).resolve().parents[1]
    / "plugins/kings-workspace/skills/board/scripts/flow.py"
)
spec = importlib.util.spec_from_file_location("flow", SCRIPT)
flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flow)


def build(statuses, **stage):
    cards = [{"id": f"C{i}", "stage": "s", "status": st} for i, st in enumerate(statuses)]
    return {"stages": [{"id": "s", "label": "Stage", **stage}], "cards": cards}


class StageStatusTests(unittest.TestCase):
    def status(self, statuses, **stage):
        data = build(statuses, **stage)
        return flow.stage_status(data["stages"][0], data["cards"])

    def test_all_done(self):
        self.assertEqual(self.status(["done", "Done"]), "done")

    def test_any_in_progress(self):
        self.assertEqual(self.status(["done", "in progress", "to do"]), "in progress")

    def test_none_started(self):
        self.assertEqual(self.status(["to do", "Backlog"]), "to do")

    def test_partly_done_counts_as_in_progress(self):
        self.assertEqual(self.status(["done", "to do"]), "in progress")

    def test_no_cards_is_to_do(self):
        self.assertEqual(self.status([]), "to do")

    def test_no_cards_uses_own_status(self):
        self.assertEqual(self.status([], status="done"), "done")

    def test_skipped_wins(self):
        self.assertEqual(self.status(["done"], skipped=True), "skipped")


class RenderTests(unittest.TestCase):
    def test_decision_is_rhombus_with_exits_and_card_ids(self):
        out = flow.render({
            "stages": [
                {"id": "s0", "label": "0 Investigation"},
                {"id": "d", "label": "Decision", "kind": "decision"},
                {"id": "s2", "label": "2 Infra"},
                {"id": "x", "label": "Discarded"},
            ],
            "edges": [
                {"from": "s0", "to": "d"},
                {"from": "d", "to": "s2", "label": "go"},
                {"from": "d", "to": "x", "label": "stop"},
            ],
            "cards": [{"id": "KB-1", "stage": "s0", "status": "done"}],
        })
        self.assertIn('d{"Decision"}', out)
        self.assertIn("d -- go --> s2", out)
        self.assertIn("d -- stop --> x", out)
        self.assertIn('s0["0 Investigation<br/>KB-1"]', out)
        self.assertIn("class s0 done", out)
        self.assertIn("class s2 todo", out)

    def test_skipped_is_dashed_class(self):
        out = flow.render({"stages": [{"id": "s", "label": "S", "skipped": True}]})
        self.assertIn("class s skipped", out)
        self.assertIn("stroke-dasharray", out)

    def test_quotes_in_labels_are_escaped(self):
        out = flow.render({"stages": [{"id": "s", "label": 'A "b"'}]})
        self.assertIn("A 'b'", out)

    def test_unknown_stage_in_card_fails(self):
        with self.assertRaises(ValueError):
            flow.render({"stages": [], "cards": [{"id": "C", "stage": "zz", "status": "done"}]})

    def test_unknown_stage_in_edge_fails(self):
        with self.assertRaises(ValueError):
            flow.render({"stages": [{"id": "a", "label": "A"}], "edges": [{"from": "a", "to": "b"}]})

    def test_invalid_id_fails(self):
        with self.assertRaises(ValueError):
            flow.render({"stages": [{"id": "a b", "label": "A"}]})


if __name__ == "__main__":
    unittest.main()
