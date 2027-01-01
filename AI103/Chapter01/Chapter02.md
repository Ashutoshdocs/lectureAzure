# Unit 2 --- Microsoft Foundry Architecture, Projects, Models, Endpoints and Agent Security

> **Audience:** Beginners with basic Python and Azure knowledge\
> **Purpose:** Understand how Microsoft Foundry organizes AI work, how
> models and agents are deployed, how applications connect to them, and
> how agent access is governed.\
> **Learning sequence:** Theory → Azure Portal lab → Python code
> walkthrough.

------------------------------------------------------------------------

## 1. Learning objectives

By the end of this unit, you should be able to:

1.  Explain what Microsoft Foundry provides and why it is used.
2.  Describe the purpose of a Foundry hub and a Foundry project.
3.  Explain the role of the agent service/runtime.
4.  Understand the purpose of the model catalog and model deployment.
5.  Differentiate a model from an agent.
6.  Explain what an endpoint is and why application code needs it.
7.  Describe API-key authentication and safe secret storage.
8.  Explain the hierarchy: subscription → hub → project → deployed
    agent.
9.  Understand agent identity blueprints, conditional access, access
    packages, and sponsors as introduced in the lesson.
10. Explain how Python applications load configuration and credentials
    without hard-coding secrets.
11. Describe the purpose of Azure Key Vault and
    `DefaultAzureCredential`.

------------------------------------------------------------------------

## 2. Recap: What is Microsoft Foundry?

Microsoft Foundry is Microsoft's Azure platform for building, testing,
deploying, and managing AI applications and agents.

The lesson describes Foundry as bringing together capabilities such as:

-   Model discovery and deployment.
-   Agent development and hosting.
-   Identity and access management.
-   Tool connections and orchestration.
-   Tracing and debugging.
-   Safety and governance capabilities.

In Unit 1, we learned what an agent is and introduced reasoning, tools,
and memory. In this unit, the focus shifts to the platform used to build
and run those agents.

### Why use a platform?

Imagine building an agent without a managed platform. You might need to
assemble several services and application components yourself:

  Requirement                Example component you might manage separately
  -------------------------- -----------------------------------------------
  Host a model               Azure AI model service
  Host your application      Azure App Service or another compute service
  Store application state    Database such as Azure Cosmos DB
  Monitor the application    Azure Monitor and related tools
  Manage secrets             Azure Key Vault
  Implement authentication   Microsoft Entra ID and application code

A managed platform can simplify how these pieces are configured and
used. It does not mean that every application dependency disappears or
that every workload is hosted by one resource. You still need to
understand the services and architecture behind the platform.

------------------------------------------------------------------------

## 3. Azure AI Studio and Microsoft Foundry

The lesson explains that Microsoft Foundry is the evolution of
Microsoft's earlier Azure AI Studio experience.

Azure AI Studio helped developers:

-   Deploy language models.
-   Work with prompts.
-   Test AI applications.

The lesson contrasts the earlier experience with the newer emphasis on
agent-oriented development, including persistent agent state, tool
orchestration, and agent-specific identity capabilities.

### Key learning point

Do not assume that older screenshots, resource names, SDK examples, or
tutorials use the same names and workflows as the current Foundry
experience. Product capabilities and terminology evolve. For a practical
lab, use the current Microsoft documentation and portal labels.

------------------------------------------------------------------------

## 4. What does Foundry bring together?

The lesson introduces these main capabilities:

### 4.1 Model catalog

A collection of models that developers can evaluate and deploy for their
applications and agents.

### 4.2 Agent service

A managed runtime/hosting capability for running agents, depending on
the agent experience and deployment model being used.

### 4.3 Tracing

A way to inspect the steps performed during an agent interaction, such
as model calls and tool calls.

### 4.4 Agent identity

Identity capabilities that help distinguish an agent from the human user
or developer and control what the agent can access.

### 4.5 Orchestration

The process of coordinating model requests, tools, and other steps in an
agent workflow. The lesson refers to Foundry managing much of this as
**server-side orchestration**.

