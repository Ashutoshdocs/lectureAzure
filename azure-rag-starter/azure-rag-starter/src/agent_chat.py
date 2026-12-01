"""Chat in the terminal with the Foundry agent you built in the portal.

Prereqs:
  - FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_AGENT_NAME in .env
  - `az login`, and your user has the "Azure AI User" role on the Foundry project

Uses the azure-ai-projects 2.x SDK (agents are called through the OpenAI-compatible
Responses API with an agent reference). If Microsoft changes the SDK surface, check
the "Foundry Agent Service quickstart" on Microsoft Learn and adjust the two marked lines.

Run:  python src/agent_chat.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from azure.ai.projects import AIProjectClient  # noqa: E402
from azure.identity import DefaultAzureCredential  # noqa: E402

import config as cfg  # noqa: E402


def main() -> None:
    if not cfg.FOUNDRY_PROJECT_ENDPOINT:
        sys.exit("Set FOUNDRY_PROJECT_ENDPOINT in .env (Foundry portal → project → Overview).")

    project = AIProjectClient(endpoint=cfg.FOUNDRY_PROJECT_ENDPOINT, credential=DefaultAzureCredential())
    client = project.get_openai_client()                       # <- SDK surface (1/2)
    conversation = client.conversations.create()

    print(f"Connected to agent '{cfg.FOUNDRY_AGENT_NAME}'. Type 'exit' to quit.\n")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"exit", "quit", ""}:
            break

        response = client.responses.create(                    # <- SDK surface (2/2)
            conversation=conversation.id,
            input=question,
            extra_body={"agent": {"name": cfg.FOUNDRY_AGENT_NAME, "type": "agent_reference"}},
        )
        print(f"\nAgent: {response.output_text}\n")

        # Print citations if the agent returned any
        for item in getattr(response, "output", []) or []:
            for part in getattr(item, "content", []) or []:
                for ann in getattr(part, "annotations", []) or []:
                    title = getattr(ann, "title", None) or getattr(ann, "url", None)
                    if title:
                        print(f"   ↳ source: {title}")


if __name__ == "__main__":
    main()
