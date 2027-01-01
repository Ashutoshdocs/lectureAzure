# Deploying and Working with AI Agents in Microsoft Foundry

## Complete Teaching README and Hands-on Lab

## 1. Learning objectives

In this lab, we will learn how to create and work with an AI agent in
Microsoft Foundry.

By the end, you should be able to:

1.  Create a Microsoft Foundry resource and project.
2.  Deploy a model before creating an agent.
3.  Create an agent and select its model.
4.  Write and optimize system instructions.
5.  Test the agent in the Foundry playground.
6.  Understand the code used by an application to call an agent.
7.  Enable tracing and inspect agent conversations.
8.  Add web search as an agent tool.
9.  Preview an agent through a web application experience.
10. Understand the difference between saving, versioning, publishing,
    and granting resource permissions.
11. Publish or expose an agent through a supported channel.
12. Give an agent access to Azure Storage using its identity and Azure
    RBAC.

> **Important:** Microsoft Foundry is an evolving service. Portal
> navigation, model names, SDKs, publishing destinations, and identity
> features can change. Treat the portal labels in this guide as a
> learning workflow, and verify the options available in your own
> Foundry project and tenant.

------------------------------------------------------------------------

## 2. What are we building?

We will create a simple product-support agent and then extend it with
web search and Azure Storage access.

### Initial agent

The first version of the agent will only answer product-related
questions.

Example:

``` text
User: What type of bot are you?

Agent: I can only help with product-related questions.
```

### Extended agent

Later, we will add web search so the agent can retrieve current
information from the internet.

Finally, we will give the agent an identity-based role assignment on an
Azure Storage Account.

### High-level architecture

``` text
                 User
                  |
                  v
          Microsoft Foundry
                  |
                  v
             AI Agent
                  |
          +-------+-------+
          |               |
          v               v
       AI Model        Instructions
          |
          +------ Optional tools
          |          |
          |          +---- Web search
          |          |
          |          +---- Azure Storage integration
          |
          v
       Response
          |
          v
       User
```

The model provides language understanding and generation. The agent adds
configured instructions, tools, and an application-oriented workflow.

------------------------------------------------------------------------

## 3. Step 1: Create the Microsoft Foundry resource and project

First, create the Foundry environment in Azure.

### Portal workflow