**Server-side orchestration --- simple meaning:** The platform manages
significant parts of the workflow on the service side, so the developer
does not have to implement every orchestration step in their own
application.

------------------------------------------------------------------------

## 5. Foundry hub --- the higher-level container

A **hub**, in the hub-based Foundry architecture described by the
lesson, is a higher-level environment used to organize related AI work.

Think of it as a parent folder or shared workspace for a team or
business unit.

A hub can be used to organize:

-   Multiple projects.
-   Shared connections and resources.
-   Models or model-related resources.
-   Security and governance settings.
-   Team-level organization and cost management.

### Why create multiple hubs?

Imagine a company with three departments:

``` text
Company Azure subscription
          |
          +-----------------------+
          |           |           |
          v           v           v
       Sales Hub  Finance Hub  HR Hub
```

Separating departments into hubs can help organize ownership, access,
and costs.

The lesson also gives an example of creating separate hubs for different
clients when strong separation between client environments is required.

### Hub versus subscription

A subscription is an Azure billing and management boundary. A
subscription can contain multiple Azure resources, including multiple
Foundry-related resources or hubs where supported.

A hub is not the same thing as an Azure subscription.

  -----------------------------------------------------------------------
  Azure subscription                  Foundry hub
  ----------------------------------- -----------------------------------
  Azure billing and management        Higher-level organization for AI
  boundary                            work in the hub-based experience

  Can contain many Azure resources    Organizes related AI projects and
                                      shared configuration

  Controls subscription-level access  Can provide shared project-level
  and governance                      context and governance
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 6. Foundry project --- the development workspace

A **project** is a workspace within the Foundry organization model. It
is where you organize the work for an AI solution or a group of related
agents.

The lesson describes project-level items such as:

-   Agent code or configuration.
-   System instructions.
-   Tool definitions.
-   Memory configuration.
-   Tracing and logs.
-   Connections and other solution resources.

### Example: one hub, multiple projects

``` text
Contoso Foundry Hub
       |
       +-------------------------------+
       |                               |
       v                               v
Customer Support Project         Inventory Project
       |                               |
       v                               v
Support Agent                    Inventory Agent
       |                               |
       v                               v
Order lookup tool                Stock lookup tool
```

One hub can contain multiple projects.

### Should every agent have its own project?

Not necessarily. The lesson explains that you can choose how to group
agents:

-   Put agents for separate applications into separate projects.
-   Put related agents that work together for one application into the
    same project.

Choose the boundary that makes ownership, access, deployment, and
maintenance clear.

### Project security

The lesson explains that projects inherit or are governed by settings
from their parent hub, while project-specific configuration may also be
possible. The exact inheritance model depends on the current Foundry
experience and resource type.

------------------------------------------------------------------------

## 7. Agent service --- where the agent runs

The lesson describes the **Foundry agent service** as the managed
runtime or hosting environment used to run deployed agents and respond
to user requests.

A simplified view:

``` text
Developer builds agent
        |
        v
Foundry project
        |
        v
Deploy agent
        |
        v
Agent runtime / hosting
        |
        v
Application sends requests
        |
        v
Agent returns responses
```

The lesson highlights managed hosting responsibilities such as running
the agent, scaling capacity, and monitoring health.

### Development versus deployment

These are two different stages:

  Development                              Deployment
  ---------------------------------------- ---------------------------------------------
  Build and configure the agent            Make a version available to run
  Edit instructions and tool definitions   Run the deployed version
  Test and refine behaviour                Serve requests from applications
  Work in the project                      Use the relevant runtime/hosting capability

**Remember:** A project is where you organize and develop the solution.
The runtime/hosting capability is what runs the deployed agent. Exact
deployment options depend on the current Foundry agent type.

------------------------------------------------------------------------

## 8. Foundry model catalog

The **model catalog** is where you discover models that may be used by
your AI application or agent.

The lesson mentions models from Microsoft, OpenAI, and other providers.
The catalog can include a variety of model families and providers,
subject to availability, region, quota, and service support.

