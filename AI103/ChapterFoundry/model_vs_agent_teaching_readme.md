# Understanding AI Models and AI Agents

## 1. Learning objectives

By the end of this lesson, you should be able to:

-   Explain what an AI model is in simple language.
-   Explain what an AI agent is.
-   Identify the difference between a model and an agent.
-   Understand how a model becomes part of an agent.
-   Recognize when to use a model directly and when to build an agent.
-   Understand the basic model-to-agent workflow in Microsoft Azure AI
    Foundry.

------------------------------------------------------------------------

## 2. Start with a simple example

Imagine you have hired a very knowledgeable person.

-   Their **knowledge and ability to understand questions** are like an
    AI model.
-   Giving that person a **job, instructions, tools, and permission to
    complete a task** is like creating an AI agent.

For example:

You ask: "What is the weather in Pune?"

A model can understand the question and generate an answer based on what
it has learned. But unless it has access to a current weather source, it
cannot reliably know the live weather.

An agent can be configured with instructions and a weather tool. It can:

1.  Understand that you are asking for current weather.
2.  Call the weather tool.
3.  Read the tool's result.
4.  Explain the current conditions to you.

The model provides the language and reasoning capability. The agent
organizes that capability into a task-oriented system.

## 3. What is an AI model?

An **AI model** is a computer program trained using data so that it can
recognize patterns and produce outputs.

A language model is trained on large amounts of text and learns patterns
in language. It can then perform tasks such as:

-   Answering questions.
-   Explaining technical concepts.
-   Summarizing documents.
-   Translating text.
-   Generating code.
-   Drafting emails and documentation.

### A simple example

You send this prompt:

``` text
Explain Azure Virtual Network in simple language.
```

The model processes the prompt and generates a response using patterns
and knowledge learned during training, along with the context supplied
in the conversation.

### Important model terms

  -----------------------------------------------------------------------
  Term                                Meaning in simple language
  ----------------------------------- -----------------------------------
  Training                            The process in which a model learns
                                      patterns from data.

  Parameters                          Values learned during training that
                                      influence the model's output.

  Prompt                              The input or question sent to the
                                      model.

  Inference                           Using a trained model to generate
                                      an output.

  Context                             Information supplied to the model
                                      for the current task, such as the
                                      conversation or a document.

  Token                               A small unit of text processed by
                                      the model. A token can be a word,
                                      part of a word, or punctuation.

  Model deployment                    Making a model available through an
                                      endpoint or service so an
                                      application can use it.
  -----------------------------------------------------------------------

### Model example

``` text
User
  |
  | "Explain Kubernetes Pod"
  v
AI Model
  |
  | Understands the prompt and generates text
  v
Answer
```

A model does not automatically have permission to access your Azure
subscription, read your database, browse the internet, or execute a
deployment. Those capabilities require an application, tools,
permissions, and configuration around the model.

## 4. What is an AI agent?

An **AI agent** is a system built to work toward a goal. It uses an AI
model to understand requests and decide what to do. Depending on its
configuration, it may also use instructions, tools, connected data, and
actions.

An agent is not simply another name for a model. It is a configured
system that uses a model as one of its main components.

### Example: Azure support agent

Suppose you create an agent to help your team troubleshoot Azure Virtual
Machines.

You configure it with:

-   **Model:** The language model used for understanding and reasoning.
-   **Instructions:** "Help engineers troubleshoot Azure VM issues. Ask
    for missing details. Do not make changes to resources without
    approval."
-   **Knowledge:** Your organization's VM troubleshooting guide.
-   **Tools:** A permitted tool to retrieve VM status or query
    monitoring information.
-   **Permissions:** The identity and access rights used by the
    connected tools.

When a user asks, "Why is my VM not reachable?", the agent might:

1.  Understand the problem.
2.  Ask for the VM name and resource group if they are missing.
3.  Search the troubleshooting guide.
4.  Use an approved tool to retrieve VM or monitoring information.
5.  Interpret the results.
6.  Explain likely causes and recommended next steps.

The agent's actual capabilities depend on the tools connected to it and
the permissions those tools have. Instructions alone do not grant
access.

### Agent workflow

``` text
User request
    |
    v
AI Agent
    |
    +---- Instructions: What is my role?
    |
    +---- Model: How do I understand and reason?
    |
    +---- Knowledge: What reference information can I use?
    |
    +---- Tools: What actions or data can I access?
    |
    +---- Permissions: What am I allowed to do?
    |
    v
Plan or perform the required steps
    |
    v
Return a response or task result
```