1.  Sign in to the [Azure Portal](https://portal.azure.com).
2.  Search for **Microsoft Foundry**.
3.  Select the option to create a new resource.
4.  Select an existing resource group or create a new one.
5.  Enter a resource name.
6.  Select a supported region.
7.  Review the configuration.
8.  Select **Create**.
9.  Wait for deployment to finish.
10. Open the deployed Foundry resource and its project experience.

### Example lab values

These are example names only. Choose names that are available in your
subscription.

  -----------------------------------------------------------------------
  Setting                             Example
  ----------------------------------- -----------------------------------
  Resource group                      `AICourseRG`

  Foundry resource                    `FoundryCourseLab`

  Region                              A region supported by the required
                                      model and Foundry features

  Project                             `AgentDeploymentLab`
  -----------------------------------------------------------------------

### What is a resource group?

A resource group is a logical container for related Azure resources.

For this lab, it can contain the Foundry resources and supporting
resources such as Application Insights, a Log Analytics workspace, and a
Storage Account.

### What is a Foundry project?

A project provides an organized workspace for working with AI resources
and capabilities. It is where you work with models, agents, connections,
and other project features available in your Foundry experience.

------------------------------------------------------------------------

## 4. Step 2: Understand model deployment before agent creation

Before creating the agent, understand the relationship between a model
deployment and an agent.

### Model

A model is the AI capability that processes prompts and generates
responses.

### Model deployment

A model deployment makes a selected model available for inference
through a deployment in your Foundry environment.

### Agent

An agent is a configured system that uses a model along with
instructions and, optionally, tools and knowledge.

### Relationship

``` text
Model
  |
  | Deploy it for inference
  v
Model Deployment
  |
  | Select/use it in an agent
  v
AI Agent
  |
  +--- Instructions
  +--- Tools
  +--- Knowledge (where configured)
  +--- Identity and permissions (where configured)
```

Creating an agent may offer an automatic model selection or deployment
path in some Foundry experiences. In this lab, we deploy the model first
so that we can deliberately select the model we want.

### Deploy a model

1.  Open your Foundry project.
2.  Go to the model deployment experience (often shown as **Models +
    endpoints** or **Deployments**, depending on the interface).
3.  Browse the available models.
4.  Select a model suitable for the lab.
5.  Select the deployment option.
6.  Choose the available deployment configuration.
7.  Complete deployment.
8.  Confirm that the deployment is ready.

The transcript used GPT-5 Mini as its example. Model availability,
quotas, regional availability, deployment types, and names can change.
Select a model that is available to your subscription and region.

### Why deploy the model first?

It gives you control over which model the agent uses. It also helps you
understand that a model deployment and an agent are separate concepts.

------------------------------------------------------------------------

## 5. Step 3: Create a new agent

After the model deployment is ready:

1.  Open the **Agents** experience in your project.
2.  Select **New agent**.
3.  Enter an agent name.

Example:

``` text
Agent name: ProductSupportAgent
```

4.  Select the model deployment you created, if the interface asks you
    to choose one.
5.  Create the agent.

You should now see an agent workspace or configuration screen.

### What will you see?

Depending on the Foundry experience, the workspace can include:

-   Agent name and details.
-   Model selection.
-   Instructions or system instructions.
-   Playground or test chat.
-   Tools.
-   Tracing or monitoring.
-   Code samples.
-   Version and publishing options.

The agent playground may look similar to the model playground. However,
the agent experience is configured around the agent's instructions and
optional capabilities.

------------------------------------------------------------------------

## 6. Step 4: Configure system instructions

System instructions define the role, responsibilities, and boundaries of
the agent.

For our first exercise, we want an agent that only answers
product-related questions.

### Initial instructions

``` text
You are a customer service assistant.

Only answer product-related questions.

Do not answer questions about unrelated topics.
If the user asks about something outside product support,
politely explain that you can only help with product-related questions.
```

Enter these instructions in the agent's instruction field.

### Why are instructions important?

Without clear instructions, an agent may respond broadly to many kinds
of questions.

Instructions help establish:

-   The agent's role.
-   What it should do.
-   What it should avoid.
-   How it should respond when a request is outside its scope.

### Optimize instructions

Some Foundry experiences provide an instruction-optimization capability.

A typical workflow is:

1.  Enter your initial instructions.
2.  Select **Optimize**, if available.
3.  Review the suggested changes.
4.  Compare the original and optimized instructions.
5.  Accept or edit the result.
6.  Save the agent changes.

Optimization can improve clarity and structure, but it does not
guarantee correct behavior. Always test the instructions yourself.

### Test the instructions

In the agent playground, enter:

``` text
What type of bot are you?
```

Expected behavior:

``` text
I can only help with product-related questions.
```

Now try:

``` text
Can you explain the features of your product?
```

The agent should attempt to answer within its configured product-support
scope. If you have not supplied product information, it should not
invent product facts.

### Important limitation

Instructions are behavioral guidance. They are not a security boundary
and do not grant access to external systems.

------------------------------------------------------------------------

## 7. Step 5: Save changes and understand agent versions

When you change an agent's configuration, save the changes using the
available save control.

Some Foundry experiences create a new agent version when you save
changes.

For example:

``` text
Agent: ProductSupportAgent

Version 1
    Initial instructions

Version 2
    Updated instructions
```

A version gives you a way to identify a particular saved configuration.

### Why are versions useful?

-   Track configuration changes.
-   Identify which configuration an application is using.
-   Compare changes.
-   Test changes before making them available to users.

### Save vs version vs publish

These terms describe different stages:

  -----------------------------------------------------------------------
  Term                                Meaning
  ----------------------------------- -----------------------------------
  Save                                Persist changes to the agent
                                      configuration.

  Version                             Identify a saved revision of the
                                      agent configuration.

  Publish                             Make the agent available through a
                                      supported deployment or channel
                                      workflow.

  Grant permissions                   Authorize the agent identity to
                                      access a resource.
  -----------------------------------------------------------------------

Saving an agent does not automatically publish it to users. Publishing
an agent does not automatically give it permission to access every Azure
resource.

------------------------------------------------------------------------

## 8. Step 6: Understand how application code calls an agent

Foundry can provide code samples or a **Call agent** experience for
connecting an application to an agent.

The code sample helps developers understand how to connect to the
project and invoke the agent.

The transcript demonstrates concepts such as:

-   Project endpoint.
-   Project client.
-   Agent name.
-   Agent version.
-   OpenAI-compatible client or response interface.

### Conceptual flow

``` text
Python Application
       |
       v
Connect to Foundry project
       |
       v
Identify the agent
       |
       v
Select agent version
       |
       v
Send user input
       |
       v
Receive agent response
```

### Example: conceptual Python structure

The exact code generated by Foundry depends on the SDK and API version.
Use the current code sample shown in your own project's **Call agent**
panel rather than copying an older sample unchanged.

A simplified illustration:

``` python
# Conceptual example only.
# Replace the placeholders and use the current SDK sample
# generated by your Foundry project.

project_endpoint = "<YOUR_PROJECT_ENDPOINT>"
agent_name = "<YOUR_AGENT_NAME>"
agent_version = "<YOUR_AGENT_VERSION>"

# 1. Authenticate to the project.
# 2. Create or obtain the project client.
# 3. Resolve the required agent/version.
# 4. Send a user message.
# 5. Read the response.
```

### Why does the code need an agent name and version?

The name identifies the agent. The version identifies the configuration
revision that the application intends to use.

A saved version can change when you update and save the agent. Check the
current version in Foundry and use the corresponding version in your
application.

### Do we always need an agent?

No.

If your application only needs to send a prompt to a model and receive a
response, calling a model deployment directly may be simpler.

Use an agent when you need the agent-specific capabilities available in
your chosen Foundry experience, such as tools, managed conversation
workflows, agent configuration, or tracing.

Do not add an agent layer without a reason. Extra services and
capabilities can introduce additional configuration, operational
complexity, and cost.

------------------------------------------------------------------------

## 9. Step 7: Enable tracing with Application Insights

Tracing helps you understand what happened during an agent interaction.

It can help answer questions such as:

-   Which request was sent?
-   Which response was returned?
-   How long did the interaction take?
-   Which operations occurred during the request?
-   How many tokens were used, where that information is available?

### What is tracing?

Tracing records the sequence of events associated with an operation.

For an agent, a trace can help you inspect a conversation and the
operations associated with it.

### Why Application Insights?

The lab demonstrates connecting an Application Insights resource to
enable the tracing experience.

Application Insights is an Azure monitoring service. It can collect and
present application telemetry. The connected monitoring setup may also
use a Log Analytics workspace.

### Portal workflow

1.  Open your agent project.
2.  Navigate to **Tracing** or the corresponding monitoring experience.
3.  If prompted, select **Connect**.
4.  Select an existing supported Application Insights resource or create
    one.
5.  Complete the connection.
6.  Return to the agent playground.
7.  Send a new test message.
8.  Open the trace or response details.
9.  Return to the tracing view and inspect the recorded operation.

The first trace may take some time to appear.

### Example test

Send:

``` text
What is the weather in Brisbane right now?
```

At this stage, if web search is not configured, the agent may not have
live weather access. The purpose of this test is to generate an
interaction that can be traced.

### Understand the waterfall view

A trace may display a waterfall-style breakdown of the operation.

Conceptually:

``` text
Conversation
    |
    +--- User request
    |
    +--- Agent processing
    |
    +--- Tool operation (if used)
    |
    +--- Model response
    |
    +--- Final output
```

Depending on the instrumentation and service, the trace can show
timestamps, durations, input/output information, metadata, and token
information.

### Why is tracing useful?

Suppose a user reports that the agent gave an unexpected answer.

You can inspect the available trace data to understand the request,
response, and operations involved. This is useful for troubleshooting,
performance analysis, and monitoring.

### Important note about reasoning

Do not assume tracing exposes every internal model reasoning step. What
you can inspect depends on the model, API, instrumentation, and Foundry
experience. Use the supported trace data that the service actually
provides.

------------------------------------------------------------------------

## 10. Step 8: Add web search as an agent tool

A model's training data is not the same as live internet access.

For example, a model may know general facts about Brisbane, but it
cannot automatically know the current weather.

To retrieve current information, the agent needs an appropriately
configured tool.

### What is a tool?

A tool is an external capability that an agent can invoke.

Examples:

-   Web search.
-   Database query.
-   Storage operations.
-   An API.
-   A business application.

### Web search workflow

The transcript demonstrates using a web-search capability in the Foundry
agent experience.

The exact setup may differ by model, agent type, region, and current
Foundry interface.

1.  Open the agent configuration.
2.  Navigate to **Tools**.
3.  Add the supported web-search tool, if available.
4.  Complete any required connection or configuration.
5.  Save the agent.
6.  Test the agent with a question requiring current information.

### Example instructions

``` text
You are a helpful information assistant.

Use the configured web search tool when a question requires
current information from the internet.

Prefer relevant and reliable sources.
Explain the result clearly.
Do not invent current information when search is unavailable.
```

### Test

``` text
What is the weather in Brisbane right now?
```

If the web-search tool is correctly configured and the search succeeds,
the agent can use retrieved information to formulate an answer.

### What happens internally?

``` text
User
  |
  | Asks for current weather
  v
Agent
  |
  | Decides live information is required
  v
Web Search Tool
  |
  | Retrieves relevant results
  v
Agent
  |
  | Interprets the returned information
  v
Final Answer
```

### Model vs agent with web search

  -----------------------------------------------------------------------
  Direct model call                   Agent with web search
  ----------------------------------- -----------------------------------
  Uses the model deployment directly. Uses the configured agent.

  Does not automatically have live    Can invoke a configured web-search
  web access.                         tool.

  Answers from its learned knowledge  Can use retrieved web results as
  and supplied context.               additional context.
  -----------------------------------------------------------------------

A tool must be configured and available. Simply writing "search the
internet" in instructions does not create web-search capability.

------------------------------------------------------------------------

## 11. Step 9: Preview the agent as a web application

Some Foundry agent experiences provide a preview or sample web
application.

This can help you demonstrate the agent without first building a
complete custom frontend.

### Workflow

1.  Open the agent's details or overview page.
2.  Find the web app preview or open-app option, if available.
3.  Open the preview.
4.  Send a test question.
5.  Verify that the agent responds as expected.

### Example

``` text
User:
What is the weather in Seattle?

Web Application:
Displays the response returned by the agent.
```

### Is this a production application?

Not necessarily.

A preview or sample application is useful for demonstrations and
testing. A production application may need:

-   A custom frontend.
-   User authentication.
-   Authorization.
-   Error handling.
-   Logging and monitoring.
-   Rate limiting.
-   Secure handling of configuration and credentials.
-   Appropriate network and deployment design.

You may also integrate the agent into another application or supported
hosting environment.

------------------------------------------------------------------------

## 12. Step 10: Understand publishing

Publishing is the process of making an agent available through a
supported channel or integration.

The exact publishing options depend on the Foundry experience and
destination you select.

### Important distinction: selecting a version is not necessarily publishing

An option such as **Use latest** or selecting an agent version
determines which configuration is used by a workflow. It does not
automatically mean that the agent has been published to every channel.

### Example publishing workflow

The transcript demonstrates a Teams and Microsoft 365 Copilot publishing
path.

Conceptually:

1.  Open the agent's publishing experience.
2.  Select the supported destination.
3.  Provide the required agent name and description.
4.  Complete any channel or bot-service configuration.
5.  Review the settings.
6.  Publish.
7.  Test the agent through the destination.

### Azure Bot resource prerequisite

The transcript describes creating an Azure Bot resource when the Teams
publishing workflow could not discover or use an existing bot resource.

The general idea is that a channel integration may require a separate
bot/channel resource or registration.

However, do not assume that every current Foundry publishing destination
requires you to manually create an Azure Bot resource. Requirements vary
by channel and product workflow. Follow the current instructions shown
for your chosen publishing target.

### Publishing does not mean unrestricted access

Publishing makes an agent available through a configured destination. It
does not automatically grant the agent access to Storage Accounts,
databases, or other Azure resources.

Those permissions must be configured separately.

------------------------------------------------------------------------

## 13. Step 11: Understand agent identity

An agent may have an identity that allows it to access Azure resources
as a workload rather than using the developer's personal identity.

This is important because the organization can assign permissions to the
agent identity and audit its operations separately.

### Conceptual architecture

``` text
User
  |
  v
Published / Invoked Agent
  |
  v
Agent Identity
  |
  v
Microsoft Entra ID
  |
  v
Azure Resource
```

The exact identity registration and lifecycle depend on the agent
service and identity features enabled in the tenant.

### Find the identity details

The transcript demonstrates opening the agent's details and locating its
identity identifier.

The identifier can then be used to locate the corresponding security
principal when assigning Azure RBAC permissions.

**Do not confuse these identifiers:**

-   Agent ID: Identifies the agent in the Foundry experience.
-   Application/client ID: Identifies an application registration.
-   Service principal object ID: Identifies the service principal object
    in the Entra tenant.

They are different identifiers. Use the identifier requested by the
Azure role-assignment interface, and verify that it resolves to the
intended agent identity.

------------------------------------------------------------------------

## 14. Step 12: Create an Azure Storage Account for the practical

Now we will create a Storage Account to demonstrate resource
permissions.

### Portal workflow

1.  Open the Azure Portal.
2.  Search for **Storage accounts**.
3.  Select **Create**.
4.  Choose the lab resource group.
5.  Enter a globally unique Storage Account name.
6.  Select a supported region.
7.  Select the required performance and redundancy options.
8.  Review the configuration.
9.  Select **Create**.
10. Wait for deployment to finish.

### Example values

  -----------------------------------------------------------------------
  Setting                             Example
  ----------------------------------- -----------------------------------
  Resource group                      `AICourseRG`

  Storage Account name                `foundrylabstorage123` (must be
                                      globally unique and valid)

  Region                              A supported region

  Performance                         Standard

  Redundancy                          Locally-redundant storage (LRS)
  -----------------------------------------------------------------------

Storage Account names must satisfy Azure naming rules and be globally
unique. The example name may already be taken.

### Why use a Storage Account?

It gives us a real Azure resource on which to demonstrate role-based
access control.

------------------------------------------------------------------------

## 15. Step 13: Assign Azure RBAC permissions to the agent

Now we want to give the agent permission to access blob data.

The transcript demonstrates assigning **Storage Blob Data Contributor**
to the agent identity.

### What does Storage Blob Data Contributor allow?

This data-plane role allows reading, writing, and deleting blob data
within its assigned scope.

It is more powerful than read-only access.

### Choose the role based on the requirement

  -----------------------------------------------------------------------
  Requirement                         Example role
  ----------------------------------- -----------------------------------
  Read blob data only                 Storage Blob Data Reader

  Read, write, and delete blob data   Storage Blob Data Contributor

  Manage Storage Account resource     An appropriate management-plane
  settings                            role, scoped carefully
  -----------------------------------------------------------------------

For a first security demonstration, consider using **Storage Blob Data
Reader** if the agent only needs to read files.

Use **Storage Blob Data Contributor** only if the agent genuinely needs
to create, update, or delete blob data.

### Portal workflow

1.  Open the Storage Account.
2.  Select **Access control (IAM)**.
3.  Select **Add**.
4.  Select **Add role assignment**.
5.  Search for the required role.
6.  Select the intended role.
7.  Open the members selection step.
8.  Choose the appropriate identity type, such as user, group, or
    service principal, depending on the interface.
9.  Search for the agent's identity using the correct identifier or
    name.
10. Verify that the selected principal is the correct agent identity.
11. Review the scope and role.
12. Select **Review + assign**.
13. Wait for the role assignment to complete.

### Why might the agent not appear in the search results?

The transcript highlights that the identity may need to be searched
using its exact identifier.

Other possible reasons include:

-   The agent identity has not been provisioned.
-   The wrong tenant or directory is selected.
-   The wrong object identifier is being used.
-   The identity type filter is incorrect.
-   The operator does not have permission to create role assignments.
-   The identity has not yet become available in the directory search.

Verify the actual Entra service principal and its object ID rather than
assuming the Foundry agent ID is always the object ID.

### What is a role assignment?

A role assignment connects three things:

``` text
Security Principal
       +
Role Definition
       +
Scope
       |
       v
Azure Role Assignment
```

For this lab:

``` text
Principal: Agent identity
Role: Storage Blob Data Reader (or Contributor if required)
Scope: Storage Account or narrower supported scope
```

### What permissions are needed to create the role assignment?

The human or automation identity performing the assignment needs
permission to create role assignments at the selected scope. For
example, an appropriately scoped Role Based Access Control Administrator
or User Access Administrator role may be used, subject to organizational
policy.

The agent's own data role does not grant the operator permission to
assign that role.

------------------------------------------------------------------------

## 16. Step 14: Test the permissions

A successful role assignment is not enough. We should test whether the
access behaves as expected.

### If the agent has Storage Blob Data Reader

  Test                        Expected result
  --------------------------- ---------------------------
  Read an authorized blob     Allowed
  List authorized blob data   Allowed, subject to scope
  Upload a new blob           Denied
  Delete a blob               Denied

### If the agent has Storage Blob Data Contributor

  Test                        Expected result
  --------------------------- -----------------
  Read authorized blob data   Allowed
  Upload blob data            Allowed
  Modify blob data            Allowed
  Delete blob data            Allowed

Actual access also depends on the agent's configured tool,
authentication method, resource scope, network rules, and other
applicable controls.

**Important:** Giving the identity an RBAC role does not automatically
create a Storage tool in the agent. You still need an application or
agent tool integration that makes the Storage operation available.

------------------------------------------------------------------------

## 17. Complete lab architecture

The practical now contains several separate components.

``` text
                  User
                   |
                   v
          Foundry Agent / App
                   |
           +-------+-------+
           |               |
           v               v
        AI Model       Web Search Tool
           |
           |
           v
      Agent Response

                   |
                   | Authorized Storage operation
                   v
             Agent Identity
                   |
                   v
           Microsoft Entra ID
                   |
                   v
             Azure RBAC
                   |
                   v
            Azure Storage
```

Monitoring:

``` text
Agent interaction
       |
       v
Tracing / Telemetry
       |
       v
Application Insights
       |
       v
Log Analytics (where configured)
```

Publishing:

``` text
Foundry Agent
      |
      v
Supported publishing workflow
      |
      v
Configured destination
(e.g. a supported Teams integration)
      |
      v
End users
```

These are related but distinct capabilities. Publishing, tracing, web
search, and Azure resource authorization each require their own
configuration.

------------------------------------------------------------------------

## 18. Troubleshooting guide

### Problem 1: The agent uses a model I did not intend to select

**Possible reason:** The agent creation workflow selected a default
model or deployment.

**What to check:**

1.  Deploy the intended model first.
2.  Open the agent configuration.
3.  Check the selected model/deployment.
4.  Select the intended deployment if supported.
5.  Save and test.

### Problem 2: The agent does not follow its instructions

**Possible reasons:**

-   Instructions are unclear.
-   Instructions conflict.
-   The latest changes were not saved.
-   The application is invoking a different agent version.
-   The test request is ambiguous.

**What to do:**

1.  Review the instructions.
2.  Save the changes.
3.  Confirm the active agent/version.
4.  Test with a clear in-scope and out-of-scope question.

### Problem 3: No traces appear

**Possible reasons:**

-   Tracing is not connected.
-   The required Application Insights resource is missing.
-   The latest test has not generated telemetry yet.
-   The trace view has not refreshed.
-   The relevant instrumentation or diagnostics are not configured.

**What to do:**

1.  Verify the monitoring connection.
2.  Send a new test request.
3.  Wait for telemetry ingestion.
4.  Refresh the trace view.
5.  Check the connected monitoring resource and diagnostic
    configuration.

### Problem 4: Web search does not work

**Possible reasons:**

-   The web-search tool is not configured.
-   The selected agent/model experience does not support the intended
    tool.
-   Required connection or permission configuration is incomplete.
-   The search service is unavailable.

**What to do:**

1.  Open the agent's tool configuration.
2.  Verify that web search is added and configured.
3.  Save the agent.
4.  Test a question requiring current information.
5.  Inspect the trace or tool result, if available.

### Problem 5: Agent identity is not found in IAM

**Possible reasons:**

-   Identity registration has not completed.
-   The wrong ID is being searched.
-   The wrong directory or principal type is selected.
-   The operator lacks directory or role-assignment permissions.

**What to do:**

1.  Check the agent identity details.
2.  Locate the corresponding service principal in Microsoft Entra ID.
3.  Confirm its object ID.
4.  Return to the Storage Account IAM page.
5.  Search for the correct identity.

### Problem 6: Role assignment succeeds, but Storage access fails

**Possible reasons:**

-   The application is authenticating as a different identity.
-   The role is assigned at the wrong scope.
-   The agent has no Storage tool or integration.
-   Network or firewall rules block access.
-   The application is using a management-plane role instead of a
    data-plane role.
-   Role assignment propagation has not completed.

**What to do:**

1.  Verify the identity used by the application.
2.  Verify the role and scope.
3.  Verify the Storage integration.
4.  Check network restrictions.
5.  Retry after propagation.
6.  Inspect the error and relevant logs.

### Problem 7: Publishing fails

**Possible reasons:**

-   The selected destination requires additional configuration.
-   A required channel or bot resource is missing.
-   The user lacks permission to create or configure the required
    resources.
-   The publishing destination is unavailable in the current
    environment.

**What to do:**

1.  Read the exact publishing error.
2.  Identify the selected destination.
3.  Check its current prerequisites.
4.  Verify resource-provider and role requirements.
5.  Retry after resolving the specific issue.

Do not create additional resources blindly; follow the requirements for
the selected publishing destination.

------------------------------------------------------------------------

## 19. Security best practices

1.  Give each agent a distinct identity where supported.
2.  Do not use a developer's personal identity for unattended agent
    operations.
3.  Follow least privilege.
4.  Prefer read-only permissions when write access is unnecessary.
5.  Assign roles at the narrowest practical scope.
6.  Do not hard-code credentials.
7.  Use managed identity where supported and appropriate.
8.  Protect secrets and certificates if they are required.
9.  Configure tracing and relevant diagnostics.
10. Review agent activity.
11. Test denied operations, not only successful ones.
12. Require approval for sensitive operations where appropriate.
13. Keep track of agent versions and publishing destinations.
14. Review permissions periodically.

------------------------------------------------------------------------

## 20. Knowledge check

Answer these questions after completing the lab.

1.  What is the difference between a model and a model deployment?
2.  Why might we deploy a model before creating an agent?
3.  What is the purpose of system instructions?
4.  Does optimizing instructions guarantee correct responses?
5.  What is the difference between saving an agent and publishing it?
6.  What does an agent version represent?
7.  When should an application call a model directly instead of using an
    agent?
8.  What does tracing help us investigate?
9.  Why is Application Insights connected in this lab?
10. Why does an agent need a web-search tool to retrieve current
    internet information?
11. Does writing "search the internet" in instructions automatically
    enable web search?
12. What is the purpose of a Foundry web app preview?
13. Does publishing automatically grant access to Azure Storage?
14. What is an agent identity?
15. What is the purpose of Azure RBAC?
16. What is the difference between Storage Blob Data Reader and Storage
    Blob Data Contributor?
17. Why should we verify the agent's service principal object ID?
18. Why might a role assignment succeed while the agent's Storage
    operation still fails?

### Suggested answers

1.  A model is the AI capability; a deployment makes it available for
    inference.
2.  To control which model deployment the agent uses.
3.  To define the agent's role, behavior, and boundaries.
4.  No. Instructions must still be tested.
5.  Saving persists a configuration; publishing makes it available
    through a supported destination.
6.  A particular saved revision of the agent configuration.
7.  When the application only needs direct model input and output and
    does not need agent-specific features.
8.  The sequence and timing of instrumented operations associated with
    an interaction.
9.  To collect and inspect supported application telemetry and traces.
10. The model does not automatically have live internet access.
11. No. A supported tool must be configured.
12. To test or demonstrate the agent through a sample web interface.
13. No. Resource permissions must be assigned separately.
14. A workload identity associated with the agent.
15. To control which identities can perform which operations at which
    scopes.
16. Reader provides blob data read access; Contributor also permits blob
    data changes, including deletion.
17. Because agent IDs, client IDs, and service principal object IDs are
    different identifiers.
18. The wrong identity may be used, the scope or role may be incorrect,
    a tool may be missing, or network restrictions may apply.

------------------------------------------------------------------------

## 21. Final revision

Remember these five points:

1.  **Model deployment:** Makes a model available for inference.
2.  **Agent:** Uses a model with instructions and optional tools.
3.  **Tracing:** Helps inspect and troubleshoot agent interactions.
4.  **Publishing:** Makes an agent available through a supported
    destination.
5.  **Identity and RBAC:** Control which Azure resources the agent can
    access.

### Trainer's closing question

Suppose you have created an agent, saved version 2, enabled web search,
and published it to a supported channel.

A user asks the agent to upload a file to Azure Storage.

What else must be configured?

Expected discussion:

-   The agent needs a Storage integration or tool that can perform the
    upload.
-   The agent must authenticate using the intended identity.
-   That identity needs a suitable data-plane role, such as Storage Blob
    Data Contributor, at an appropriate scope.
-   Storage network rules must permit the request.
-   The application or tool must safely handle the file and operation.
-   Monitoring and approval controls should be considered for sensitive
    operations.

**The key lesson:** Creating and publishing an agent does not
automatically give it access to Azure resources. Tools provide
capabilities; identity and permissions determine what those capabilities
are allowed to do.
