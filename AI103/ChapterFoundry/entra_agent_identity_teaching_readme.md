# Microsoft Entra Agent Identity and Security

## Complete Teaching Notes

## 1. Learning objectives

In this lesson, we will learn:

1.  Why every AI agent should have its own identity.
2.  What a service principal is and how it differs from a human
    identity.
3.  How an agent authenticates using a client ID and a secret or
    certificate.
4.  What the client credentials flow is.
5.  How `DefaultAzureCredential` helps across development and
    production.
6.  What a managed identity is and why it is useful.
7.  How to assign permissions to an agent using Azure RBAC.
8.  What an agent identity blueprint is.
9.  How conditional access and time-limited access packages add
    security.
10. Why an agent needs a human sponsor.
11. How agent activity can be audited.

> Terminology note: The source lesson uses the phrase "intra-agent ID".
> The Azure identity term used throughout this guide is **Microsoft
> Entra ID**. The standard Azure term is **service principal** (not
> "service principle").

------------------------------------------------------------------------

## 2. Why does an AI agent need its own identity?

Imagine an organization has 100 AI agents. All 100 agents were created
by the same developer.

Suppose every agent uses the developer's personal Azure login to access
resources.

For example:

-   Agent 1 reads files from a Storage Account.
-   Agent 2 reads customer records from a database.
-   Agent 3 checks virtual machine status.
-   Agent 4 updates an application configuration.

If all these actions run under the developer's identity, Azure logs may
show the developer as the identity performing the operations.

This creates a serious problem:

**How can we distinguish the developer's own actions from actions
performed by the agents?**

It becomes difficult to answer:

-   Which agent accessed a resource?
-   Which agent changed a configuration?
-   Which agent deleted or modified data?
-   Which agent should have been allowed to perform that action?

### The solution: give each agent its own identity

Instead of using the developer's identity, create a separate identity
for each agent.

``` text
Organization
    |
    +--- Developer (human identity)
    |
    +--- Agent 1 (its own identity)
    |
    +--- Agent 2 (its own identity)
    |
    +--- Agent 3 (its own identity)
    |
    +--- Agent 4 (its own identity)
```

This gives us:

-   Separate permissions for each agent.
-   Better audit logs.
-   Better control over what each agent can access.
-   Easier investigation when an agent performs an unexpected action.

**Key teaching point:** An agent should not automatically inherit the
developer's personal permissions.

------------------------------------------------------------------------

## 3. What is a service principal?

A **service principal** is an identity in Microsoft Entra ID that
represents an application or workload rather than a human user.

Think of it as a digital identity card for software.

A human employee signs in using a human account. An application or agent
can authenticate using its own service principal.

### Human identity vs service principal

  -----------------------------------------------------------------------
  Human identity                      Service principal
  ----------------------------------- -----------------------------------
  Represents a person.                Represents an application or
                                      workload.

  Usually signs in with username and  Commonly authenticates using a
  password, often with MFA.           client ID and secret or
                                      certificate.

  Used by employees.                  Used by applications, automation,
                                      and agents.

  Permissions are assigned to the     Permissions can be assigned to the
  human account.                      service principal.
  -----------------------------------------------------------------------

### Example

Suppose we create an agent named:

``` text
azure-vm-monitor-agent
```

We register its identity in Microsoft Entra ID. The registration
provides an application (client) ID and a corresponding service
principal in the tenant.

The agent can then authenticate as that application identity and request
access to permitted Azure resources.

### Important distinction

-   **App registration:** Defines the application identity and its
    configuration.
-   **Service principal:** The application identity's representation in
    a particular Entra tenant, used for access and authorization.

The two are closely related, but they are not interchangeable terms.

------------------------------------------------------------------------

## 4. Client ID, client secret, and certificate

When an agent authenticates as an application, it needs to identify
itself and prove that it is authorized to use that identity.

Three important terms are:

### A. Client ID

The client ID is the public identifier of the application.