An agent may use a tool once, several times, or not at all. Not every
agent is fully autonomous. Some agents only answer questions; others can
perform multi-step tasks when explicitly configured and authorized.

## 5. Model vs. agent: the main differences

  -----------------------------------------------------------------------
  Area                    AI model                AI agent
  ----------------------- ----------------------- -----------------------
  What is it?             A trained AI            A task-oriented system
                          capability.             that uses a model.

  Main purpose            Understand input and    Work toward a goal
                          generate output.        using configured
                                                  capabilities.

  Instructions            Receives prompts or     Can have persistent
                          application context.    role-specific
                                                  instructions.

  Tools                   Does not automatically  Can be connected to
                          have external tools.    tools.

  Data access             Uses information        May retrieve connected
                          supplied in its context data through configured
                          or learned during       knowledge sources or
                          training.               tools.

  Actions                 Generates output; it    May perform actions
                          does not automatically  through tools when
                          perform external        permitted.
                          actions.                

  Workflow                Often one request and   Can coordinate multiple
                          one generated response. steps and tool calls.

  Permissions             No automatic access to  Tool actions run under
                          your cloud resources.   configured identities
                                                  and permissions.

  Example                 Explain what an Azure   Check an authorized
                          VM is.                  VM's status and guide
                                                  troubleshooting.
  -----------------------------------------------------------------------

**Remember:** An agent uses a model, but a model by itself is not
automatically an agent.

## 6. A practical comparison: model or agent?

### Requirement A: Explain a concept

User: "Explain Azure Blob Storage."

A model is sufficient. It can explain the concept without accessing an
external system.

### Requirement B: Check a live resource

User: "Check whether my Azure VM is running."

A model alone cannot inspect your subscription. An agent with an
appropriately configured Azure tool, identity, and permissions may
retrieve the VM status.

### Requirement C: Perform a multi-step task

User: "Find stopped development VMs, show me the list, and ask before
starting any of them."

An agent can potentially:

1.  Query the permitted Azure resources.
2.  Filter the results.
3.  Present the stopped development VMs.
4.  Wait for approval.
5.  Start only the approved VM using an authorized tool.

This example also shows why permissions and approval controls matter. An
agent should not be given broad access just because it can use tools.

## 7. How do model and agent fit together?

Think of the relationship this way:

``` text
                 AI SOLUTION
                     |
          +----------+----------+
          |                     |
       AI Model              AI Agent
          |                     |
    Language and          Uses a model and
    reasoning ability     task configuration
                                |
                     +----------+----------+
                     |          |          |
                Instructions  Knowledge   Tools
                                           |
                                      Permissions
```

The model is the intelligence component. The agent is the configured
system that uses that capability to handle a particular job.

A real solution may also include an application or user interface,
authentication, logging, monitoring, and business rules.

## 8. Understanding this in Microsoft Azure AI Foundry

In Microsoft Azure AI Foundry, you may work with both models and agents.
The exact screens and labels can change as the product evolves, but the
concepts remain useful.

### A. Model workflow

A typical model workflow looks like this:

1.  Open your Azure AI Foundry project.
2.  Browse the available models.
3.  Select a model that suits your task.
4.  Deploy the model if the project workflow requires a deployment.
5.  Test it in the model playground or use its deployment endpoint from
    an application.

A model deployment makes the model available for inference. Creating or
deploying a model does not, by itself, create an agent with tools and
task instructions.

### B. Agent workflow

A typical agent workflow looks like this:

1.  Open your project in Azure AI Foundry.
2.  Go to the Agents experience.
3.  Create an agent.
4.  Give it a clear name and instructions.
5.  Select or configure the model for the agent, where the experience
    requires it.
6.  Add knowledge sources or tools if the agent needs them.
7.  Configure authentication and permissions for connected tools.
8.  Test the agent with realistic questions.
9.  Save or publish it using the options available in your project and
    environment.

The available model choices, deployment requirements, save/publish
controls, and permission requirements depend on the Foundry experience,
project type, model, and your role. If a control is disabled, check the
selected project, model deployment, required fields, and your access
permissions rather than assuming that every model can be saved directly
as an agent.

### C. Important distinction in Foundry

**Creating a model deployment is not the same as creating an agent.**

-   A model deployment gives you an endpoint or model resource that
    applications can call.
-   An agent adds task-specific instructions and may connect to tools or
    knowledge sources.
-   An application can call a model directly, or it can interact with an
    agent, depending on the design.

## 9. Classroom practical: build the idea in three stages

Use this small exercise to teach the difference.