### Why have a model catalog?

Different models can have different strengths:

-   General conversation.
-   Coding.
-   Reasoning.
-   Multilingual tasks.
-   Image or other multimodal input.
-   Cost and latency characteristics.

The catalog helps developers compare available choices rather than
assuming that one model is best for every task.

### Model availability changes

The lesson points out that model availability changes over time. Older
model versions may be deprecated or removed, while newer models are
added.

Before a lab or production deployment, check:

-   Whether the model is currently available.
-   Whether it is supported in your region.
-   Whether your subscription has quota.
-   Whether the model supports the features your application needs.
-   Whether its pricing and lifecycle meet your requirements.

------------------------------------------------------------------------

## 9. What does deploying a model mean?

A model deployment makes a selected model available through a service
endpoint or deployment interface so that an application can send
requests to it.

A useful mental model:

``` text
Model catalog
     |
     v
Choose a model
     |
     v
Configure a deployment
     |
     v
Model becomes callable through the service
     |
     v
Application sends requests
     |
     v
Model returns responses
```

### Important clarification

Deploying a model does **not** necessarily mean that you receive a
private physical copy of all model weights reserved exclusively for your
business. The hosting, isolation, capacity, and billing model depend on
the specific model and deployment type.

Similarly, data-handling and privacy commitments depend on the relevant
Microsoft service terms and deployment configuration. Do not assume that
every model deployment has identical data processing or retention
behaviour. Check the official service documentation for the exact model
and deployment.

### How does a model relate to an agent?

-   The **model** provides language understanding and generation.
-   The **agent** is the software/configuration that uses a model along
    with instructions, tools, and context.
-   The **application** connects users to the agent.

The lesson describes an agent as using one model at a time in its
simplified model. Actual orchestration patterns and platform
capabilities can vary, so do not treat this as a universal limitation
across all agent architectures.

------------------------------------------------------------------------

## 10. What is an endpoint?

An **endpoint** is a network address, usually a URL, through which an
application can access a deployed service.

For example:

``` text
Your application
       |
       | HTTPS request
       v
Foundry endpoint URL
       |
       v
Deployed model or agent
       |
       v
Response
```

The endpoint tells your application where to send its request.

### Endpoint versus model

  -----------------------------------------------------------------------
  Model                               Endpoint
  ----------------------------------- -----------------------------------
  The AI capability being used        The address used to reach a service

  Processes input and generates       Receives requests and routes them
  output                              to the deployed capability

  Example: a selected language model  Example: the HTTPS URL for its
                                      deployment
  -----------------------------------------------------------------------

### Why is the endpoint important?

Your Python application needs the correct service address. Without the
correct endpoint and authentication, it cannot successfully call the
deployed model or agent.

The exact endpoint format depends on the Foundry experience and API
being used.

------------------------------------------------------------------------

## 11. API key authentication

An **API key** is a secret value used by an application to authenticate
to a service endpoint when that endpoint supports key-based
authentication.

Think of it as a password for an application.

A simplified request flow:

``` text
Python application
       |
       | HTTPS request + API key
       v
Service endpoint
       |
       v
Validate credentials
       |
       +---- Invalid key ----> Reject request
       |
       +---- Valid key ------> Process request
```

### Where should an API key be stored?

Never commit an API key to source code or a public repository.

The lesson introduces two common storage approaches:

1.  Environment variables.
2.  Azure Key Vault.

For production workloads, prefer a suitable identity-based
authentication method when supported, rather than relying on long-lived
shared secrets.

### Environment variable example

Set a variable in your shell:

``` bash
export FOUNDRY_API_KEY="replace-with-your-key"
export FOUNDRY_ENDPOINT="https://your-resource.example.com"
```

Read it in Python:

``` python
import os

api_key = os.getenv("FOUNDRY_API_KEY")
endpoint = os.getenv("FOUNDRY_ENDPOINT")

if not api_key:
    raise ValueError("FOUNDRY_API_KEY is not configured")

if not endpoint:
    raise ValueError("FOUNDRY_ENDPOINT is not configured")

print("Endpoint configuration loaded")
```

