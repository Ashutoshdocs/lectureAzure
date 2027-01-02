# Conversation history in Microsoft Foundry agents

Learn what conversation history is, how it works, and **prove that it is really there**. You can do the proof by clicking in the Foundry portal (Part 2), with a Python script (Part 3), or both.

---

## Part 1: Learn

### The main idea

**The model itself remembers nothing between calls.** A chat feels continuous because the earlier messages are saved and sent to the model again with every new message.

Think of a doctor who forgets every patient but reads the patient's file before each visit. The model is the doctor. The **conversation** is the file.

```mermaid
sequenceDiagram
    participant You
    participant F as Foundry Agent Service
    participant C as Conversation (saved history)
    participant M as Model
    You->>F: "My code word is mango-4821"
    F->>C: Save your message
    F->>M: Send message
    M-->>F: "OK"
    F->>C: Save the reply
    You->>F: "What is my code word?"
    F->>C: Load earlier messages
    F->>M: Send earlier messages + new question
    M-->>You: "mango-4821"
```

### Three words to know

| Word | What it is | Example |
|---|---|---|
| **Agent** | The reusable setup: model, instructions and tools | `history-demo` |
| **Conversation** | The saved history, with its own ID | `conv_...` |
| **Response** | One turn: the agent reads the input and replies | `resp_...` |

One agent can have many conversations, and each one has its own history.

### What is saved

A conversation is a list of **items**, in order:

- your messages
- the agent's replies
- tool calls, such as "read secret X"
- tool results

Tool results matter: if a tool returned a password, that password is now in the history.

### Three ways to keep history

| Way | How | Use it when |
|---|---|---|
| **Conversation** | Pass `conversation=<id>` on every turn | You want saved history that you can come back to |
| **Response chain** | Pass `previous_response_id=<id>` | You want a simple link to the last turn |
| **Do it yourself** | Use `store=False` and send the old messages again | You do not want Foundry to keep the response |

```python
conversation = client.conversations.create()
client.responses.create(conversation=conversation.id, input="My code word is mango-4821.", extra_body=agent)
client.responses.create(conversation=conversation.id, input="What is my code word?", extra_body=agent)
```

The second call does not contain the code word. Only the conversation ID connects the two.

### History is not the same as these

| | What it is | Lasts across new chats? |
|---|---|---|
| **Conversation history** | The messages in this one chat | No |
| **Memory** (preview feature) | Facts kept about a user | Yes, if it is turned on |
| **Knowledge** | Documents the agent can search | Yes |
| **Instructions** | The agent's fixed rules | Yes |

### Limits to know

- **Storage time:** in the basic setup, Foundry keeps conversations for 60 days and then deletes them. In the standard setup they are in your own Cosmos DB, and you can change the time.
- **Size:** if a chat is longer than the model can read, older parts can be left out of what the model sees. They are still saved.
- **Cost:** the history is sent again on each turn, so input tokens grow as the chat grows.

---

## Part 2: Prove it in the portal

### Set up

1. Open <https://ai.azure.com> and your project, then go to **Build** > **Agents** > **Create agent**.
2. Name it `history-demo` and choose your model.
3. Paste this into **Instructions**:

```text
Answer in one short sentence using only this conversation. If the user asks for a code word that is not in this conversation, reply exactly: I do not know. Never guess.
```

4. Remove all tools. Keep **Memory** off, because it could carry facts into a new chat and spoil Test 2.
5. Select **Save**.

Make up your own random code word, such as `mango-` and eight random characters. Do not use a real password.

### Test 1. Same chat: the agent remembers

Start a **new chat** and send these one at a time:

```text
My code word is mango-7f3k92qx. Reply only with OK.
```

```text
What is my code word?
```

**Expected:** the second reply contains your exact code word.

### Test 2. New chat: the agent does not know

Select the **new chat** (+) icon, check that the chat is empty, and send only:

```text
What is my code word?
```

**Expected:** `I do not know.`

Same agent, same model, same question. The only difference is the history. This rules out a lucky guess and shows that each chat is separate.