Example:

``` text
Client ID:
11111111-2222-3333-4444-555555555555
```

It tells Microsoft Entra ID which application is requesting
authentication.

The client ID is not a password. It is not sufficient on its own to
prove the application's identity.

### B. Client secret

A client secret is a private credential associated with the application.

It is similar to a password for the application.

The application sends its client ID and secret to Microsoft Entra ID
during authentication.

Important points:

-   Treat it like a password.
-   Do not put it in source code or GitHub.
-   Store it securely, for example in Azure Key Vault.
-   Set an expiry and rotate it before it expires.
-   If exposed, revoke or rotate it immediately.

### C. Certificate

A certificate-based credential can be used instead of a client secret.

It uses cryptographic keys to prove the application's identity.

At a high level:

-   The application holds the private key.
-   Microsoft Entra ID has the corresponding public certificate
    information.
-   The application proves possession of the private key during
    authentication.

Certificates can provide stronger credential-management practices than
long-lived shared secrets, but their private keys still need secure
storage and rotation.

  -----------------------------------------------------------------------
  Item                    Purpose                 Is it confidential?
  ----------------------- ----------------------- -----------------------
  Client ID               Identifies the          No; it is not a
                          application.            password.

  Client secret           Proves the application  Yes.
                          possesses a credential. 

  Private key             Used for                Yes.
                          certificate-based       
                          authentication.         

  Public certificate      Provides public-key     Generally no.
                          information for         
                          verification.           
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 5. How does an agent get its own identity?

The source lesson describes registering an agent identity through the
Foundry project settings.

The conceptual workflow is:

1.  Open the relevant Azure AI Foundry project.
2.  Open the agent identity or identity settings available in that
    experience.
3.  Enable the Entra agent identity capability if it is supported and
    available.
4.  Register or configure the agent identity.
5.  Associate the agent with its identity.
6.  Configure the required authentication and permissions.
7.  Assign an accountable human sponsor where the feature requires one.

The identity registration process creates or associates the required
Entra identity, depending on the Foundry feature and configuration.

**Important:** Foundry interfaces and agent identity capabilities can
vary by product version, preview status, and tenant configuration. Do
not assume that every Foundry project has the same identity-registration
controls.

### One agent, one identity

The lesson's central security principle is that each agent should have a
separately identifiable identity.

``` text
Agent: VM Monitor
    |
    +--- Identity: vm-monitor-agent

Agent: Storage Reader
    |
    +--- Identity: storage-reader-agent

Agent: Database Helper
    |
    +--- Identity: database-helper-agent
```

This allows the organization to assign and audit permissions separately.

------------------------------------------------------------------------

## 6. What is the client credentials flow?

The **client credentials flow** is an OAuth 2.0 authentication flow used
by an application to authenticate as itself.

It is commonly used for background services that do not need a human
user to sign in for each request.

### Step-by-step flow

``` text
AI Agent / Application
       |
       | 1. Sends client ID
       |    and client secret
       v
Microsoft Entra ID
       |
       | 2. Validates application credentials
       |
       | 3. Issues access token
       v
AI Agent / Application
       |
       | 4. Sends access token
       |    in Authorization header
       v
Azure API / Protected Resource
       |
       | 5. Validates token and permissions
       v
Access allowed or denied
```

### Step 1: Agent requests authentication

The agent provides:

-   Tenant ID.
-   Client ID.
-   Client secret or certificate assertion.

### Step 2: Microsoft Entra ID validates the credentials

Entra ID checks whether the application can authenticate.

### Step 3: Entra ID issues an access token

If authentication succeeds, Entra ID issues a time-limited access token
for the requested resource.

### Step 4: Agent calls an API

The agent includes the token in its request:

``` http
Authorization: Bearer ACCESS_TOKEN
```

### Step 5: Resource checks authorization

The target service validates the token and checks whether the
application has the required permission.

**Important difference:**