**Do not print the key itself.** The example prints only a safe status
message.

### What does `os.getenv()` do?

-   `os` is a Python standard-library module for interacting with
    operating-system features.
-   `getenv()` reads the value of an environment variable.
-   The string passed to `getenv()` is the variable's name.
-   If the variable is not set, `getenv()` returns `None` unless a
    default value is provided.

Example:

``` python
region = os.getenv("AZURE_REGION", "centralindia")
```

If `AZURE_REGION` is not set, the code uses `"centralindia"`.

------------------------------------------------------------------------

## 12. API-key security best practices

The lesson emphasizes these practices:

-   Do not hard-code keys in application source.
-   Do not commit keys to Git.
-   Store secrets in environment variables for appropriate development
    scenarios.
-   Use Azure Key Vault for protected secret storage where suitable.
-   Rotate keys regularly if key-based authentication is used.
-   Disable or replace old keys after rotation.
-   Restrict access to the secret store.
-   Avoid logging credentials.

### Key rotation: simplified process

``` text
Current key in use
       |
Generate replacement key
       |
Update application configuration securely
       |
Test application with replacement key
       |
Disable old key when safe
       |
Monitor for authentication failures
```

Plan key rotation carefully so that active applications are not
unexpectedly interrupted.

------------------------------------------------------------------------

## 13. Azure Key Vault

**Azure Key Vault** is a service for securely storing and controlling
access to secrets, keys, and certificates.

For this unit, focus on storing application secrets such as an API key.

### Example architecture

``` text
Python application running in Azure
             |
             v
Managed identity / approved identity
             |
             v
Azure Key Vault
             |
             v
Retrieve permitted secret
             |
             v
Use secret to call the service
```

The application should authenticate to Key Vault using an approved
identity and receive only the access it needs.

### Why use Key Vault?

-   Centralized secret storage.
-   Access control.
-   Secret rotation support and versioning.
-   Audit and monitoring integration.
-   Reduced risk of secrets being committed to source control.

### Important

A Key Vault does not make a secret safe if the application identity has
excessive permissions or if the secret is subsequently written to logs.
Secure the entire access path.

------------------------------------------------------------------------

## 14. Managed identity and `DefaultAzureCredential`

The lesson introduces the **DefaultAzureCredential** pattern as a
convenient way for Python applications to authenticate in different
environments.

The general idea is that the same application code can use an
appropriate credential source depending on where it runs.

For example:

-   Local development may use a developer sign-in.
-   An Azure-hosted application may use its managed identity.
-   Other supported credential sources may be considered by the
    credential chain.

### Why is this useful?

Without a common credential pattern, developers might write one
authentication method for their laptop and a different one for
production.

With `DefaultAzureCredential`, the application can use a common
credential interface while the environment provides the appropriate
identity.

### Python example

``` python
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
```

This creates a credential object. It does not by itself grant
permissions. The identity that is selected must have the required role
assignments or access permissions on the target resource.

### Example: authenticate to Azure Key Vault

Install the packages:

``` bash
python -m pip install azure-identity azure-keyvault-secrets
```

Example code:

``` python
import os
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

key_vault_url = os.getenv("KEY_VAULT_URL")

if not key_vault_url:
    raise ValueError("KEY_VAULT_URL is not configured")

credential = DefaultAzureCredential()

client = SecretClient(
    vault_url=key_vault_url,
    credential=credential
)

secret = client.get_secret("FoundryApiKey")

api_key = secret.value

print("Secret retrieved successfully")
```

This is an illustrative Key Vault pattern. The vault must exist, the
secret must be present, and the authenticated identity must have
permission to read it. Do not print `api_key`.

### What happens step by step?

1.  Python reads the Key Vault URL from configuration.
2.  `DefaultAzureCredential()` selects an available credential source.
3.  `SecretClient` creates a client for the specified vault.
4.  `get_secret()` requests the named secret.
5.  Key Vault checks the identity's permissions.
6.  If access is allowed, the secret value is returned to the
    application.