### Test 3. See the history itself

This is the strongest portal evidence, because you see what the model received.

1. Go back to the chat from Test 1. If you cannot find it, repeat Test 1.
2. Select **Traces** under the **second** reply.
3. Open the `invoke_agent` entry and look at the input messages, called `gen_ai.input.messages` in the raw data.

**Expected:** your question is there **together with your first message and the agent's "OK"**. You did not type them again. Foundry added them from the history.

Also compare `gen_ai.conversation.id` in the two turns. It should be the same. The Test 2 chat should have a different one.

### Test 4. Compare the tokens

Look at the token number under each reply, such as `403t`, which means 403 tokens.

**Expected:** "What is my code word?" uses more tokens in Test 1 than in Test 2, because the old messages were sent too. The number includes the reply, so treat this as supporting evidence.

### Results sheet

| Test | Expected | Result | Pass? |
|---|---|---|---|
| 1. Same chat | Exact code word | | |
| 2. New chat | I do not know | | |
| 3. Trace | Old messages in the input, same conversation ID | | |
| 4. Tokens | Higher with history | | |

---

## Part 3: Prove it with Python

The script does not rely only on what the agent says. It also reads the saved history back from the server and then deletes it.

| Step | What it checks | What it proves |
|---|---|---|
| 1 | Read the conversation back using only its ID | The history is saved on the server, not in your browser |
| 2 | Ask in the same conversation | The agent can use it |
| 3 | Ask in a new conversation | It was not a guess, and chats are separate |
| 4 | Compare input tokens for the same question | The history was sent to the model |
| 5 | Delete the conversation and read it again | The stored conversation was the source, and it can be removed |

### Run it

You need Python 3.10 or later, the Azure CLI, and the **Foundry User** role on the Foundry resource. Commands are for Git Bash on Windows; on Linux or macOS use `source .venv/bin/activate`.

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt

pytest        # offline check of the script, no Azure needed

az login
export FOUNDRY_PROJECT_ENDPOINT="https://<foundry-resource>.services.ai.azure.com/api/projects/<project>"
export MODEL_DEPLOYMENT_NAME="<your model deployment name>"
python history_proof.py
```

You can copy the project endpoint from the project's home page in the Foundry portal.

A successful run has this shape. The values will differ:

```text
[PASS] 1. The message is stored on the server
[PASS] 2. Same conversation: the agent remembers
[PASS] 3. New conversation: the agent does not know
[PASS] 4. The history was sent to the model
[PASS] 5. Deleted conversation: the history is gone

PROVEN
```

The script makes a temporary agent called `history-proof-script` and two conversations, and deletes them at the end. It does not touch your other agents or chats.

---

## Part 4: Why this matters

### History can look like live access

Suppose an agent reads a secret from Key Vault, and you then remove its access. Ask again **in the same chat** and it may still give you the secret. It did not call Key Vault. It repeated the old answer from the history.

So when you test permissions:

- use a **new chat** for every test
- check **Traces** for a real tool call

### Good habits

- **Do not put secrets in a chat** or let tools return them. They stay in the saved history.
- **One user, one conversation.** Never share a conversation ID between users, or one person's messages can reach another.
- **Save the conversation ID** in your app if users should be able to continue later.
- **Delete conversations** you no longer need.
- **Start a new conversation** for a new topic. It is cheaper and avoids confusion.

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| The new chat still knows the code word | Memory is on, or the chat was not really new. Turn Memory off and select **+** again. |
| The agent forgets in the same chat | The chat is very long, or the page started a new conversation. Compare conversation IDs in **Traces**. |
| No traces | Tracing may not be set up for the project. Use Tests 1 and 2, or the script. |
| The script says 401 or 403 | Run `az login`, and check that you have the Foundry User role. |
| The script says the model was not found | Use the **deployment** name, which can differ from the model name. |

## References

- [Agent runtime components](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/runtime-components)
- [Chat history storage patterns](https://devblogs.microsoft.com/agent-framework/chat-history-storage-patterns-in-microsoft-agent-framework)