-   Authentication asks: "Who are you?"
-   Authorization asks: "What are you allowed to do?"

A valid token does not mean the agent can access every Azure resource.
It still needs the appropriate permissions.

### Token expiry

Access tokens are time-limited. The exact lifetime depends on the token
and service configuration; do not assume that every token always expires
after exactly one hour.

The SDK or authentication library can request a new token when needed.

------------------------------------------------------------------------

## 7. What is DefaultAzureCredential?

When developing an agent, the application may run in several
environments:

1.  Developer laptop.
2.  Test environment.
3.  Azure-hosted production environment.

Each environment may use a different authentication method.

For example:

-   On a developer laptop, the developer may already be signed in using
    Azure CLI or Visual Studio.
-   In Azure, the application may use a managed identity.
-   In another environment, a service principal may be configured
    through environment variables.

Changing authentication code for every environment is inconvenient.

### Solution: DefaultAzureCredential

`DefaultAzureCredential` is an authentication helper from the Azure
Identity SDK.

It tries a sequence of supported credential sources and uses one that
can successfully authenticate.

The exact credential chain and order depend on the SDK version and
configuration. Common sources include environment credentials, workload
identity, managed identity, and developer credentials such as Azure CLI
or Visual Studio Code.

### Python example

Install the package:

``` bash
pip install azure-identity
```

Code:

``` python
from azure.identity import DefaultAzureCredential

# Create an authentication credential
credential = DefaultAzureCredential()

# The Azure SDK can use this credential
# when it needs to authenticate to an Azure service.
```

### How it helps

``` text
                 Application Code
                        |
                        v
              DefaultAzureCredential
                        |
            +-----------+-----------+
            |                       |
       Local development       Azure production
            |                       |
       Developer login          Managed identity
            |                       |
            +-----------+-----------+
                        |
                 Authentication
```

The application can use the same credential abstraction in both
environments.

**Important:** `DefaultAzureCredential` does not automatically create
permissions. The identity it selects must already have the required
access.

------------------------------------------------------------------------

## 8. What is a managed identity?

A **managed identity** is an Azure-managed identity for a workload.

Azure manages the credentials behind the identity, so your application
does not need to store a client secret in its code or configuration.

Think of it this way:

Without managed identity:

``` text
Application
    |
    +--- Client ID
    |
    +--- Client Secret
    |
    +--- Secret storage and rotation responsibility
```

With managed identity:

``` text
Azure-hosted Application
    |
    v
Managed Identity
    |
    v
Microsoft Entra ID
    |
    v
Access Token
```

The application requests a token through the Azure identity
infrastructure. It does not need to handle a long-lived client secret.

### Types of managed identity

  -----------------------------------------------------------------------
  Type                                Explanation
  ----------------------------------- -----------------------------------
  System-assigned                     Created for one Azure resource and
                                      tied to that resource's lifecycle.

  User-assigned                       Created as a separate Azure
                                      resource and can be associated with
                                      multiple supported resources.
  -----------------------------------------------------------------------

### Example

Suppose you host a Python application on an Azure Virtual Machine.

You want it to read files from an Azure Storage Account.

Instead of putting a storage account key in the Python code:

1.  Enable a managed identity on the VM.
2.  Assign the required Storage data role to that identity.
3.  Use `DefaultAzureCredential` in Python.
4.  Use the Azure Storage SDK to access the account.

The application can authenticate without storing a storage key or client
secret.

### Python example

Install:

``` bash
pip install azure-identity azure-storage-blob
```

Code:

``` python
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

# Obtain a credential using the available Azure identity.
credential = DefaultAzureCredential()

# Connect to the Storage Account.
account_url = "https://<storage-account>.blob.core.windows.net"

blob_service_client = BlobServiceClient(
    account_url=account_url,
    credential=credential
)

# List containers.
for container in blob_service_client.list_containers():
    print(container["name"])
```

Before this code can read the data, the selected identity must have an
appropriate Storage data-plane role, such as **Storage Blob Data
Reader**, at the required scope.