------------------------------------------------------------------------

## 15. Agent identity blueprints

The lesson introduces an **agent identity blueprint** as a reusable
template for defining the access and permissions an agent should
receive.

Think of it as a reusable security configuration.

For example, a company might define a blueprint for a reporting agent
that needs:

-   Read access to a reporting database.
-   Read access to selected storage data.
-   Permission to call a reporting API.

The same approved configuration can then be reused for agents of the
same type, where the platform's identity capabilities support it.

### Blueprint versus agent identity

  -----------------------------------------------------------------------
  Agent identity                      Agent identity blueprint
  ----------------------------------- -----------------------------------
  Identifies a particular agent       Describes a reusable configuration

  Unique to the agent                 Can be reused for multiple agents

  Used for authentication and audit   Used to define or guide permissions
                                      and access

  Answers: "Which agent is acting?"   Answers: "What access should this
                                      type of agent receive?"
  -----------------------------------------------------------------------

### Why use a blueprint?

-   Repeatable configuration.
-   Easier review of intended access.
-   Less manual setup.
-   Consistent security patterns.
-   Better change management when configuration is stored and versioned
    as code.

### Infrastructure as Code connection

This idea is similar to Infrastructure as Code (IaC).

In Terraform, you define infrastructure in configuration files and reuse
the configuration.

In a security blueprint approach, you define an approved access
configuration and reuse it for agents.

The important principle is to make security configuration repeatable,
reviewable, and controlled.

------------------------------------------------------------------------

## 16. Conditional access for agents

The lesson introduces **conditional access** as a way to make access
decisions based on conditions.

Possible conditions discussed in the lesson include:

-   Whether a request comes from a corporate network.
-   Whether the request is within allowed business hours.
-   Whether the required human sponsor is signed in for a sensitive
    operation.
-   Other organization-defined conditions.

### Example

Suppose a finance agent can access sensitive finance data only under
approved conditions.

``` text
Agent requests sensitive data
             |
             v
Evaluate access conditions
             |
      +------+------+
      |             |
 Conditions pass?   No
      |             |
     Yes            v
      |         Deny or require
      v         additional approval
Allow permitted action
```

### Why is conditional access useful?

It adds context to an access decision. Instead of asking only "Does this
identity have permission?", the organization can also ask "Are the
required conditions satisfied right now?"

**Important:** Exact support for applying Microsoft Entra Conditional
Access policies to agent identities depends on the current identity
feature and service integration. Verify the supported configuration
rather than assuming every example condition is available in every
Foundry setup.

------------------------------------------------------------------------

## 17. Access packages

The lesson describes an **access package** as a collection of
permissions that can be assigned together, potentially for a limited
period.

Example:

A database-reader package could group read permissions for three
approved databases.

Instead of assigning each permission separately, an organization can
manage the collection as a package.

### Time-limited access example

An agent needs temporary access to sensitive data for a specific task.

``` text
Sponsor requests access package
             |
             v
Approver reviews request
             |
       +-----+-----+
       |           |
    Approved    Rejected
       |           |
       v           v
Agent receives   No access
temporary access
       |
       v
Assignment expires
       |
       v
Access is removed
```

### Benefits

-   Group related permissions.
-   Use approval workflows.
-   Grant access for a limited duration.
-   Reduce permanent access.
-   Make access reviews easier.

The exact access-package workflow and support for agent identities
depend on the identity product and configuration used.

------------------------------------------------------------------------

## 18. Human sponsor and agent lifecycle

A **sponsor** is a human accountable for an agent in the governance
model described by the lesson.

The sponsor is not another agent.

The lesson describes sponsor responsibilities such as:

-   Reviewing agent activity and logs.
-   Approving access-package requests.
-   Responding to security alerts.
-   Remaining accountable for the agent's appropriate use.

### Why is a sponsor important?

An organization should not create autonomous software identities without
clear human ownership and accountability.

