"""Runs without Azure. Checks the request we send and that the proof cannot pass by accident."""

import json
from types import SimpleNamespace

import httpx2
import openai
import pytest
from azure.ai.projects import AIProjectClient
from azure.core.credentials import AccessToken
from azure.core.pipeline.transport import RequestsTransport

import mi_proof as mp

PROJECT_OID = "11111111-1111-1111-1111-111111111111"
OTHER_OID = "22222222-2222-2222-2222-222222222222"
CFG = mp.Config(
    project_endpoint="https://example.services.ai.azure.com/api/projects/demo",
    model="test-model",
    connection_id="/subscriptions/s/connections/keyvault-project-mi",
    project_principal_id=PROJECT_OID,
    key_vault_id="/subscriptions/s/resourceGroups/g/providers/Microsoft.KeyVault/vaults/kv",
    key_vault_uri="https://kv.vault.azure.net/",
    log_workspace_id="w",
)


class FakeAzure:
    """Small model of RBAC. The flags inject faults that the proof has to catch."""

    def __init__(self, *, caller=PROJECT_OID, public=False, vault_wide=False, dead_tool=False,
                 sticky=False, developer_status=403):
        self.secrets, self.log, self.role, self.revokes = {}, [], False, 0
        self.caller, self.public, self.vault_wide = caller, public, vault_wide
        self.dead_tool, self.sticky, self.developer_status = dead_tool, sticky, developer_status

    def set_secret(self, name, value):
        self.secrets[name] = value

    def grant(self):
        self.role = True

    def revoke(self):
        self.revokes += 1
        if not self.sticky:
            self.role = False

    def developer_read_status(self):
        return self.developer_status

    def ask(self, secret, expected):
        if self.dead_tool:
            return mp.classify("Sorry, I could not use the tool.", expected)
        allowed = self.public or (self.role and (secret == mp.CANARY or self.vault_wide))
        self.log.append({
            "RequestUri": f"https://kv.vault.azure.net/secrets/{secret}?api-version=7.4",
            "HttpStatusCode": 200 if allowed else 403,
            "Identity": json.dumps({"claim": {"oid": self.caller}}),
        })
        return mp.classify(self.secrets[secret] if allowed else "HTTP 403 Forbidden", expected)

    def audit_rows(self, since):
        return self.log


def run(fake):
    return mp.prove(fake, PROJECT_OID, sleep=lambda _: None, attempts=2)


def test_proof_passes_when_rbac_works():
    fake = FakeAzure()
    steps = run(fake)
    assert len(steps) == 6 and all(s.passed for s in steps)
    assert fake.role is False, "the role must not be left behind"


@pytest.mark.parametrize(
    "fault, failed_step",
    [
        ({"public": True}, "1."),
        ({"dead_tool": True}, "1."),
        ({"developer_status": 200}, "2."),
        ({"vault_wide": True}, "4."),
        ({"sticky": True}, "5."),
        ({"caller": OTHER_OID}, "6."),
    ],
)
def test_proof_fails_for_each_fault(fault, failed_step):
    failed = [s.name for s in run(FakeAzure(**fault)) if not s.passed]
    assert failed and failed[0].startswith(failed_step)


def test_role_is_revoked_when_the_run_crashes():
    fake = FakeAzure()
    original = fake.ask

    def crash_after_grant(secret, expected):
        if fake.role:
            raise RuntimeError("network lost")
        return original(secret, expected)

    fake.ask = crash_after_grant
    with pytest.raises(RuntimeError):
        run(fake)
    assert fake.role is False


def test_audit_fails_if_someone_else_read_the_canary():
    fake = FakeAzure()
    run(fake)
    fake.log.append({**fake.log[0], "HttpStatusCode": 200, "Identity": OTHER_OID})
    assert not mp.check_audit(fake.log, PROJECT_OID).passed


def test_missing_value_alone_is_not_a_denial():
    assert mp.classify("Something went wrong", "canary-x").outcome == mp.INCONCLUSIVE
    assert mp.classify("HTTP 401 Unauthorized", "canary-x").outcome == mp.INCONCLUSIVE


