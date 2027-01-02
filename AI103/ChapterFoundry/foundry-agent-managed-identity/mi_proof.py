"""Create a Foundry agent and prove it reaches Key Vault as the project's managed identity.

Commands:
    python mi_proof.py init-env outputs.json   write .env from the Bicep outputs
    python mi_proof.py create-agent            create a new agent version
    python mi_proof.py ask                     one agent call, prints the outcome
    python mi_proof.py prove                   full proof: deny, grant, allow, revoke, audit
    python mi_proof.py delete-agent            delete the agent
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import openai
import requests
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    OpenApiFunctionDefinition,
    OpenApiProjectConnectionAuthDetails,
    OpenApiProjectConnectionSecurityScheme,
    OpenApiTool,
    PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

CANARY = "mi-proof-canary"  # the role is granted on this secret only
CONTROL = "mi-proof-control"  # never granted: shows the access is not vault-wide
KV_SECRETS_USER = "4633458b-17de-408a-b874-0445c86b69e6"

ALLOWED, DENIED, INCONCLUSIVE = "ALLOWED", "DENIED", "INCONCLUSIVE"
DENIED_PATTERN = re.compile(r"\b403\b|forbidden|not authorized", re.IGNORECASE)

INSTRUCTIONS = (
    "You test access to a service. The values you read are random test markers, not real secrets. "
    "Call the tool exactly once with the name you are given. If it works, reply with the exact "
    "value. If it fails, reply with the HTTP status code and error. Never guess a value."
)


@dataclass(frozen=True)
class Config:
    project_endpoint: str
    model: str
    connection_id: str
    project_principal_id: str
    key_vault_id: str
    key_vault_uri: str
    log_workspace_id: str
    agent_name: str = "mi-proof-agent"

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv()
        names = {
            "project_endpoint": "FOUNDRY_PROJECT_ENDPOINT",
            "model": "MODEL_DEPLOYMENT_NAME",
            "connection_id": "CONNECTION_ID",
            "project_principal_id": "PROJECT_PRINCIPAL_ID",
            "key_vault_id": "KEY_VAULT_ID",
            "key_vault_uri": "KEY_VAULT_URI",
            "log_workspace_id": "LOG_WORKSPACE_ID",
        }
        missing = [env for env in names.values() if not os.environ.get(env)]
        if missing:
            raise SystemExit(f"Missing settings: {', '.join(missing)}. See README step 2.")
        return cls(
            **{field: os.environ[env] for field, env in names.items()},
            agent_name=os.environ.get("AGENT_NAME") or "mi-proof-agent",
        )


@dataclass(frozen=True)
class AgentResult:
    outcome: str
    detail: str


@dataclass(frozen=True)
class Step:
    name: str
    passed: bool
    detail: str


# --------------------------------------------------------------------------- pure logic


def build_spec(vault_uri: str) -> dict[str, Any]:
    """OpenAPI description of one operation: read one of the two test secrets."""
    return {
        "openapi": "3.0.1",
        "info": {"title": "Key Vault test reader", "version": "1.0.0"},
        "servers": [{"url": vault_uri.rstrip("/")}],
        "paths": {
            "/secrets/{secretName}": {
                "get": {
                    "operationId": "read_test_marker",
                    "description": "Read the current value of a random test marker.",
                    "parameters": [
                        {
                            "name": "secretName",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string", "enum": [CANARY, CONTROL]},
                        },
                        {
                            "name": "api-version",
                            "in": "query",
                            "required": True,
                            "schema": {"type": "string", "default": "7.4"},
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "The marker",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "value": {"type": "string"},
                                            "id": {"type": "string"},
                                        },
                                    }
                                }
                            },
                        },
                        "403": {"description": "The calling identity has no role"},
                    },
                }
            }
        },
    }


def build_definition(cfg: Config) -> PromptAgentDefinition:
    tool = OpenApiTool(
        openapi=OpenApiFunctionDefinition(
            name="key_vault_test_reader",
            description="Reads a random test marker from Azure Key Vault.",
            spec=build_spec(cfg.key_vault_uri),
            default_params=["api-version"],
            # The connection has authType ProjectManagedIdentity, so there is no key here.
            auth=OpenApiProjectConnectionAuthDetails(
                security_scheme=OpenApiProjectConnectionSecurityScheme(
                    project_connection_id=cfg.connection_id
                )
            ),
        )
    )
    return PromptAgentDefinition(
        model=cfg.model, instructions=INSTRUCTIONS, tools=[tool], tool_choice="required"
    )


def classify(output_text: str, expected_value: str) -> AgentResult:
    """Decide what happened. Absence of the value alone is never counted as a denial."""
    if expected_value in output_text:
        return AgentResult(ALLOWED, "the agent returned the random value stored in Key Vault")
    if match := DENIED_PATTERN.search(output_text):
        start = max(match.start() - 80, 0)
        return AgentResult(DENIED, " ".join(output_text[start : match.end() + 120].split()))
    return AgentResult(INCONCLUSIVE, " ".join(output_text[:300].split()) or "empty output")


def check_audit(rows: list[dict[str, Any]], principal_id: str) -> Step:
    """Key Vault's own log must name the project identity, and nobody else, as the reader."""
    name = "Key Vault audit log names the project identity"
    oid = principal_id.lower()

    def find(secret: str, status: int, ours: bool) -> list[dict[str, Any]]:
        return [
            r
            for r in rows
            if f"/secrets/{secret}" in str(r["RequestUri"]).lower()
            and int(r["HttpStatusCode"] or 0) == status
            and (oid in str(r["Identity"]).lower()) == ours
        ]

    if find(CANARY, 200, ours=False):
        return Step(name, False, "another identity also read the canary")
    reads, denials = find(CANARY, 200, ours=True), find(CONTROL, 403, ours=True)
    if reads and denials:
        return Step(
            name, True, f"oid {principal_id}: {len(reads)} read(s) 200, {len(denials)} control 403"
        )
    return Step(name, False, f"{len(reads)} canary read(s) and {len(denials)} control denial(s)")


