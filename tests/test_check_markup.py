import importlib.util
import json
import pathlib
import subprocess
import unittest
from unittest import mock

SCRIPT = (
    pathlib.Path(__file__).resolve().parents[1]
    / "plugins/kings-general/skills/notion-manage/scripts/check_markup.py"
)
spec = importlib.util.spec_from_file_location("check_markup", SCRIPT)
check_markup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_markup)


def reply(stdout, code=0, stderr=""):
    return subprocess.CompletedProcess([], code, stdout, stderr)


class FailedCalls(unittest.TestCase):
    def main(self, *answers):
        with mock.patch.object(check_markup.subprocess, "run", side_effect=list(answers)), \
                mock.patch.object(check_markup.sys, "argv", ["check_markup.py", "page-1"]):
            with self.assertRaises(SystemExit) as raised:
                check_markup.main()
        return raised.exception.code

    def test_a_failing_ntn_is_an_error_never_clean(self):
        code = self.main(reply("", 1, "not logged in"))
        self.assertIn("not logged in", str(code))
        self.assertNotEqual(code, 0)

    def test_an_api_error_is_an_error(self):
        code = self.main(reply(json.dumps({"object": "error", "status": 404, "message": "no page"})))
        self.assertIn("no page", str(code))

    def test_a_page_that_answers_is_checked(self):
        page = reply(json.dumps({"object": "page", "properties": {}}))
        blocks = reply(json.dumps({"object": "list", "results": [], "has_more": False}))
        self.assertEqual(self.main(page, blocks), 0)


if __name__ == "__main__":
    unittest.main()
