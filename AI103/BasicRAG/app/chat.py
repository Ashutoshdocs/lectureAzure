import argparse
import os
import sys

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AISearchIndexResource,
    AzureAISearchQueryType,
    AzureAISearchTool,
    AzureAISearchToolResource,
    PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv


INSTRUCTIONS = """
You are an Azure learning assistant.
Use the connected Azure AI Search index as the primary source of truth.
If the documents do not contain the answer, clearly say that you could not
find the information in the connected documents. Do not invent facts.
Explain technical concepts in beginner-friendly language.
Cite retrieved sources whenever citations are available.
"""


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Chat with a Foundry RAG agent.")
    parser.add_argument(
        "--delete-on-exit",
        action="store_true",
        help="Delete the agent version created by this run when the chat ends.",
    )
    args = parser.parse_args()

    endpoint = required_env("FOUNDRY_PROJECT_ENDPOINT")
    model = required_env("FOUNDRY_MODEL_DEPLOYMENT")
    connection_name = required_env("FOUNDRY_SEARCH_CONNECTION")
    index_name = required_env("FOUNDRY_SEARCH_INDEX")
    agent_name = os.getenv("FOUNDRY_AGENT_NAME", "azure-rag-teaching-agent")

    credential = DefaultAzureCredential()
    project = AIProjectClient(endpoint=endpoint, credential=credential)
    agent = None

    try:
        connection = project.connections.get(connection_name)
        search_tool = AzureAISearchTool(
            azure_ai_search=AzureAISearchToolResource(
                indexes=[
                    AISearchIndexResource(
                        project_connection_id=connection.id,
                        index_name=index_name,
                        query_type=AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID,
                        top_k=5,
                    )
                ]
            )
        )

        agent = project.agents.create_version(
            agent_name=agent_name,
            definition=PromptAgentDefinition(
                model=model,
                instructions=INSTRUCTIONS,
                tools=[search_tool],
            ),
            description="Beginner RAG agent grounded in an Azure AI Search index.",
        )

        print(f"\nAgent ready: {agent.name} (version {agent.version})")
        print("Ask a question about the indexed documents. Type 'exit' to stop.\n")

        with project.get_openai_client(agent_name=agent.name) as openai_client:
            while True:
                question = input("You: ").strip()
                if question.lower() in {"exit", "quit"}:
                    break
                if not question:
                    continue

                print("\nAgent: ", end="", flush=True)
                response = openai_client.responses.create(
                    input=question,
                    tool_choice="required",
                )
                print(response.output_text)

                # Print URL citations when the response includes annotations.
                for item in getattr(response, "output", []) or []:
                    if getattr(item, "type", None) != "message":
                        continue
                    for content in getattr(item, "content", []) or []:
                        for annotation in getattr(content, "annotations", []) or []:
                            if getattr(annotation, "type", None) == "url_citation":
                                title = getattr(annotation, "title", None) or "Source"
                                url = getattr(annotation, "url", None)
                                if url:
                                    print(f"\nSource: {title} - {url}")
                print()

    except KeyboardInterrupt:
        print("\nExiting.")
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if agent is not None and args.delete_on_exit:
            try:
                project.agents.delete_version(
                    agent_name=agent.name,
                    agent_version=agent.version,
                )
                print("Created agent version deleted.")
            except Exception as cleanup_error:
                print(f"Cleanup warning: {cleanup_error}", file=sys.stderr)
        project.close()
        credential.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
