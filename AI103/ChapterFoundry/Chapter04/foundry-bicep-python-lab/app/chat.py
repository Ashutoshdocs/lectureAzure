"""The part that talks to the model. Both main.py (web) and cli.py (terminal) use it.

What happens when you ask a question:

  1. create_client() prepares a connection to your Azure model deployment.
  2. Conversation.ask() builds a list: instructions + earlier messages + your question.
  3. The whole list goes to the model, because the model itself remembers nothing.
  4. The reply comes back in small pieces, which are passed on as they arrive.
  5. The question and the reply are saved, ready for the next request.

Doing steps 2 to 5 in your own code is called "client-side orchestration".
"""

import os
import time
from pathlib import Path
from types import SimpleNamespace

import yaml
from azure.core.exceptions import ClientAuthenticationError
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI

# __file__ is this file (app/chat.py), so its parent's parent is the project folder.
ROOT = Path(__file__).resolve().parent.parent
# Says which service the Azure sign-in token is for.
TOKEN_SCOPE = "https://ai.azure.com/.default"


class ConfigError(Exception):
    """The app has no model to talk to yet."""


def load_config():
    """Read config.yaml into a dictionary, e.g. config["system_prompt"]."""
    text = Path(__file__).with_name("config.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def create_client(demo=False):
    """Return (client, deployment name)."""
    if demo:
        return DemoClient(), "demo (no model)"

    # .env holds the endpoint and deployment name. load_dotenv copies its lines into
    # environment variables, and os.getenv reads them.
    load_dotenv(ROOT / ".env")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
    if not endpoint or not deployment:
        raise ConfigError(
            "No model is configured yet. Run 'python lab.py deploy' first, "
            "or try the page without Azure: 'python lab.py run --demo'."
        )

    # No password or API key in the code: DefaultAzureCredential reuses your "az login".
    # token_provider is a function. The SDK calls it whenever it needs a fresh token.
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), TOKEN_SCOPE)
    client = OpenAI(
        base_url=f"{endpoint}/openai/v1/", api_key=token_provider, timeout=120
    )
    return client, deployment


class Conversation:
    """One chat: its instructions and everything said so far."""

    def __init__(self, client, deployment, system_prompt, max_turns=20):
        self.client = client
        self.deployment = deployment
        self.system = {"role": "system", "content": system_prompt}
        self.max_turns = max_turns
        self.history = []  # user and assistant messages, oldest first

    def messages(self):
        """The list sent with the next request: instructions, then history."""
        # The next question is one turn, so keep max_turns - 1 earlier ones.
        keep = 2 * (self.max_turns - 1)
        return [self.system, *(self.history[-keep:] if keep > 0 else [])]

    def ask(self, text):
        """Yield ("text", piece) as the reply arrives, then ("usage", counts)."""
        # Every message is a dictionary with a role and some text. The roles are:
        #   system    = instructions for the model
        #   user      = what you typed
        #   assistant = what the model answered
        question = {"role": "user", "content": text}
        stream = self.client.chat.completions.create(
            model=self.deployment,  # the DEPLOYMENT name from Bicep, not the model name
            messages=[*self.messages(), question],  # * unpacks one list into another
            stream=True,  # send the reply in pieces instead of all at the end
            stream_options={"include_usage": True},  # add token counts to the last piece
        )
        answer, usage = "", None
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                piece = chunk.choices[0].delta.content
                answer += piece
                yield "text", piece  # hand over this piece, then continue the loop
            # Tokens are word fragments. Azure bills by how many go in and out.
            if chunk.usage:
                usage = {
                    "input": chunk.usage.prompt_tokens,
                    "output": chunk.usage.completion_tokens,
                    "total": chunk.usage.total_tokens,
                }
        # Saved only after a full reply, so a failed request leaves no orphan question.
        self.history += [question, {"role": "assistant", "content": answer}]
        yield "usage", usage


def explain_error(error):
    """Turn an Azure or network error into something the user can act on."""
    if isinstance(error, ClientAuthenticationError):
        return "Could not get an Azure sign-in token. Run 'az login', then try again."
    if isinstance(error, APIConnectionError):
        return "Could not reach the endpoint. Check your network and the endpoint in .env."
    if isinstance(error, APIStatusError):
        hints = {
            401: "Azure refused the sign-in. If you just deployed, wait 5 minutes for the role to take effect.",
            403: "Your account may not call this model. If you just deployed, wait 5 minutes for the role to take effect.",
            404: "The deployment was not found. Check the deployment name and endpoint in .env.",
            429: "Rate limit reached. Wait a minute, or raise modelCapacity in dev.bicepparam and deploy again.",
        }
        hint = hints.get(error.status_code, "The model service returned an error.")
        return f"{hint} (HTTP {error.status_code}: {error.message})"
    return f"Unexpected error: {error}"


class DemoClient:
    """Stands in for the OpenAI client so the page runs without Azure."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, messages, **_):
        asked = [m["content"] for m in messages if m["role"] == "user"]
        reply = (
            f"Demo mode: no model is connected. This request carried {len(messages)} "
            f"messages. Your latest was: \"{asked[-1]}\"."
        )
        if len(asked) > 1:
            reply += f" The one before it was: \"{asked[-2]}\"."
        for word in reply.split(" "):
            time.sleep(0.02)
            delta = SimpleNamespace(content=word + " ")
            yield SimpleNamespace(choices=[SimpleNamespace(delta=delta)], usage=None)