### Important teaching point

Managed identity removes the need for your application to manage a
client secret. It does not remove the need to configure authorization.

------------------------------------------------------------------------

## 9. What is an agent identity blueprint?

An **agent identity blueprint**, as described in the lesson, is a
reusable definition of the permissions an agent should receive.

Imagine an organization has multiple agents.

One agent needs to read blobs. Another needs to read a database. A third
needs access to both.

Instead of manually repeating permission assignments for every agent, an
organization can define reusable permission sets.

### Example blueprint

``` text
Blueprint: Storage-Reader-Agent

Permissions:
    |
    +--- Storage Blob Data Reader
    |       Scope: Training Storage Account
    |
    +--- Reader
            Scope: Selected Resource Group
```

Another example:

``` text
Blueprint: Database-Reader-Agent

Permissions:
    |
    +--- Required database read permission
```

The blueprint concept helps standardize access.

### Why use blueprints?

-   Reuse permission definitions.
-   Reduce manual configuration.
-   Keep agent access consistent.
-   Track changes through version control.
-   Make reviews easier.

### Important distinction

A blueprint is a permission-definition concept. It is not itself an
access token, an identity, or an Azure RBAC role.

The exact blueprint feature and its automation depend on the platform
implementation. The source lesson describes applying a blueprint to an
agent identity so that its listed role assignments are granted.

------------------------------------------------------------------------

## 10. Assigning permissions using Azure RBAC

**Azure Role-Based Access Control (RBAC)** controls who can perform
which operations on Azure resources.

An agent's service principal can receive an Azure role assignment just
like a human identity or other supported security principal.

### Example requirement

An agent needs to read blob files from a Storage Account.

It should not be able to delete or modify those files.

A suitable starting point is:

``` text
Role: Storage Blob Data Reader

Scope: Required Storage Account or container
Principal: Agent's service principal
```

### Portal workflow

1.  Open the Azure Portal.
2.  Open the target Storage Account.
3.  Select **Access control (IAM)**.
4.  Select **Add**.
5.  Select **Add role assignment**.
6.  Search for **Storage Blob Data Reader**.
7.  Select the agent's service principal.
8.  Review the scope and save the assignment.

### RBAC concepts

  -----------------------------------------------------------------------
  Term                                Meaning
  ----------------------------------- -----------------------------------
  Security principal                  The identity receiving access.

  Role definition                     The collection of permitted
                                      actions.

  Scope                               The resource or resource hierarchy
                                      where access applies.

  Role assignment                     The association between a
                                      principal, role, and scope.
  -----------------------------------------------------------------------

### Least privilege principle

Give the agent only the permissions required for its task.

For example:

  -----------------------------------------------------------------------
  Agent task                          Better starting permission
  ----------------------------------- -----------------------------------
  Read blob files                     Storage Blob Data Reader

  View resource configuration         Reader

  Modify a specific resource          A narrowly scoped role that permits
                                      the required change

  Manage all resources                Avoid broad access unless genuinely
                                      necessary and approved
  -----------------------------------------------------------------------

Do not give Contributor or Owner simply because it is convenient.

**Remember:** Azure's Reader role is not the same as a Storage Blob Data
Reader role. The former reads resource configuration; the latter
provides access to blob data.

------------------------------------------------------------------------

## 11. What is Conditional Access?

Conditional Access is a Microsoft Entra security capability that can
apply conditions to access decisions.

The lesson introduces examples such as:

-   Network location.
-   Time-related restrictions.
-   Risk signals.

For example, an organization may want sensitive access to be available
only under approved conditions.

``` text
Agent requests access
        |
        v
Conditional Access evaluation
        |
        +--- Conditions satisfied
        |        |
        |        v
        |     Continue access flow
        |
        +--- Conditions not satisfied
                 |
                 v
              Block access
```

### Example 1: Network condition

A workload should only access a sensitive service from an approved
network environment.