### Orphaned agents

An orphaned agent is an agent that no longer has an appropriate
accountable owner.

The lesson describes a lifecycle control in which agents may be
suspended if their sponsor leaves the organization, until a replacement
sponsor is assigned.

This prevents agents from continuing to operate without an accountable
owner.

### Lifecycle example

``` text
Agent created
     |
Sponsor assigned
     |
Agent operates under approved permissions
     |
Sponsor leaves organization
     |
Agent is suspended / reviewed
     |
New sponsor assigned
     |
Permissions and ownership reviewed
     |
Agent resumes if approved
```

------------------------------------------------------------------------

## 19. Putting the architecture together

The lesson's conceptual hierarchy can be represented as:

``` text
Azure Subscription
(Billing and Azure resource boundary)
          |
          v
Foundry Hub
(Organizes teams, projects and shared configuration)
          |
          v
Foundry Project
(Organizes agent solution, instructions, tools and configuration)
          |
          v
Agent configuration
(Model + instructions + tools + context)
          |
          v
Agent service / deployment
(Runs the deployed agent, where supported)
          |
          v
Endpoint
(URL used by an application to reach the service)
          |
          v
Application / User
```

Security and configuration concepts apply across this architecture:

``` text
Agent identity
      |
      +---- Blueprint / permission configuration
      |
      +---- Conditional access
      |
      +---- Access package
      |
      +---- Human sponsor
      |
      +---- Audit and monitoring
```

------------------------------------------------------------------------

## 20. Example: Python application configuration

This small example demonstrates the configuration pattern introduced in
the lesson. It does not make a real Foundry request.

### Suggested project structure

``` text
foundry-client-demo/
|
+-- app.py
+-- .env.example
+-- .gitignore
+-- requirements.txt
+-- README.md
```

### `requirements.txt`

``` text
azure-identity
azure-keyvault-secrets
```

### `.env.example`

``` text
FOUNDRY_ENDPOINT=https://your-foundry-endpoint.example.com
KEY_VAULT_URL=https://your-vault.vault.azure.net/
```

Do not put real secrets in `.env.example`. It is a template showing
which configuration values are required.

### `.gitignore`

``` text
.env
.venv/
__pycache__/
*.pyc
```

### `app.py`

``` python
import os
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

def load_configuration():
    endpoint = os.getenv("FOUNDRY_ENDPOINT")
    key_vault_url = os.getenv("KEY_VAULT_URL")

    if not endpoint:
        raise ValueError("FOUNDRY_ENDPOINT is missing")

    if not key_vault_url:
        raise ValueError("KEY_VAULT_URL is missing")

    return endpoint, key_vault_url


def get_secret_from_key_vault(vault_url, secret_name):
    credential = DefaultAzureCredential()

    client = SecretClient(
        vault_url=vault_url,
        credential=credential
    )

    return client.get_secret(secret_name).value


def main():
    endpoint, vault_url = load_configuration()

    api_key = get_secret_from_key_vault(
        vault_url,
        "FoundryApiKey"
    )

    print("Configuration loaded")
    print("Foundry endpoint:", endpoint)
    print("API key retrieved:", bool(api_key))


if __name__ == "__main__":
    main()
```

### Read the program in execution order

1.  Python imports the required modules.
2.  `main()` starts the program.
3.  `load_configuration()` reads the endpoint and Key Vault URL.
4.  The program checks that required configuration exists.
5.  `get_secret_from_key_vault()` creates an Azure credential.
6.  A Key Vault client is created.
7.  The application retrieves the named secret.
8.  The program confirms that configuration and the secret were
    retrieved without printing the secret.

This example demonstrates configuration and Key Vault access only. To
call a deployed Foundry model or agent, add the appropriate current
Foundry SDK/API client and use the endpoint and authentication method
supported by that deployment.

------------------------------------------------------------------------

