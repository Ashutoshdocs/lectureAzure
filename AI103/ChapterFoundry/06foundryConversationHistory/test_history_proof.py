"""No Azure needed: the real OpenAI SDK talks to a simulated conversation server."""

import json
import re

import httpx2
import openai
import pytest

import history_proof as hp


class FakeServer:
    def __init__(self, store=True, use_history=True, shared=False, delete_works=True):
        self.store, self.use_history = store, use_history
        self.shared, self.delete_works = shared, delete_works
        self.data, self.created, self.deletes = {}, 0, []

    def __call__(self, request):
        path, body = request.url.path, json.loads(request.content or b"{}")
        if path.endswith("/responses"):
            return self.respond(body)
        if request.method == "POST":
            self.created += 1
            cid = f"conv_{self.created}"
            self.data[cid] = []
            return httpx2.Response(200, json={"id": cid, "object": "conversation", "created_at": 0, "metadata": {}})
        cid = re.search(r"conv_\d+", path)[0]
        if request.method == "DELETE":
            self.deletes.append(cid)
            if self.delete_works:
                self.data.pop(cid)
            return httpx2.Response(200, json={"id": cid, "object": "conversation.deleted", "deleted": True})
        if cid not in self.data:
            return httpx2.Response(404, json={"error": {"message": "not found"}})
        items = self.data[cid] if self.store else []
        return httpx2.Response(200, json={"object": "list", "data": items, "has_more": False,
                                          "first_id": None, "last_id": None})

    def respond(self, body):
        cid, text = body["conversation"], body["input"]
        assert body["agent_reference"]["name"] == "a"
        pool = self.data.values() if self.shared else [self.data[cid]]
        history = json.dumps(list(pool)) if self.use_history else ""
        found = re.search(r"mango-[0-9a-f]{8}", history)
        reply = "OK" if "Reply only" in text else (found[0] if found else "I do not know.")
        for role, kind, value in (("user", "input_text", text), ("assistant", "output_text", reply)):
            self.data[cid].append({"id": f"m{len(self.data[cid])}", "type": "message", "role": role,
                                   "status": "completed",
                                   "content": [{"type": kind, "text": value, "annotations": []}]})
        return httpx2.Response(200, json={
            "id": "r", "object": "response", "created_at": 0, "model": "m", "error": None,
            "output": [self.data[cid][-1]],
            "usage": {"input_tokens": 50 + len(history), "output_tokens": 1, "total_tokens": 51}})


def run(server):
    http = httpx2.Client(transport=httpx2.MockTransport(server))
    client = openai.OpenAI(api_key="x", base_url="https://example.test/openai/v1", http_client=http)
    return hp.prove(client, "a")


def test_passes_when_history_works_and_cleans_up():
    server = FakeServer()
    assert run(server)
    assert server.data == {} and sorted(server.deletes) == ["conv_1", "conv_2"]


@pytest.mark.parametrize("fault, step", [
    ({"store": False}, "1."),
    ({"use_history": False}, "2."),
    ({"shared": True}, "3."),
    ({"delete_works": False}, "5."),
])
def test_fails_for_each_fault(fault, step, capsys):
    assert not run(FakeServer(**fault))
    assert f"[FAIL] {step}" in capsys.readouterr().out
