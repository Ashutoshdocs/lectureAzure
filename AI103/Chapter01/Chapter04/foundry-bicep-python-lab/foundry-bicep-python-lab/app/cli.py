"""The same chat in the terminal, as in the original lab."""

import sys

from chat import ConfigError, Conversation, create_client, explain_error, load_config


def main():
    config = load_config()
    try:
        client, deployment = create_client(demo="--demo" in sys.argv)
    except ConfigError as error:
        sys.exit(str(error))
    chat = Conversation(client, deployment, config["system_prompt"], config["max_turns"])

    print("Chat started. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"exit", "quit"}:
            break
        if not text:
            continue
        print("\nAssistant: ", end="", flush=True)
        try:
            for kind, value in chat.ask(text):
                if kind == "text":
                    print(value, end="", flush=True)
                elif value:
                    print("\nTokens: " + ", ".join(f"{k}={v}" for k, v in value.items()), end="")
        except Exception as error:
            print(explain_error(error), end="")
        print()
    print("\nConversation ended.")


if __name__ == "__main__":
    main()