### Stage 1: Test a model

Prompt:

``` text
You are an Azure trainer.
Explain the difference between an Azure Virtual Machine and Azure App Service
using a simple real-world example.
```

Observe:

-   Does the model understand the request?
-   Does it follow the role and task in the prompt?
-   Does it generate a useful explanation?

At this stage, you are testing the model's response-generation
capability.

### Stage 2: Define an agent

Use the following example agent instructions:

``` text
You are an Azure troubleshooting assistant for beginners.

Your responsibilities:
1. Explain Azure errors in simple language.
2. Ask for missing information before making assumptions.
3. Give safe, step-by-step troubleshooting instructions.
4. Never claim that you checked an Azure resource unless an authorized
   tool actually returned that information.
5. Never make changes to Azure resources without explicit approval.
```

Now the model is being used within a configured agent experience. Test
whether it consistently follows the role and rules.

### Stage 3: Add a tool

Imagine connecting a read-only tool that retrieves the status of an
Azure VM.

Ask:

``` text
Check the status of VM demo-vm in resource group rg-training.
```

If the tool is correctly configured and authorized, the agent can
request the VM status and explain the returned result.

If no such tool is connected, the agent should say that it cannot check
the live resource. It must not invent a VM status.

## 10. Common misunderstandings

### "I created a model. Why can't I save it as an agent?"

Because a model and an agent are different resources or experiences. A
model is the AI capability. An agent is configured around a model with
instructions and, optionally, tools and knowledge. You generally create
an agent through the Agents experience and configure the model there;
you do not simply convert every model deployment into an agent.

### "If I write instructions, does the model become an agent?"

Not necessarily. Instructions can guide a model response in a normal
chat or application. An agent is a configured system that may also
manage tools, knowledge, and task execution.

### "Does every agent need tools?"

No. An agent can be useful for role-specific question answering without
external tools. Tools are needed when it must retrieve live external
information or perform actions that the model cannot perform by itself.

### "Can an agent do anything?"

No. An agent is limited by its configuration, connected tools, identity,
permissions, service limits, and safety controls. It should only perform
actions that it is authorized to perform.

### "Does an agent always give correct answers?"

No. Models and agents can make mistakes. Tool results can also be
incomplete or incorrect. Validate important outputs, restrict
permissions, and require approval for consequential actions.

## 11. Quick knowledge check

Try answering these questions:

1.  What is an AI model?
2.  What is an AI agent?
3.  Can a model automatically check the live status of an Azure VM?
4.  What does a tool add to an agent?
5.  Does writing instructions automatically give an agent access to
    Azure?
6.  Can an agent work without tools?
7.  What is the difference between deploying a model and configuring an
    agent?

### Suggested answers

1.  A trained AI capability that processes input and generates output.
2.  A configured system that uses a model to work toward a goal.
3.  No. It needs an authorized external tool or application integration.
4.  A way to retrieve external data or perform permitted operations.
5.  No. Access requires a properly configured identity, permissions, and
    tool.
6.  Yes. It can answer questions using its model and supplied context.
7.  Model deployment makes a model available for inference; agent
    configuration adds task-specific behavior and optional tools or
    knowledge.

## 12. Final summary

-   **Model = AI capability.** It understands prompts and generates
    outputs.
-   **Agent = AI-powered task system.** It uses a model with
    instructions and may use tools, knowledge, and permissions to
    complete tasks.
-   **Tool = connection to an external capability.** It can retrieve
    information or perform an operation.
-   **Permission = authorization.** It determines what the connected
    tool is allowed to do.

A useful sentence to remember:

> A model can tell you how to check an Azure VM. An appropriately
> configured agent can use an authorized tool to check that VM and
> explain the result.

------------------------------------------------------------------------

## Suggested teaching sequence

  Order   Teaching activity                                     Approx. time
  ------- --------------------------------------------------- --------------
  1       Explain the real-world analogy                           5 minutes
  2       Explain what a model is and test a prompt               10 minutes
  3       Explain what an agent is                                10 minutes
  4       Compare model and agent using Azure examples            10 minutes
  5       Demonstrate the Foundry model and agent workflows       15 minutes
  6       Discuss tools, permissions, and approval                10 minutes
  7       Run the knowledge check                                  5 minutes

**Trainer's closing question:** If a user asks an AI system to restart
an Azure VM, what must exist besides the model before that action can
safely happen?

Expected discussion: an agent or application workflow, a suitable Azure
tool, an authenticated identity with narrowly scoped permissions, and an
approval process where required.
