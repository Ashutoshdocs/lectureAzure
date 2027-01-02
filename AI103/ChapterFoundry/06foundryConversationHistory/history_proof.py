"""Prove that a Foundry agent's conversation history exists on the server and reaches the model.

Needs FOUNDRY_PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME. Creates a temporary agent and two
conversations, and deletes them at the end.
"""

from __future__ import annotations

import os
import sys
import uuid
from typing import Any

import openai

AGENT_NAME = "history-proof-script"
INSTRUCTIONS = (
    "Answer in one short sentence using only this conversation. If the user asks for a code word "
    "that is not in this conversation, reply exactly: I do not know. Never guess."
)
QUESTION = "What is my code word?"


def show(name: str, passed: bool, detail: str) -> bool:
    print(f"[{'PASS' if passed else 'FAIL'}] {name}\n       {detail}", flush=True)
    return passed


def prove(client: Any, agent_name: str) -> bool:
    agent = {"agent_reference": {"type": "agent_reference", "name": agent_name}}

    def ask(conversation_id: str, text: str) -> Any:
        return client.responses.create(conversation=conversation_id, input=text, extra_body=agent)

    def stored_text(conversation_id: str) -> str:
        items = client.conversations.items.list(conversation_id, order="asc")
        return "\n".join(item.model_dump_json() for item in items)

    code = f"mango-{uuid.uuid4().hex[:8]}"  # random, so the model cannot guess it
    main, control = client.conversations.create(), client.conversations.create()
    deleted = False
    results = []
    print(f"Conversation A: {main.id}\nConversation B: {control.id}\nCode word:      {code}\n")
    try:
        ask(main.id, f"My code word is {code}. Reply only with OK.")
        results.append(show(
            "1. The message is stored on the server",
            code in stored_text(main.id),
            "read back using only the conversation ID",
        ))

        recall = ask(main.id, QUESTION)
        results.append(show(
            "2. Same conversation: the agent remembers",
            code in recall.output_text, f"reply: {recall.output_text}",
        ))

        blank = ask(control.id, QUESTION)
        results.append(show(
            "3. New conversation: the agent does not know",
            bool(blank.output_text) and code not in blank.output_text,
            f"reply: {blank.output_text}",
        ))

        with_history, without = recall.usage.input_tokens, blank.usage.input_tokens
        results.append(show(
            "4. The history was sent to the model",
            with_history > without,
            f"same question: {with_history} input tokens with history, {without} without",
        ))

        client.conversations.delete(main.id)
        deleted = True
        try:
            gone = code not in stored_text(main.id)
            detail = "the conversation can still be opened"
        except openai.NotFoundError:
            gone, detail = True, "the server now answers 404 for conversation A"
        results.append(show("5. Deleted conversation: the history is gone", gone, detail))
    finally:
        client.conversations.delete(control.id)
        if not deleted:
            client.conversations.delete(main.id)
    return all(results)


def main() -> int:
    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import PromptAgentDefinition
    from azure.identity import DefaultAzureCredential

    missing = [n for n in ("FOUNDRY_PROJECT_ENDPOINT", "MODEL_DEPLOYMENT_NAME") if not os.environ.get(n)]
    if missing:
        raise SystemExit(f"Set {' and '.join(missing)} first. See the README.")

    project = AIProjectClient(os.environ["FOUNDRY_PROJECT_ENDPOINT"], DefaultAzureCredential())
    project.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=os.environ["MODEL_DEPLOYMENT_NAME"], instructions=INSTRUCTIONS
        ),
    )
    try:
        passed = prove(project.get_openai_client(), AGENT_NAME)
    finally:
        project.agents.delete(AGENT_NAME)
    print("\nPROVEN" if passed else "\nNOT PROVEN")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