## 21. Quick revision sheet

  -----------------------------------------------------------------------
  Term                                Meaning
  ----------------------------------- -----------------------------------
  Microsoft Foundry                   Platform for building and managing
                                      AI applications and agents

  Azure AI Studio                     Earlier Microsoft AI development
                                      platform experience

  Model catalog                       Collection of discoverable AI
                                      models

  Model deployment                    Makes a selected model available
                                      through a service

  Foundry hub                         Higher-level organization boundary
                                      in the hub-based experience

  Foundry project                     Workspace for an AI solution and
                                      related resources

  Agent service                       Managed runtime/hosting capability
                                      for agents

  Server-side orchestration           Platform manages significant parts
                                      of the workflow

  Endpoint                            URL used to access a deployed
                                      service

  API key                             Secret used for key-based
                                      authentication

  Environment variable                Configuration value supplied by the
                                      operating environment

  Azure Key Vault                     Secure store for secrets, keys, and
                                      certificates

  Managed identity                    Azure-managed identity for a
                                      resource or workload

  DefaultAzureCredential              Azure Identity credential chain for
                                      supported credential sources

  Agent identity                      Identity associated with an agent

  Identity blueprint                  Reusable access/security
                                      configuration concept from the
                                      lesson

  Conditional access                  Access decision based on configured
                                      conditions

  Access package                      Group of permissions that can be
                                      assigned together

  Sponsor                             Human accountable for an agent

  Orphaned agent                      Agent without an appropriate
                                      accountable owner
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 22. Check your understanding

Try to answer these without looking at the notes.

1.  What is Microsoft Foundry used for?
2.  What was Azure AI Studio?
3.  What is the purpose of a Foundry hub?
4.  What is the difference between a hub and a project?
5.  Where is an agent developed, and what runs the deployed agent?
6.  What is the model catalog?
7.  Does model deployment necessarily mean you receive a private
    physical copy of the model weights?
8.  What is the relationship between a model and an agent?
9.  What is an endpoint?
10. What is an API key used for?
11. Why should API keys not be stored in source code?
12. What is Azure Key Vault?
13. What does `os.getenv()` do?
14. What is the purpose of `DefaultAzureCredential`?
15. What is the difference between an agent identity and an identity
    blueprint?
16. What is conditional access?
17. What is an access package?
18. Why does an agent need a human sponsor?
19. What is an orphaned agent?
20. Why should an application use least-privilege permissions?

### Suggested answers

1.  To build, test, deploy, and manage AI applications and agents.
2.  Microsoft's earlier AI development platform experience.
3.  To organize related AI work, projects, and shared configuration.
4.  A hub is a higher-level organizing environment; a project is a
    workspace for a particular solution or group of related agents.
5.  The agent is developed and configured in a project; the relevant
    runtime/hosting capability runs its deployment.
6.  A collection of models available for evaluation and deployment.
7.  No. Hosting and deployment models vary; check the selected model's
    deployment and data-handling terms.
8.  The model provides language capabilities; the agent uses the model
    along with instructions, tools, and context.
9.  A URL through which an application reaches a deployed service.
10. To authenticate requests to a service that supports key-based
    authentication.
11. Source code can be shared, committed, or exposed; secrets should be
    stored and accessed securely.
12. An Azure service for storing and controlling access to secrets,
    keys, and certificates.
13. It reads an environment variable by name.
14. To provide a common credential interface that can use supported
    credential sources in different environments.
15. The identity identifies the agent; the blueprint is a reusable
    configuration describing intended access.
16. An access decision based on configured conditions.
17. A collection of permissions assigned together, potentially for a
    limited period.
18. To provide human accountability and ownership.
19. An agent without an appropriate accountable owner.
20. To limit the impact of mistakes or misuse and reduce unnecessary
    access.

------------------------------------------------------------------------

## 23. Practical learning plan

### Stage 1 --- Theory

-   Draw the subscription → hub → project → agent deployment hierarchy.
-   Explain hub versus project in your own words.
-   Explain model versus agent.
-   Explain endpoint versus API key.
-   Explain identity, blueprint, access package, conditional access, and
    sponsor.

### Stage 2 --- Azure Portal lab