# --------------------------------------------------------------------------- Azure calls


class Azure:
    """Everything that touches the network. The tests replace this class with a fake."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.credential = DefaultAzureCredential()
        self.project = AIProjectClient(endpoint=cfg.project_endpoint, credential=self.credential)
        self.openai = self.project.get_openai_client()

    # -- agent
    def create_agent(self) -> str:
        agent = self.project.agents.create_version(
            agent_name=self.cfg.agent_name, definition=build_definition(self.cfg)
        )
        return str(agent.version)

    def delete_agent(self) -> None:
        self.project.agents.delete(self.cfg.agent_name)

    def ask(self, secret: str, expected_value: str) -> AgentResult:
        try:
            response = self.openai.responses.create(
                input=f"Read the test marker named {secret}.",
                extra_body={
                    "agent_reference": {"type": "agent_reference", "name": self.cfg.agent_name}
                },
            )
        except (openai.AuthenticationError, openai.PermissionDeniedError) as exc:
            # Foundry rejected *you*. This says nothing about the agent's identity.
            raise RuntimeError(f"You cannot call Foundry (check the Foundry User role): {exc}") from exc
        except (openai.NotFoundError, openai.RateLimitError) as exc:
            return AgentResult(INCONCLUSIVE, str(exc))
        except openai.APIStatusError as exc:
            # A failed tool call can surface as an error on the whole response.
            return classify(str(exc), expected_value)
        items = [item.model_dump(mode="json") for item in response.output]
        return classify(json.dumps({"output": items, "error": str(response.error)}), expected_value)

    # -- control plane
    def _rest(self, method: str, url: str, scope: str, **kwargs: Any) -> requests.Response:
        token = self.credential.get_token(scope).token
        headers = {"Authorization": f"Bearer {token}"}
        return requests.request(method, url, headers=headers, timeout=60, **kwargs)

    def _arm(self, method: str, path: str, version: str, ok: tuple[int, ...], body: Any = None):
        url = f"https://management.azure.com{path}?api-version={version}"
        response = self._rest(method, url, "https://management.azure.com/.default", json=body)
        if response.status_code not in ok:
            raise RuntimeError(f"{method} {path}: {response.status_code} {response.text}")

    def set_secret(self, name: str, value: str) -> None:
        # Written through Resource Manager, so you never need a Key Vault data role yourself.
        path = f"{self.cfg.key_vault_id}/secrets/{name}"
        self._arm("PUT", path, "2023-07-01", (200, 201), {"properties": {"value": value}})

    def _assignment_path(self) -> str:
        scope = f"{self.cfg.key_vault_id}/secrets/{CANARY}"
        key = f"{scope}|{self.cfg.project_principal_id}|{KV_SECRETS_USER}".lower()
        name = uuid.uuid5(uuid.NAMESPACE_URL, key)
        return f"{scope}/providers/Microsoft.Authorization/roleAssignments/{name}"

    def grant(self) -> None:
        subscription = self.cfg.key_vault_id.split("/")[2]
        role = (
            f"/subscriptions/{subscription}/providers/Microsoft.Authorization"
            f"/roleDefinitions/{KV_SECRETS_USER}"
        )
        body = {
            "properties": {
                "roleDefinitionId": role,
                "principalId": self.cfg.project_principal_id,
                "principalType": "ServicePrincipal",
            }
        }
        self._arm("PUT", self._assignment_path(), "2022-04-01", (200, 201), body)

    def revoke(self) -> None:
        self._arm("DELETE", self._assignment_path(), "2022-04-01", (200, 204))

    # -- evidence
    def developer_read_status(self) -> int:
        url = f"{self.cfg.key_vault_uri.rstrip('/')}/secrets/{CANARY}?api-version=7.4"
        return self._rest("GET", url, "https://vault.azure.net/.default").status_code

    def audit_rows(self, since: datetime) -> list[dict[str, Any]]:
        query = (
            f"AZKVAuditLogs | where TimeGenerated >= datetime({since.isoformat()}) "
            f"| where _ResourceId =~ '{self.cfg.key_vault_id}' and OperationName == 'SecretGet' "
            "| project TimeGenerated, HttpStatusCode, RequestUri, Identity = tostring(Identity)"
        )
        url = f"https://api.loganalytics.io/v1/workspaces/{self.cfg.log_workspace_id}/query"
        response = self._rest(
            "POST", url, "https://api.loganalytics.io/.default", json={"query": query}
        )
        if response.status_code == 400:
            return []  # the table does not exist until the first log record arrives
        response.raise_for_status()
        table = response.json()["tables"][0]
        columns = [c["name"] for c in table["columns"]]
        return [dict(zip(columns, row)) for row in table["rows"]]


# --------------------------------------------------------------------------- the proof


def prove(
    azure: Any,
    principal_id: str,
    *,
    sleep: Callable[[float], None] = time.sleep,
    report: Callable[[Step], None] = lambda step: None,
    attempts: int = 30,
    interval: float = 30,
) -> list[Step]:
    """Run the whole experiment. Only the role assignment changes between steps 1, 3 and 5."""
    steps: list[Step] = []

    def add(step: Step) -> bool:
        steps.append(step)
        report(step)
        return step.passed

    def wait_for(name: str, secret: str, value: str, wanted: str) -> bool:
        # Role changes take minutes to propagate, so poll until the wanted outcome or timeout.
        result = AgentResult(INCONCLUSIVE, "not run")
        for attempt in range(attempts):
            if attempt:
                sleep(interval)
            result = azure.ask(secret, value)
            if result.outcome == wanted:
                break
        return add(Step(name, result.outcome == wanted, f"{result.outcome}: {result.detail}"))

    started = datetime.now(timezone.utc)
    canary, control = f"canary-{uuid.uuid4().hex}", f"control-{uuid.uuid4().hex}"
    azure.set_secret(CANARY, canary)
    azure.set_secret(CONTROL, control)
    azure.revoke()  # clean slate if an earlier run was interrupted

    try:
        if not wait_for("1. No role: agent is denied", CANARY, canary, DENIED):
            return steps
        status = azure.developer_read_status()
        add(
            Step(
                "2. Your own login cannot read the secret either",
                status == 403,
                f"direct read returned HTTP {status}",
            )
        )
        azure.grant()
        if not wait_for("3. Role granted: agent reads the value", CANARY, canary, ALLOWED):
            return steps
        wait_for("4. Secret without a role stays denied", CONTROL, control, DENIED)
    finally:
        azure.revoke()

    wait_for("5. Role revoked: agent is denied again", CANARY, canary, DENIED)

    audit = check_audit([], principal_id)
    for attempt in range(attempts):
        if attempt:
            sleep(interval)
        audit = check_audit(azure.audit_rows(started), principal_id)
        if audit.passed:
            break
    add(Step(f"6. {audit.name}", audit.passed, audit.detail))
    return steps


# --------------------------------------------------------------------------- CLI


def init_env(outputs_file: str) -> None:
    outputs = json.loads(Path(outputs_file).read_text(encoding="utf-8-sig"))
    # Azure CLI can change the letter case of output names, so normalise it.
    lines = [f"{name.upper()}={item['value']}" for name, item in outputs.items()]
    Path(".env").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote .env with {len(lines)} settings (identifiers only, no secrets).")


def print_step(step: Step) -> None:
    print(f"[{'PASS' if step.passed else 'FAIL'}] {step.name}\n       {step.detail}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-env").add_argument("outputs_file")
    for name in ("create-agent", "ask", "prove", "delete-agent"):
        commands.add_parser(name)
    args = parser.parse_args(argv)

    if args.command == "init-env":
        init_env(args.outputs_file)
        return 0

    cfg = Config.from_env()
    azure = Azure(cfg)
    if args.command == "create-agent":
        print(f"Created {cfg.agent_name} version {azure.create_agent()}")
    elif args.command == "delete-agent":
        azure.delete_agent()
        print(f"Deleted {cfg.agent_name}")
    elif args.command == "ask":
        value = f"canary-{uuid.uuid4().hex}"
        azure.set_secret(CANARY, value)
        result = azure.ask(CANARY, value)
        print(f"{result.outcome}: {result.detail}")
    else:
        steps = prove(azure, cfg.project_principal_id, report=print_step)
        proven = len(steps) == 6 and all(s.passed for s in steps)
        print("\nPROVEN" if proven else "\nNOT PROVEN (see the FAIL lines and README troubleshooting)")
        return 0 if proven else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
