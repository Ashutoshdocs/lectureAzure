"""Run with the project's Python:  .venv python -m unittest discover tests"""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from chat import Conversation  # noqa: E402
from main import create_app  # noqa: E402


class FakeClient:
    """Records each request and replies like the streaming API does."""

    def __init__(self):
        self.requests, self.fail = [], False
        self.chat = NS(completions=NS(create=self.create))

    def create(self, **kwargs):
        self.requests.append(kwargs)
        if self.fail:
            raise RuntimeError("boom")
        n = len(self.requests)
        return iter([
            NS(choices=[NS(delta=NS(content="reply "))], usage=None),
            NS(choices=[NS(delta=NS(content=str(n)))], usage=None),
            NS(choices=[], usage=NS(prompt_tokens=5, completion_tokens=2, total_tokens=7)),
        ])


CONFIG = {"system_prompt": "Be brief.", "max_turns": 2}


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeClient()
        self.app = create_app(self.fake, "chat-model", CONFIG)
        self.web = self.app.test_client()

    def ask(self, text, web=None):
        res = (web or self.web).post("/api/chat", json={"message": text})
        return [json.loads(line) for line in res.text.splitlines()]

    def sent(self):
        return [m["content"] for m in self.fake.requests[-1]["messages"]]

    def test_reply_streams_with_usage(self):
        self.assertEqual(self.ask("one"), [
            {"text": "reply "}, {"text": "1"}, {"usage": {"input": 5, "output": 2, "total": 7}}])

    def test_follow_up_resends_history(self):
        self.ask("one"), self.ask("two")
        self.assertEqual(self.sent(), ["Be brief.", "one", "reply 1", "two"])

    def test_old_turns_are_dropped(self):
        self.ask("one"), self.ask("two"), self.ask("three")
        self.assertEqual(self.sent(), ["Be brief.", "two", "reply 2", "three"])

    def test_one_turn_sends_no_history(self):
        chat = Conversation(self.fake, "m", "s", max_turns=1)
        list(chat.ask("one")), list(chat.ask("two"))
        self.assertEqual(self.sent(), ["s", "two"])

    def test_failed_request_is_not_saved(self):
        self.fake.fail = True
        self.assertIn("boom", self.ask("one")[0]["error"])
        self.fake.fail = False
        self.ask("two")
        self.assertEqual(self.sent(), ["Be brief.", "two"])

    def test_browsers_do_not_share_history(self):
        self.ask("one"), self.ask("other", self.app.test_client())
        self.assertEqual(self.sent(), ["Be brief.", "other"])

    def test_reset_clears_history(self):
        self.ask("one")
        self.web.post("/api/reset", json={})
        self.ask("two")
        self.assertEqual(self.sent(), ["Be brief.", "two"])

    def test_bad_input_is_rejected(self):
        for body in ({"message": "  "}, {"message": 5}, [], {"message": "x" * 8001}):
            self.assertEqual(self.web.post("/api/chat", json=body).status_code, 400)
        self.assertEqual(self.web.post("/api/chat", data="message=hi").status_code, 415)
        self.assertEqual(self.web.get("/", headers={"Host": "evil.example"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