### Example 2: Time restriction

A business process should only run during an approved operating window.

### Example 3: Risk-based control

An unusual activity pattern may trigger additional controls or a block,
depending on the configured policy.

### Important accuracy note

Conditional Access policy support depends on the identity type, workload
identity capabilities, tenant configuration, and policy conditions. Do
not assume that every user-oriented Conditional Access feature applies
identically to every service principal or agent. Validate the supported
workload-identity policy conditions in your tenant.

------------------------------------------------------------------------

## 12. What is an access package?

An **access package** is a way to bundle access resources and manage
access requests and approvals for a defined period.

The lesson's example is temporary access for an agent.

### Example

A developer needs an agent to access sensitive data for 24 hours.

Instead of permanently assigning the permissions:

1.  The developer requests the access package.
2.  The appropriate manager or approver reviews the request.
3.  The access is granted for the approved period.
4.  When the assignment expires, the access is removed according to the
    package configuration.

``` text
Developer requests access
          |
          v
Manager / Approver
          |
          v
Request approved?
      /       \
    Yes        No
     |          |
     v          v
Grant access   No access
     |
     v
Access duration expires
     |
     v
Access removed
```

### Why is this useful?

-   Temporary access instead of permanent access.
-   Approval-based access.
-   Better governance.
-   Reduced forgotten permissions.
-   Easier access reviews.

**Important:** Access packages and their expiration behavior are
governed by Microsoft Entra entitlement management configuration and
licensing. The exact approval and removal behavior must be configured;
it is not automatic merely because an agent exists.

------------------------------------------------------------------------

## 13. What is an agent sponsor?

A **sponsor** is a human who is accountable for an agent.

An agent may operate automatically, but an organization still needs
human accountability.

Imagine an agent that can read customer information and create support
tickets.

Who is responsible for reviewing its activity? Who approves its access?
Who ensures it is still needed?

A sponsor provides that human accountability.

### Sponsor responsibilities described in the lesson

-   Review agent activity and logs.
-   Approve access requests where required.
-   Respond to security alerts.
-   Ensure the agent has an accountable owner.
-   Help manage the agent lifecycle.

### Why is a sponsor important?

Without an accountable owner, an organization may end up with agents
that:

-   Nobody monitors.
-   Retain unnecessary access.
-   Continue operating after their original business purpose ends.
-   Have permissions nobody understands.

### Primary and backup sponsors

An organization may define a primary sponsor and backup sponsors,
depending on the supported governance process.

This helps ensure continuity when the primary sponsor is unavailable.

### What if the sponsor leaves?

The source lesson describes a lifecycle in which an agent without an
accountable sponsor can be suspended until a replacement sponsor is
assigned.

The exact suspension behavior, timing, and reassignment process depend
on the agent identity governance feature and tenant configuration. Treat
the example in the lesson as a described governance workflow, not a
universal default for every Azure agent.

------------------------------------------------------------------------

## 14. Auditing agent activity

Auditing helps answer:

-   Which agent accessed the resource?
-   What action did it perform?
-   When did it happen?
-   Which identity was used?
-   Which user initiated the request?

### Why separate user and agent logs?

Imagine a human user asks an agent to retrieve a database record.

There are two different events:

1.  The user requested the operation.
2.  The agent accessed the database using its own identity.

These should be distinguishable.

``` text
Human user
    |
    | Requests information
    v
AI Agent
    |
    | Authenticates using its own identity
    v
Database
```

A useful audit trail should help distinguish the initiating user from
the workload identity that performed the downstream operation.

### Useful audit information

Depending on the service and diagnostic configuration, logs may contain:

-   Application or client ID.
-   Resource accessed.
-   Operation performed.
-   Timestamp.
-   Result or status.
-   Source IP address, where available.
-   Correlation or request ID.
-   Initiating user information, where available.

### Azure Monitor

Azure Monitor can collect and analyze supported diagnostic and activity
logs.