In the current Microsoft Foundry portal, explore the supported workflow
for:

1.  Finding or creating the relevant Foundry resource.
2.  Creating or opening a project.
3.  Exploring the model catalog.
4.  Deploying an available model.
5.  Locating the endpoint and supported authentication method.
6.  Exploring agent creation and deployment.
7.  Reviewing identity, access, and tracing options where available.

The exact navigation and feature availability can vary by Foundry
experience, region, permissions, and product updates.

### Stage 3 --- Python code walkthrough

Practise:

1.  Reading an endpoint from an environment variable.
2.  Creating a `DefaultAzureCredential`.
3.  Connecting to Azure Key Vault.
4.  Retrieving a secret without printing it.
5.  Using the supported Foundry SDK/API to call the deployed model or
    agent.
6.  Handling missing configuration and authentication errors.

### Stage 4 --- Security review

Before deploying an application, check:

-   Are secrets absent from source code and Git history?
-   Does the application identity have only the permissions it needs?
-   Is the endpoint access method appropriate?
-   Are credentials and sensitive values excluded from logs?
-   Is there a human owner for the agent?
-   Are temporary permissions removed when no longer needed?

------------------------------------------------------------------------

## 24. Key takeaways

1.  Microsoft Foundry provides a platform for developing and operating
    AI applications and agents.
2.  A hub organizes higher-level AI work; a project organizes a
    particular solution.
3.  The agent service/runtime is responsible for running a deployed
    agent in supported deployment models.
4.  The model catalog helps developers discover and compare models.
5.  Deploying a model makes it available through a service; it does not
    universally imply a private physical copy of the model.
6.  An endpoint is the address used by application code to reach a
    deployed service.
7.  API keys are secrets and must not be hard-coded or committed to
    source control.
8.  Azure Key Vault can store secrets and control access to them.
9.  `DefaultAzureCredential` helps applications use supported credential
    sources across development and Azure-hosted environments.
10. Agent identity, blueprints, conditional access, access packages, and
    sponsors are governance concepts introduced in this lesson.
11. Always verify current product support and terminology before
    applying these concepts in a live Azure environment.

------------------------------------------------------------------------

## 25. Terminology and accuracy notes

This document follows the concepts and sequence of the supplied lesson
transcript. The following clarifications are important when turning the
theory into a real implementation:

-   The product name is **Microsoft Foundry**. The transcript's phrase
    "tool cooling" is a speech-recognition error for **tool calling**.
-   The transcript's "intra-agent ID" appears to refer to **agent
    identity** concepts. Use current Microsoft Entra and Foundry
    documentation for the exact feature names and supported workflows.
-   Hub-based and newer Foundry project experiences can have different
    resource structures. Do not assume every current Foundry project is
    nested under a hub in the same way.
-   A managed agent runtime is not necessarily the only way to host
    every agent architecture. Check the selected agent type and
    deployment model.
-   Model deployment does not universally mean that dedicated physical
    model weights are reserved for one customer. Deployment, capacity,
    isolation, and billing depend on the offering.
-   Data privacy and retention should be checked against the specific
    service terms and deployment configuration; do not assume all models
    have identical data-handling behaviour.
-   Identity blueprints, agent conditional access, access packages, and
    sponsor lifecycle workflows may depend on specific Microsoft
    Entra/Foundry features, licensing, preview status, and
    configuration. Verify current availability before building a lab
    around them.
-   `DefaultAzureCredential` does not grant permissions on its own. The
    identity selected by the credential chain must be authorized on the
    target resource.

### Official documentation

-   Microsoft Foundry: https://learn.microsoft.com/azure/ai-foundry/
-   Azure Identity for Python:
    https://learn.microsoft.com/python/api/overview/azure/identity-readme
-   Azure Key Vault documentation:
    https://learn.microsoft.com/azure/key-vault/
-   Azure SDK for Python:
    https://learn.microsoft.com/azure/developer/python/
-   Microsoft Entra documentation: https://learn.microsoft.com/entra/