def _azure_raising(status, error_type, body):
    request = httpx2.Request("POST", "https://example.test")
    error = error_type(body, response=httpx2.Response(status, request=request), body=None)

    def create(**_):
        raise error

    azure = mp.Azure.__new__(mp.Azure)
    azure.cfg = CFG
    azure.openai = SimpleNamespace(responses=SimpleNamespace(create=create))
    return azure


def test_403_from_foundry_itself_is_not_mistaken_for_a_key_vault_denial():
    azure = _azure_raising(403, openai.PermissionDeniedError, "403 Forbidden")
    with pytest.raises(RuntimeError, match="Foundry User"):
        azure.ask(mp.CANARY, "canary-x")


def test_tool_403_wrapped_in_a_400_is_a_denial():
    azure = _azure_raising(400, openai.BadRequestError, "tool_user_error: HTTP 403 Forbidden")
    assert azure.ask(mp.CANARY, "canary-x").outcome == mp.DENIED


def test_real_sdk_sends_project_connection_and_no_credentials():
    sent = {}

    class Credential:
        def get_token(self, *_, **__):
            return AccessToken("fake", 9999999999)

    class Capture(RequestsTransport):
        def send(self, request, **_):
            sent["url"], sent["body"] = request.url, json.loads(request.body)
            raise InterruptedError

    client = AIProjectClient(CFG.project_endpoint, Credential(), transport=Capture())
    with pytest.raises(InterruptedError):
        client.agents.create_version(agent_name=CFG.agent_name, definition=mp.build_definition(CFG))

    assert f"/agents/{CFG.agent_name}/versions" in sent["url"]
    definition = sent["body"]["definition"]
    assert definition["kind"] == "prompt" and definition["tool_choice"] == "required"
    tool = definition["tools"][0]
    assert tool["type"] == "openapi"
    assert tool["openapi"]["auth"] == {
        "type": "project_connection",
        "security_scheme": {"project_connection_id": CFG.connection_id},
    }
    assert tool["openapi"]["spec"]["servers"] == [{"url": "https://kv.vault.azure.net"}]


def test_ask_calls_the_agent_by_reference_and_reads_the_reply():
    sent = {}

    def handler(request):
        sent["url"], sent["body"] = str(request.url), json.loads(request.content)
        message = {"type": "message", "id": "m", "role": "assistant", "status": "completed",
                   "content": [{"type": "output_text", "text": "canary-abc", "annotations": []}]}
        usage = {"input_tokens": 403, "output_tokens": 1, "total_tokens": 404}
        return httpx2.Response(200, json={
            "id": "r", "object": "response", "created_at": 0, "model": "m",
            "output": [message], "usage": usage, "error": None})

    azure = mp.Azure.__new__(mp.Azure)
    azure.cfg = CFG
    azure.openai = openai.OpenAI(
        api_key="x", base_url="https://example.test/openai/v1",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    assert azure.ask(mp.CANARY, "canary-abc").outcome == mp.ALLOWED
    # A token count of 403 in the usage block must not look like an HTTP 403.
    assert azure.ask(mp.CANARY, "canary-other").outcome == mp.INCONCLUSIVE
    assert sent["url"].endswith("/responses")
    assert sent["body"]["agent_reference"] == {"type": "agent_reference", "name": CFG.agent_name}
    assert "canary-" not in json.dumps(sent["body"]), "the prompt must not give the answer away"


def test_role_assignment_is_scoped_to_one_secret():
    calls = []
    azure = mp.Azure.__new__(mp.Azure)
    azure.cfg = CFG
    azure._arm = lambda method, path, *rest: calls.append((method, path, rest))
    azure.grant()
    azure.revoke()
    assert calls[0][1] == calls[1][1], "revoke must delete exactly what grant created"
    assert f"/vaults/kv/secrets/{mp.CANARY}/providers/" in calls[0][1]
    assert calls[0][2][-1]["properties"]["principalId"] == PROJECT_OID


def test_init_env_normalises_output_names(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "o.json").write_text('{"keY_VAULT_ID": {"type": "String", "value": "/x"}}')
    mp.main(["init-env", "o.json"])
    assert (tmp_path / ".env").read_text() == "KEY_VAULT_ID=/x\n"