A typical investigation is:

1.  Enable the relevant diagnostic settings.
2.  Send supported logs to a Log Analytics workspace.
3.  Identify the agent's application or client ID.
4.  Filter the relevant logs.
5.  Review the operations and timestamps.
6.  Correlate them with the user request where the required logs are
    available.

Not every service automatically sends every field to Azure Monitor. The
relevant logging sources and diagnostic settings must be configured.

------------------------------------------------------------------------

## 15. Secure coding practices

The lesson emphasizes using a consistent authentication pattern across
environments.

### Avoid hard-coded credentials

Do not do this:

``` python
CLIENT_SECRET = "my-secret-value"
```

Do not commit secrets into GitHub or place them in a public
configuration file.

### Prefer managed identity in Azure

For supported Azure-hosted workloads:

``` python
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
```

The application can use the managed identity when running in Azure,
provided that the identity is enabled and has the required permissions.

### For local development

Use an approved developer sign-in method, such as Azure CLI
authentication, where appropriate.

### If a service principal secret is necessary

-   Store the secret in Azure Key Vault or an approved secret store.
-   Restrict access to the secret.
-   Rotate it before expiry.
-   Never print it in application logs.
-   Never commit it to source control.

------------------------------------------------------------------------

## 16. End-to-end practical scenario

### Requirement

Create an AI agent that checks files in an Azure Storage Account.

The agent should:

-   Have its own identity.
-   Read blob data.
-   Not delete or modify blobs.
-   Use secure authentication.
-   Have its activity auditable.

### Architecture

``` text
              Human User
                  |
                  v
             AI Agent
                  |
          Agent Identity
                  |
           Microsoft Entra ID
                  |
          Access Token issued
                  |
                  v
           Azure Storage
                  |
          Storage Blob Data Reader
                  |
                  v
             Read Blob Data
```

### Implementation plan

  -----------------------------------------------------------------------
  Step                    Activity                Why?
  ----------------------- ----------------------- -----------------------
  1                       Create the agent.       Define the task and
                                                  behavior.

  2                       Configure its identity. Give the agent a
                                                  distinct workload
                                                  identity.

  3                       Enable managed identity Authenticate securely.
                          or configure an         
                          approved application    
                          credential.             

  4                       Assign Storage Blob     Allow read-only blob
                          Data Reader.            access.

  5                       Configure the agent's   Give it a way to call
                          tool or application     the Storage service.
                          integration.            

  6                       Configure diagnostic    Record supported
                          logging.                operations.

  7                       Assign a human owner or Maintain
                          sponsor where           accountability.
                          supported.              

  8                       Test both allowed and   Verify least privilege.
                          denied actions.         
  -----------------------------------------------------------------------

### Expected security tests

  -----------------------------------------------------------------------
  Test                                Expected result
  ----------------------------------- -----------------------------------
  List permitted containers or blobs  Allowed if the role scope and API
                                      permissions permit it.

  Read an authorized blob             Allowed.

  Delete a blob                       Denied.

  Access an unrelated resource        Denied unless separately
                                      authorized.
  -----------------------------------------------------------------------

This practical demonstrates that an agent's instructions do not enforce
security by themselves. The actual identity and Azure permissions
enforce access.

------------------------------------------------------------------------

