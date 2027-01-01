"""Client-side chat sample for an Azure OpenAI-compatible Foundry endpoint."""

import os
from pathlib import Path

import yaml
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI


def load_system_prompt():
    config_file = Path(__file__).with_name("config.yaml")
    with config_file.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    return config["system_prompt"]


def create_client():
    endpoint = os.environ["AZURE_OPENAI_ENDPOINT"]
    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]
    api_version = os.environ["AZURE_OPENAI_API_VERSION"]

    credential = DefaultAzureCredential()
    token_provider = get_bearer_token_provider(
        credential, "https://cognitiveservices.azure.com/.default"
    )
    client = AzureOpenAI(
        azure_endpoint=endpoint,
        azure_ad_token_provider=token_provider,
        api_version=api_version,
    )
    return client, deployment


def main():
    system_prompt = load_system_prompt()
    client, deployment = create_client()
    # History is held in memory by this Python process.
    messages = [{"role": "system", "content": system_prompt}]

    print("Chat started. Type 'exit' or 'quit' to stop.")
    while True:
        user_text = input("\nYou: ").strip()

        if user_text.lower() in {"exit", "quit"}:
            print("Conversation ended.")
            break
        if not user_text:
            print("Please enter a message.")
            continue

        messages.append({"role": "user", "content": user_text})
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
        )
        answer = response.choices[0].message.content or ""
        print(f"\nAssistant: {answer}")
        messages.append({"role": "assistant", "content": answer})

        if response.usage:
            print(
                f"Tokens: input={response.usage.prompt_tokens}, "
                f"output={response.usage.completion_tokens}, "
                f"total={response.usage.total_tokens}"
            )


if __name__ == "__main__":
    main()