## 17. Quick revision: important terms

  -----------------------------------------------------------------------
  Term                                Simple meaning
  ----------------------------------- -----------------------------------
  Microsoft Entra ID                  Microsoft's identity and access
                                      management service.

  Service principal                   Identity representing an
                                      application or workload in a
                                      tenant.

  App registration                    Application identity definition and
                                      configuration.

  Client ID                           Public identifier of an
                                      application.

  Client secret                       Private application credential.

  Certificate                         Cryptographic credential used to
                                      prove application identity.

  Authentication                      Proving who or what is requesting
                                      access.

  Authorization                       Deciding what the identity is
                                      allowed to do.

  Access token                        Time-limited credential presented
                                      to a protected service.

  Client credentials flow             OAuth flow for an application
                                      authenticating as itself.

  Managed identity                    Azure-managed workload identity
                                      that avoids application-managed
                                      secrets.

  DefaultAzureCredential              SDK credential helper that tries
                                      supported authentication sources.

  Azure RBAC                          Role-based permission management
                                      for Azure resources.

  Least privilege                     Give only the access required for
                                      the task.

  Conditional Access                  Policies that evaluate conditions
                                      for access.

  Access package                      A governed bundle of access that
                                      can include approval and duration.

  Sponsor                             Human accountable for an agent.

  Audit log                           Record of identity and activity
                                      events.

  Blueprint                           Reusable permission-definition
                                      concept described in the lesson.
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 18. Knowledge check

Try answering these questions before reading the answers.

1.  Why should every agent have its own identity?
2.  What is a service principal?
3.  What is the difference between a client ID and a client secret?
4.  Is a client ID a password?
5.  What is the client credentials flow?
6.  What is an access token?
7.  What is the difference between authentication and authorization?
8.  Why is `DefaultAzureCredential` useful?
9.  What is a managed identity?
10. Does managed identity automatically grant Storage access?
11. What is the purpose of Azure RBAC?
12. What does least privilege mean?
13. What is an agent identity blueprint?
14. What is Conditional Access used for?
15. What is an access package?
16. Why does an agent need a human sponsor?
17. Why should user activity and agent activity be distinguishable in
    logs?

### Suggested answers

1.  To isolate permissions and audit activity for each agent.
2.  An Entra identity representing an application or workload.
3.  The client ID identifies the application; the secret is a
    confidential credential used to authenticate it.
4.  No.
5.  An OAuth flow in which an application authenticates as itself.
6.  A time-limited credential used to access a protected resource.
7.  Authentication verifies identity; authorization checks permissions.
8.  It supports multiple authentication sources across development and
    production environments.
9.  An Azure-managed workload identity that avoids storing
    application-managed secrets.
10. No. It still needs an appropriate role assignment.
11. To grant access to identities through roles and scopes.
12. Grant only the permissions required.
13. A reusable permission definition for agents, as described in the
    lesson.
14. To evaluate configured conditions before allowing access.
15. A governed bundle of access that can include approval and an
    expiration period.
16. To maintain human accountability for agent operation and access.
17. To determine which user initiated a request and which workload
    identity performed the downstream action.

------------------------------------------------------------------------

## 19. Trainer's summary

The most important concept in this lesson is:

**An AI agent must have a distinct identity so that its permissions and
activities can be managed separately from the developer or user who
created or invoked it.**

Remember the flow:

``` text
Agent
  |
  v
Agent identity (service principal / managed identity)
  |
  v
Authentication
  |
  v
Access token
  |
  v
Authorization through permissions such as Azure RBAC
  |
  v
Access to the permitted resource
  |
  v
Auditing and human accountability
```

Security is not achieved by simply creating an agent. It requires
identity, authentication, authorization, least privilege, monitoring,
and accountable ownership.

### Suggested teaching duration

  Topic                                             Approx. time
  --------------------------------------------- ----------------
  Why agents need identities                           5 minutes
  Service principals and credentials                  10 minutes
  Client credentials flow                             10 minutes
  DefaultAzureCredential and managed identity         10 minutes
  Blueprints and Azure RBAC                           10 minutes
  Conditional Access and access packages              10 minutes
  Sponsors and auditing                               10 minutes
  Practical scenario and knowledge check              15 minutes
  **Total**                                       **80 minutes**

**Trainer closing question:** If an AI agent has permission to read
files from an Azure Storage Account, what prevents it from deleting
those files?

Expected answer: its assigned permissions and the scope of its role. For
example, Storage Blob Data Reader grants read access rather than blob
deletion permissions. The agent's prompt or instructions alone are not
the security boundary.
