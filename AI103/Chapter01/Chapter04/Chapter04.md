> **Original lab notes, kept for reference.** The project has changed since: follow `foundry-bicep-python-lab/README.md` for the current commands and code.

# Microsoft Foundry: Infrastructure as Code with Bicep and Client-Side Python Orchestration

> **Lab guide based on the code-walkthrough transcript.** This README
> turns the walkthrough into a repeatable, teaching-friendly lab. It
> covers local setup, Azure CLI, Bicep deployment, reading deployment
> outputs, calling a deployed model from Python, maintaining
> conversation history, and cleaning up resources.

## 1. What you will build

In the previous portal-based lab, you created Microsoft Foundry
resources and deployed a model manually. In this lab, you repeat the
workflow using code:

1.  Prepare a Python development environment in VS Code.
2.  Install the Python packages used by the sample.
3.  Install and sign in to Azure CLI.
4.  Install or upgrade Bicep.
5.  Create an Azure Resource Group.
6.  Deploy the Foundry resource, project, and model deployment through a
    Bicep template.
7.  Read the endpoint and deployment name from deployment outputs.
8.  Run a Python command-line chat program that calls the model
    directly.
9.  Inspect the conversation history and model response.
10. Delete the resource group and, where applicable, purge soft-deleted
    resources.

The goal is to learn both **Infrastructure as Code (IaC)** and the
fundamentals of **client-side orchestration**.

### Expected result

At the end, you should be able to type a question in the VS Code
terminal, send it to your deployed model in Foundry, receive a response,
and ask a follow-up question that uses the earlier messages in the same
running session.

This is a development exercise, not a production application. The sample
does not implement persistent memory, tools, an MCP server, a web API,
or a deployed application service.

------------------------------------------------------------------------

## 2. Why are we doing this?

### Portal deployment versus code deployment

  -----------------------------------------------------------------------
  Portal approach                     Code approach
  ----------------------------------- -----------------------------------
  You create resources by clicking    You describe resources in Bicep and
  through the Azure Portal.           deploy them with Azure CLI.

  Repeating the setup requires        You can reuse the same template and
  repeating the clicks.               parameters.

  It is easy to miss a setting or     The template makes the intended
  choose a different value.           configuration reviewable.

  Changes can be difficult to track   Template changes can be stored in
  manually.                           Git and reviewed.
  -----------------------------------------------------------------------

**Infrastructure as Code** means describing infrastructure in files
instead of relying only on manual portal actions. Bicep is an
Azure-native language for describing Azure resources. Azure Resource
Manager (ARM) processes the deployment; Bicep is compiled to an ARM JSON
template as part of that process.

### Why use a separate Python virtual environment?

Different projects can require different package versions. If every
project shares one Python environment, installing or upgrading a package
for one project can break another project.

A virtual environment isolates the packages for this lab.

### What is client-side orchestration?

In this lab, Python runs on your computer and directly sends requests to
the deployed language model. Your Python program controls:

-   the system instruction;
-   the user input;
-   the conversation history;
-   when a request is sent;
-   how the response is extracted and displayed.

This is called **client-side orchestration** because the client
application (the Python program) coordinates the interaction.

### How is server-side orchestration different?

In server-side orchestration, an application uses a service-side agent
or orchestration capability hosted by the platform. The platform can
manage more of the workflow, depending on the agent design and features
used.

  -----------------------------------------------------------------------
  Client-side orchestration           Server-side orchestration
  ----------------------------------- -----------------------------------
  Python sends requests directly to   The application interacts with a
  the model.                          hosted agent/orchestration service.

  Your code maintains message history The agent service may manage
  in this example.                    conversation threads and related
                                      state.

  You explicitly control the request  More orchestration can be handled
  flow.                               by the platform.

  Useful for learning the model API   Useful when you want hosted agent
  and custom workflows.               capabilities and less
                                      client-managed orchestration.
  -----------------------------------------------------------------------

Neither approach is automatically best for every situation. Choose based
on security, control, available features, operational needs, and
application architecture.

------------------------------------------------------------------------

## 3. Architecture and request flow

``` text
Developer workstation
|
+-- VS Code
|   |
|   +-- Python virtual environment
|   |     +-- PyYAML
|   |     +-- Azure Identity
|   |     +-- OpenAI SDK
|   |
|   +-- Python application
|         |
|         +-- Reads config.yaml (system prompt)
|         +-- DefaultAzureCredential obtains an Azure identity
|         +-- Gets an Azure access token
|         +-- Sends messages to the model deployment
|         +-- Adds the model response to conversation history
|
+-- Azure CLI
      |
      +-- az login
      +-- az group create
      +-- az deployment group create
             |
             +-- Bicep template
                    |
                    +-- Foundry resource
                    +-- Foundry project
                    +-- Model deployment
```

**Important distinction:** Bicep deploys the Azure infrastructure.
Python uses the endpoint and model deployment created by that
infrastructure. The Python program does not create the Foundry
resources.

------------------------------------------------------------------------

## 4. Prerequisites

Before starting, make sure you have:

-   An Azure subscription with permission to create the required
    resources and role assignments.
-   A Windows computer for the exact VS Code walkthrough shown in the
    transcript. Linux and macOS users can follow the concepts but may
    need different activation commands and paths.
-   Visual Studio Code.
-   Python 3 installed.
-   Azure CLI installed.
-   Bicep CLI available through Azure CLI.
-   The lab's Bicep file(s), Python file, YAML configuration file, and
    `requirements.txt`.

### Check the installed tools

Open VS Code and select **Terminal → New Terminal**.

``` powershell
python --version
py --version
az version
az bicep version
```

If a command is not recognized, install the relevant tool and reopen VS
Code so the terminal can refresh its PATH.

> **Subscription and cost warning:** A free trial does not guarantee
> that every model, region, quota, or resource is available. Some
> subscriptions may need a billing upgrade or additional access. Check
> the current pricing and quota for the selected model and region before
> deploying. Model inference can incur token-based charges, and other
> Azure resources may have their own charges.

------------------------------------------------------------------------

## 5. Step 1 --- Create a project folder in VS Code

Create a folder for this lab and open it in VS Code.

A useful folder layout is:

``` text
foundry-bicep-python-lab/
|
+-- infra/
|   +-- main.bicep
|   +-- parameters/
|       +-- dev.bicepparam
|
+-- app/
|   +-- main.py
|   +-- config.yaml
|
+-- requirements.txt
+-- .gitignore
+-- README.md
```

The transcript refers to a Bicep deployment script, a Python script, a
YAML configuration file, a requirements file, and a VS Code
`launch.json` debugger configuration. Your downloaded lab files may use
different filenames. Keep the filenames consistent with the commands and
debugger configuration you actually use.

------------------------------------------------------------------------

## 6. Step 2 --- Create and activate a Python virtual environment

Run these commands from the project folder.

### Windows PowerShell

``` powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of its execution policy, use the
activation method approved for your machine or run the lab in Command
Prompt:

``` cmd
.venv\Scripts\activate.bat
```

### Linux or macOS

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### What does each command mean?

  -----------------------------------------------------------------------
  Command / term                      Meaning
  ----------------------------------- -----------------------------------
  `py` / `python3`                    Starts the Python interpreter.

  `-m venv`                           Runs Python's built-in
                                      virtual-environment module.

  `.venv`                             The directory that will contain
                                      this project's isolated Python
                                      environment.

  `Activate.ps1`                      Activates the environment in
                                      PowerShell.

  `activate`                          Activates the environment in a
                                      Linux/macOS shell.
  -----------------------------------------------------------------------

When the environment is active, the terminal usually shows `(.venv)` at
the beginning of the prompt.

### Select the interpreter in VS Code

1.  Press `Ctrl+Shift+P`.
2.  Search for **Python: Select Interpreter**.
3.  Select the interpreter inside this project's `.venv` folder.
4.  Confirm that VS Code is using the same environment as the terminal.

If you close and reopen VS Code, check the selected interpreter again.
The transcript highlights that VS Code may sometimes fall back to the
base Python interpreter.

------------------------------------------------------------------------

## 7. Step 3 --- Install Python dependencies

Create or inspect `requirements.txt`.

``` text
PyYAML
azure-identity
openai
```

Install the packages:

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Why are these packages needed?

  -----------------------------------------------------------------------
  Package                             Why the lab uses it
  ----------------------------------- -----------------------------------
  `PyYAML`                            Reads the system prompt from
                                      `config.yaml`.

  `azure-identity`                    Provides `DefaultAzureCredential`
                                      and Azure token helpers.

  `openai`                            Provides the OpenAI-compatible
                                      Python client used to send chat
                                      requests to the Azure-hosted model.
  -----------------------------------------------------------------------

### What does `-r` mean?

`-r` tells `pip` to read package names from a requirements file. This
avoids installing each dependency separately.

### Verify installation

``` powershell
python -m pip show PyYAML
python -m pip show azure-identity
python -m pip show openai
```

If installation fails, first check that the virtual environment is
active and that `python` and `pip` refer to the same environment:

``` powershell
python -c "import sys; print(sys.executable)"
python -m pip --version
```

------------------------------------------------------------------------

## 8. Step 4 --- Install and sign in to Azure CLI

Azure CLI lets you manage Azure from a terminal.

Install Azure CLI using the official Microsoft installation instructions
for your operating system. After installation, close and reopen VS Code,
then verify:

``` powershell
az version
```

Sign in:

``` powershell
az login
```

A browser window normally opens. Sign in with the account that has
access to the Azure subscription used for this lab.

List the subscriptions available to your signed-in account:

``` powershell
az account list --output table
```

Select the intended subscription:

``` powershell
az account set --subscription "<SUBSCRIPTION_ID_OR_NAME>"
```

Verify the active subscription:

``` powershell
az account show --output table
```

### Important: which identity is being used?

`az login` authenticates the Azure CLI user. Later, Python's
`DefaultAzureCredential` can use developer credentials available on the
machine, including Azure CLI credentials in supported configurations.

This is convenient for local development. It does **not** mean that the
Python application has a managed identity on your laptop. A managed
identity is available to supported Azure-hosted resources, not to an
ordinary local Windows computer.

------------------------------------------------------------------------

## 9. Step 5 --- Install or upgrade Bicep

Bicep is the language used to describe the Azure resources in this lab.

Install Bicep:

``` powershell
az bicep install
```

Upgrade it:

``` powershell
az bicep upgrade
```

Check the installed version:

``` powershell
az bicep version
```

### Why Bicep?

Without IaC, you could manually create each resource in the Azure
Portal. With Bicep, you describe the desired resources in a file and
deploy that file repeatedly.

Bicep is declarative: you describe the desired end state, rather than
writing every low-level operation to create each resource.

### Bicep deployment lifecycle

``` text
main.bicep
    |
    v
Bicep compilation
    |
    v
ARM deployment template
    |
    v
Azure Resource Manager validates and processes deployment
    |
    v
Azure resources are created or updated
    |
    v
Deployment outputs are returned
```

------------------------------------------------------------------------

## 10. Step 6 --- Create an Azure Resource Group

A Resource Group is a logical container for related Azure resources. In
this lab, it groups the Foundry resource and project-related resources
so that the lab can be managed and cleaned up together.

Choose a unique name and a region that supports the resources and model
you intend to deploy.

``` powershell
$RG_NAME = "rg-foundry-code-lab"
$LOCATION = "australiaeast"

az group create `
  --name $RG_NAME `
  --location $LOCATION `
  --output json
```

The transcript uses Australia East because the instructor is in
Brisbane. You should choose a region suitable for your own subscription
and the required Foundry/model availability. Do not assume every model
is available in every region.

### Explain the command

  Part               Meaning
  ------------------ -----------------------------------------
  `az`               Runs Azure CLI.
  `group`            Selects Resource Group operations.
  `create`           Creates a Resource Group.
  `--name`           Sets the Resource Group name.
  `--location`       Sets its Azure metadata location.
  `--output json`    Displays the result as JSON.
  Backtick `` ` ``   PowerShell line-continuation character.

Verify the Resource Group:

``` powershell
az group show --name $RG_NAME --output table
```

You can also open the Azure Portal → **Resource groups** and confirm
that the group exists. At this point it should be empty.

------------------------------------------------------------------------

## 11. Step 7 --- Prepare and deploy the Bicep template

The transcript's Bicep deployment creates the Foundry resource, the
Foundry project, and a model deployment. The actual resource
declarations and API versions are in the course's supplied Bicep file.

> **Use the supplied Bicep template for the exact resource
> definitions.** The transcript does not include the complete Bicep
> source, so this guide does not invent resource types, API versions,
> SKU values, model identifiers, or deployment properties. These details
> can change and must match the current Foundry resource schema and the
> model available to your subscription.

### 7.1 Change the unique course prefix

The instructor changes a numeric prefix because globally unique resource
names may already be taken.

Use a prefix that is unique for your deployment. Do not copy the
instructor's example value. Search and replace it consistently across
the files that use it.

For example, if the supplied template has a parameter called
`coursePrefix`, pass a value appropriate to that parameter:

``` powershell
$PREFIX = "youruniquevalue"
```

The exact parameter name and allowed format must come from your Bicep
file.

### 7.2 Understand Bicep parameters

A parameter allows the same template to be reused with different values.

Typical values that a Foundry deployment template may need include:

-   a unique resource name or prefix;
-   Azure region;
-   project name;
-   model deployment name;
-   model identifier/version;
-   deployment capacity or quota-related settings.

These are examples of common deployment inputs, not a claim that every
supplied template uses these exact parameter names.

### 7.3 Validate the template

From the project directory, validate the Bicep file:

``` powershell
az bicep build --file .\infra\main.bicep
```

This checks Bicep compilation. It does not guarantee that Azure will
accept every resource property, that the subscription has quota, or that
the chosen model is available.

You can also run an ARM validation against the Resource Group once your
parameter values are ready:

``` powershell
az deployment group validate `
  --resource-group $RG_NAME `
  --template-file .\infra\main.bicep `
  --parameters <YOUR_PARAMETER_ARGUMENTS>
```

Replace `<YOUR_PARAMETER_ARGUMENTS>` with the parameter arguments
required by the supplied template. For example, a template with a
`location` parameter might use `location=$LOCATION`. Do not paste the
angle-bracket placeholder literally.

### 7.4 Deploy the template

The general deployment command is:

``` powershell
az deployment group create `
  --resource-group $RG_NAME `
  --template-file .\infra\main.bicep `
  --parameters <YOUR_PARAMETER_ARGUMENTS> `
  --name "foundry-lab-deployment"
```

If your course files use a different Bicep filename or parameter file,
update the command accordingly.

### What happens when you run it?

1.  Azure CLI submits the template and parameter values.
2.  Azure validates the deployment request.
3.  The deployment may first report an accepted state.
4.  Azure Resource Manager processes the deployment.
5.  Azure creates or updates the resources described in the template.
6.  The deployment reports a final provisioning state.

A successful deployment should report a successful provisioning state.
If it fails, inspect the deployment operations and error message rather
than repeatedly submitting the same template.

### 7.5 Verify the resources

``` powershell
az resource list --resource-group $RG_NAME --output table
```

Then open Azure Portal → Resource groups → your Resource Group. Confirm
that the Foundry resource and project-related resources appear.

Open the Foundry resource/project and verify that the expected model
deployment is present. The exact portal labels can change as the Foundry
experience evolves.

------------------------------------------------------------------------

## 12. Step 8 --- Read deployment outputs

The transcript retrieves the model deployment name and endpoint after
deployment.

Bicep outputs are values returned by a deployment. They are useful for
passing resource details to the next stage without manually copying them
from the portal.

First, inspect the deployment:

``` powershell
az deployment group show `
  --resource-group $RG_NAME `
  --name "foundry-lab-deployment" `
  --query properties.outputs `
  --output json
```

If you want to inspect one output, use the exact output key declared in
your Bicep file. For example:

``` powershell
az deployment group show `
  --resource-group $RG_NAME `
  --name "foundry-lab-deployment" `
  --query "properties.outputs.modelDeploymentName.value" `
  --output tsv
```

The example key `modelDeploymentName` is illustrative. Replace it with
the actual output key in your template.

You need to identify at least:

-   the model endpoint appropriate for the SDK/API used;
-   the model **deployment name**.

### Model name versus deployment name

These terms are easy to confuse:

-   **Model identifier:** identifies the model family/version selected
    from the catalog.
-   **Deployment name:** the name assigned to your deployed model in
    your Foundry resource.
-   **Endpoint:** the URL your application sends requests to.

For the Azure OpenAI-compatible chat-completions pattern shown later,
the `model` argument is normally the **deployment name**, not
necessarily the catalog model identifier.

------------------------------------------------------------------------

## 13. Step 9 --- Configure the Python application

The transcript uses a YAML configuration file to keep the system prompt
outside the Python code.

Create `app/config.yaml`:

``` yaml
system_prompt: |
  You are a helpful large language model.
  Respond to user queries based on the information provided.
  Keep your response to a maximum of 100 words.
```

### Why use YAML?

YAML is a human-readable configuration format. It allows you to change
instructions without editing the Python program.

### What does `|` mean in YAML?

The pipe character after `system_prompt:` tells YAML that the value is a
multi-line string. The indentation is important: the prompt lines must
be indented under `system_prompt`.

### Example Python imports and configuration loading

The following is a teaching example of the client-side pattern described
in the transcript. Adjust endpoint, API version, and client construction
to match the endpoint/API mode exposed by your Foundry deployment.

``` python
import os
import yaml

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

# Read the YAML configuration file.
with open("app/config.yaml", "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

# Read values supplied through environment variables.
endpoint = os.environ["AZURE_OPENAI_ENDPOINT"]
deployment_name = os.environ["AZURE_OPENAI_DEPLOYMENT"]

# Obtain an Azure identity and token provider.
credential = DefaultAzureCredential()
token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

# Create the client that sends requests to the Azure endpoint.
client = AzureOpenAI(
    azure_endpoint=endpoint,
    azure_ad_token_provider=token_provider,
    api_version=os.environ["AZURE_OPENAI_API_VERSION"]
)

system_prompt = config["system_prompt"]
```

### Explain every important term

  -----------------------------------------------------------------------
  Term                                Layman's explanation
  ----------------------------------- -----------------------------------
  `import`                            Makes functionality from another
                                      Python package available to this
                                      file.

  `os`                                Python module used here to read
                                      environment variables.

  `yaml.safe_load()`                  Reads YAML configuration and
                                      converts it into Python data.

  `open()`                            Opens the configuration file.

  `with`                              Ensures the file is closed properly
                                      after the block finishes.

  `encoding="utf-8"`                  Specifies how text is read from the
                                      file.

  `os.environ[...]`                   Reads a required environment
                                      variable. It raises an error if the
                                      variable is missing.

  `DefaultAzureCredential()`          Tries supported Azure identity
                                      sources in a default credential
                                      chain.

  `get_bearer_token_provider()`       Supplies access tokens for requests
                                      that use Microsoft Entra ID
                                      authentication.

  `AzureOpenAI(...)`                  Creates an SDK client configured
                                      for an Azure OpenAI-compatible
                                      endpoint.

  `system_prompt`                     The instruction that establishes
                                      the assistant's behavior for this
                                      conversation.
  -----------------------------------------------------------------------

**Authentication note:** `DefaultAzureCredential` does not grant
permissions by itself. The identity it discovers must have the required
data-plane permission for the deployed model. For local development,
Azure CLI sign-in may be one credential source. For an Azure-hosted
application, a managed identity may be used after it is enabled and
granted the required role.

**Endpoint/API note:** Foundry has multiple endpoint and API
experiences. The code above is specifically the Azure OpenAI-compatible
chat-completions pattern. Use the SDK/client and API version documented
for the endpoint shown by your deployed resource. Do not assume that
every Foundry endpoint accepts this exact client configuration.

### Environment variables

The transcript uses VS Code's `launch.json` to pass Bicep outputs to the
Python debugger. You can also set them in your terminal for a simple
test.

PowerShell example:

``` powershell
$env:AZURE_OPENAI_ENDPOINT = "<YOUR_ENDPOINT>"
$env:AZURE_OPENAI_DEPLOYMENT = "<YOUR_DEPLOYMENT_NAME>"
$env:AZURE_OPENAI_API_VERSION = "<SUPPORTED_API_VERSION>"
```

Replace each placeholder with the actual value for your resource and
SDK/API. Do not commit real secrets or tokens to Git.

------------------------------------------------------------------------

## 14. Step 10 --- Build the conversation history

This is the central learning point in client-side orchestration.

A chat request is not just a single text string in this pattern. It
contains a list of messages, each with a role and content.

Example:

``` python
conversation_history = [
    {
        "role": "system",
        "content": system_prompt
    }
]
```

### What is a list of dictionaries?

A Python list stores multiple items. Each dictionary stores related
key/value pairs.

In this example:

-   `role` identifies who is speaking;
-   `content` contains the message text.

### The three roles used in this lab

  -----------------------------------------------------------------------
  Role                    Meaning                 Example
  ----------------------- ----------------------- -----------------------
  `system`                Instructions for how    "Keep answers under 100
                          the assistant should    words."
                          behave.                 

  `user`                  The message typed by    "How many wheels does a
                          the person using the    car have?"
                          program.                

  `assistant`             The response returned   "Most passenger cars
                          by the model.           have four wheels."
  -----------------------------------------------------------------------

The system message is added once at the beginning. Each user message and
assistant response is then added to the list.

------------------------------------------------------------------------

## 15. Step 11 --- Send a message and keep the conversation going

The following is a complete, compact teaching example that follows the
transcript's client-side flow. It uses the Azure OpenAI-compatible
chat-completions interface.

Save as `app/main.py`:

``` python
import os
import yaml

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI


# 1. Load the system prompt from the YAML configuration file.
with open("app/config.yaml", "r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

system_prompt = config["system_prompt"]


# 2. Read the endpoint and deployment settings.
endpoint = os.environ["AZURE_OPENAI_ENDPOINT"]
deployment_name = os.environ["AZURE_OPENAI_DEPLOYMENT"]
api_version = os.environ["AZURE_OPENAI_API_VERSION"]


# 3. Authenticate with Microsoft Entra ID.
credential = DefaultAzureCredential()
token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)


# 4. Create the Azure OpenAI-compatible client.
client = AzureOpenAI(
    azure_endpoint=endpoint,
    azure_ad_token_provider=token_provider,
    api_version=api_version
)


# 5. Start conversation history with the system instruction.
conversation_history = [
    {
        "role": "system",
        "content": system_prompt
    }
]


# 6. Keep asking for messages until the user types exit or quit.
while True:
    user_message = input("\nYou: ").strip()

    if user_message.lower() in ["exit", "quit"]:
        print("Conversation ended.")
        break

    if not user_message:
        print("Please enter a message.")
        continue

    # 7. Add the new user message to the history.
    conversation_history.append(
        {
            "role": "user",
            "content": user_message
        }
    )

    # 8. Send the full conversation history to the model.
    response = client.chat.completions.create(
        model=deployment_name,
        messages=conversation_history
    )

    # 9. Extract the assistant's text from the response object.
    assistant_reply = response.choices[0].message.content

    # 10. Display the reply.
    print(f"\nAssistant: {assistant_reply}")

    # 11. Add the assistant reply to the history.
    conversation_history.append(
        {
            "role": "assistant",
            "content": assistant_reply
        }
    )

    # 12. Display token usage when it is available.
    if response.usage:
        print(
            "Tokens - "
            f"input: {response.usage.prompt_tokens}, "
            f"output: {response.usage.completion_tokens}, "
            f"total: {response.usage.total_tokens}"
        )
```

### Read the program in execution order

1.  Import the required packages.
2.  Read `config.yaml`.
3.  Get the endpoint, deployment name, and API version from environment
    variables.
4.  Create an Azure credential and token provider.
5.  Create the SDK client.
6.  Create a conversation-history list and add the system message.
7.  Ask the user to type a message.
8.  If the message is `exit` or `quit`, stop the loop.
9.  Otherwise, append the user message to the history.
10. Send the entire history to the model.
11. Extract the assistant's text from the response.
12. Print the answer.
13. Append the assistant answer to the history.
14. Return to the beginning of the loop.

### Understand the most important API call

``` python
response = client.chat.completions.create(
    model=deployment_name,
    messages=conversation_history
)
```

  -----------------------------------------------------------------------
  Part                                Explanation
  ----------------------------------- -----------------------------------
  `client`                            The configured connection to the
                                      Azure-hosted model endpoint.

  `.chat`                             Selects the chat API.

  `.completions`                      Selects the chat-completions
                                      operation.

  `.create()`                         Sends a request to generate a
                                      response.

  `model=deployment_name`             Identifies the model deployment to
                                      use.

  `messages=conversation_history`     Sends the system instruction and
                                      all messages retained so far.

  `response`                          Holds the structured response
                                      returned by the service.
  -----------------------------------------------------------------------

### Why do we use `response.choices[0].message.content`?

The SDK returns a response object containing more than the answer text.
It can include choices, finish information, usage, and other metadata.

-   `choices` is the collection of generated choices.
-   `[0]` selects the first choice.
-   `.message` accesses the message in that choice.
-   `.content` extracts its text content.

The result is the assistant's answer as text. Depending on the model and
API mode, content can sometimes be absent or structured differently, so
production code should handle that possibility.

### Why append the assistant's reply?

Suppose you ask:

``` text
You: How many wheels does a car have?
Assistant: Most passenger cars have four wheels.

You: What was my previous question?
Assistant: You asked how many wheels a car has.
```

The second answer is possible because the Python program sends the
earlier user message and assistant response again.

If you only sent the newest user message, the model would not
automatically know the earlier turns from this program.

------------------------------------------------------------------------

## 16. Step 12 --- Understand the conversation history visually

After the first question, the list looks conceptually like this:

``` python
[
    {"role": "system", "content": "You are a helpful assistant..."},
    {"role": "user", "content": "How many wheels does a car have?"},
    {"role": "assistant", "content": "Most passenger cars have four wheels."}
]
```

After a second question and answer:

``` python
[
    {"role": "system", "content": "You are a helpful assistant..."},
    {"role": "user", "content": "How many wheels does a car have?"},
    {"role": "assistant", "content": "Most passenger cars have four wheels."},
    {"role": "user", "content": "What was my previous question?"},
    {"role": "assistant", "content": "You asked how many wheels a car has."}
]
```

### What happens when you type `quit`?

The `break` statement exits the `while` loop. When the Python process
ends, the in-memory `conversation_history` variable is lost.

This sample does not save history to a database or file. It does not
provide durable memory across program runs.

### Is this the same as the model remembering everything?

No. In this example, the Python application sends the previous messages
again on each request. The model can answer using the context included
in the current request. The sample does not create permanent memory
inside the model.

------------------------------------------------------------------------

## 17. Step 13 --- Run the Python program

Make sure:

-   the virtual environment is active;
-   the packages are installed;
-   Azure CLI is signed in;
-   the environment variables contain the correct endpoint, deployment
    name, and API version;
-   the identity has permission to invoke the model.

Run:

``` powershell
python .\app\main.py
```

Example interaction:

``` text
You: How many wheels does a car have?

Assistant: Most passenger cars have four wheels.

You: What was my previous question?

Assistant: You asked how many wheels a car has.

You: quit

Conversation ended.
```

The exact answer depends on the model. The sample conversation is
illustrative.

------------------------------------------------------------------------

## 18. Step 14 --- Debug in VS Code (optional)

The transcript uses a VS Code `launch.json` file to run the Python
program with the debugger.

A debugger lets you pause execution and inspect variables. This is
especially useful for understanding:

-   the loaded system prompt;
-   the `conversation_history` list;
-   the user message;
-   the deployment name;
-   the response object;
-   the extracted assistant reply.

General steps:

1.  Open the **Run and Debug** view.
2.  Select the Python launch configuration supplied with the lab.
3.  Confirm that it points to the Python interpreter inside your virtual
    environment.
4.  Confirm that its environment variables contain the correct endpoint
    and deployment name.
5.  Add a breakpoint after the user input is read.
6.  Start debugging.
7.  Enter a question in the terminal.
8.  Inspect `conversation_history` before and after the user message is
    appended.
9.  Step over the model request and inspect `response`.
10. Inspect `assistant_reply`.

### What is a breakpoint?

A breakpoint tells the debugger to pause at a chosen line. It allows you
to inspect the values at that exact point in the program.

### Note about `launch.json`

The transcript's debugger configuration is specific to VS Code. If you
use another editor, you can still run the program from the terminal. Do
not copy a `launch.json` configuration without checking its interpreter
path and environment variable names.

------------------------------------------------------------------------

## 19. Step 15 --- Understand token usage

The transcript inspects token usage returned with the model response.

-   **Input/prompt tokens:** tokens used by the messages sent to the
    model.
-   **Output/completion tokens:** tokens generated in the response.
-   **Total tokens:** input plus output tokens for that request.

In the SDK example:

``` python
response.usage.prompt_tokens
response.usage.completion_tokens
response.usage.total_tokens
```

Token usage matters because model pricing is commonly based on input and
output token quantities. Exact pricing depends on the model, deployment
type, region, and current pricing terms.

### Why can input tokens increase during a conversation?

This example resends the entire conversation history with every new
request. As the conversation grows, the request contains more messages
and can use more input tokens.

For a long-running application, consider context-window limits, history
trimming/summarization, storage, and cost.

------------------------------------------------------------------------

## 20. Step 16 --- Clean up Azure resources

Azure resources can incur charges while they exist or are being used.
Before deleting anything, confirm that the Resource Group contains only
resources you intend to remove.

### Delete the Resource Group

``` powershell
az group delete `
  --name $RG_NAME `
  --yes `
  --no-wait
```

-   `--yes` skips the interactive confirmation.
-   `--no-wait` returns without waiting for the deletion operation to
    finish.

Check whether the Resource Group still exists:

``` powershell
az group exists --name $RG_NAME
```

A result of `false` indicates that the Resource Group no longer exists.

### Soft delete and purge

The transcript demonstrates that deleting the Resource Group may not
permanently remove every Foundry-related resource. Some Azure resource
types support soft delete, where a deleted resource is retained for a
recovery period.

Important points:

-   Soft-deleted resources may appear in a deleted-resource listing.
-   Purge is a separate operation for resource types that support it.
-   Purge is destructive and may be irreversible.
-   The exact list and purge commands depend on the resource provider,
    resource type, region, and current CLI support.
-   Do not purge a resource unless you have confirmed its name, type,
    region, and that it is safe to permanently remove.

For Cognitive Services resources, inspect the current CLI command help
before running a purge:

``` powershell
az cognitiveservices account list-deleted --help
az cognitiveservices account purge --help
```

Use the documented arguments for the exact deleted resource. Do not
assume that every Foundry resource is represented by the same
deleted-resource command.

### Delete the local virtual environment

First deactivate it:

``` powershell
deactivate
```

Then remove the `.venv` directory.

PowerShell:

``` powershell
Remove-Item -Recurse -Force .venv
```

Linux/macOS:

``` bash
rm -rf .venv
```

Only remove the environment folder for this lab. Do not run a broad
delete command from a directory you have not checked.

------------------------------------------------------------------------

## 21. Troubleshooting guide

  ----------------------------------------------------------------------------------------------
  Problem                 Likely cause            What to check
  ----------------------- ----------------------- ----------------------------------------------
  `python` or `py` is not Python is not installed Install Python, reopen the terminal, run
  recognized              or PATH is not          `python --version`.
                          refreshed.              

  Virtual environment     Wrong shell command or  Use the activation command for your shell.
  activation fails        PowerShell execution    
                          policy.                 

  VS Code uses base       Wrong interpreter is    Use **Python: Select Interpreter** and choose
  Python                  selected.               `.venv`.

  `ModuleNotFoundError`   Package installed into  Activate `.venv`, then run
                          a different Python      `python -m pip install -r requirements.txt`.
                          environment.            

  `az` is not recognized  Azure CLI is not        Install Azure CLI and reopen VS Code.
                          installed or PATH is    
                          stale.                  

  `az login` succeeds but Wrong subscription or   Run `az account show`; check resource creation
  deployment fails        insufficient Azure      permissions and provider registration if
                          permissions.            required.

  Bicep command is        Bicep CLI is missing or Run `az bicep install`, `az bicep upgrade`,
  unavailable             Azure CLI is outdated.  and `az bicep version`.

  Resource name already   Name or prefix is not   Change the template parameter used to generate
  exists                  unique.                 the resource name.

  Deployment is rejected  Invalid template,       Inspect the full Azure deployment error and
                          unsupported API         validate the template.
                          version/property,       
                          policy restriction,     
                          quota, or unavailable   
                          model/region.           

  Model deployment fails  Model/region            Check the model catalog, subscription quota,
                          availability, quota,    and current regional availability.
                          capacity, or access     
                          limitation.             

  Endpoint or deployment  Environment variable    Print/check the variable names and compare
  variable is missing     name or debugger        them with the Bicep outputs.
                          configuration is        
                          incorrect.              

  Authentication error in No usable credential    Run `az login`, verify tenant/subscription,
  Python                  found or identity lacks and check the identity's model-invocation
                          permission.             role.

  HTTP 401                Token is missing,       Check the credential chain, token scope, and
                          invalid, expired, or    endpoint/API authentication method.
                          for the wrong audience. 

  HTTP 403                Identity is             Check data-plane role assignment, resource
                          authenticated but not   access controls, and networking restrictions.
                          authorized, or          
                          network/policy          
                          restrictions apply.     

  HTTP 404                Incorrect endpoint,     Compare values with the resource's endpoint
                          deployment name, or API and deployment details.
                          route.                  

  HTTP 429                Rate limit or           Check model quota, deployment capacity,
                          quota/capacity limit    request rate, and retry guidance.
                          reached.                

  Chat response has no    Response content may be Inspect the full response object and adapt
  text                    absent or use a         extraction to the selected model/API.
                          different response      
                          shape.                  

  Follow-up question does Earlier messages were   Inspect `conversation_history` before the API
  not use prior context   not appended or full    call.
                          history was not sent.   
  ----------------------------------------------------------------------------------------------

### Useful diagnostic commands

``` powershell
# Current Azure account and subscription
az account show --output json

# Available subscriptions
az account list --output table

# Check the Resource Group
az group show --name $RG_NAME --output table

# List resources in the Resource Group
az resource list --resource-group $RG_NAME --output table

# Check Python interpreter
python -c "import sys; print(sys.executable)"

# Check installed packages
python -m pip list
```

------------------------------------------------------------------------

## 22. Security and good practices

1.  **Do not hard-code credentials.** Do not place API keys, passwords,
    or access tokens in Python source files or Git.
2.  **Use the right identity.** Local development and Azure-hosted
    workloads may use different credential sources.
3.  **Grant least privilege.** Give the identity only the permissions
    required to invoke the model and access required resources.
4.  **Protect deployment outputs.** Endpoints are configuration, but do
    not assume every output is safe to publish. Treat credentials and
    secrets as sensitive.
5.  **Use environment-specific parameters.** Keep development, test, and
    production configuration separate.
6.  **Review before deleting.** Resource Group deletion removes every
    resource inside that group.
7.  **Monitor token usage.** Re-sending the full conversation history
    increases input tokens as the conversation grows.
8.  **Pin package versions for repeatable projects.** Once the lab
    works, consider recording tested dependency versions in your
    requirements file.
9.  **Validate IaC changes.** Review template changes and validate
    before deploying to important environments.

------------------------------------------------------------------------

## 23. Lab checklist

### Local setup

-   [ ] VS Code installed and project folder opened.
-   [ ] Python installed.
-   [ ] Virtual environment created and activated.
-   [ ] Correct virtual environment selected in VS Code.
-   [ ] `requirements.txt` dependencies installed.
-   [ ] Azure CLI installed.
-   [ ] Azure CLI sign-in completed.
-   [ ] Correct Azure subscription selected.
-   [ ] Bicep installed/upgraded.

### Azure deployment

-   [ ] Resource Group created in a supported region.
-   [ ] Unique prefix/resource naming selected.
-   [ ] Supplied Bicep template reviewed.
-   [ ] Template compiled/validated.
-   [ ] Foundry resource and project deployed.
-   [ ] Model deployment succeeded.
-   [ ] Endpoint and deployment name retrieved from outputs.

### Python execution

-   [ ] YAML system prompt loaded.
-   [ ] Environment variables configured.
-   [ ] Python identity authentication works.
-   [ ] Identity has permission to invoke the model.
-   [ ] Model request succeeds.
-   [ ] Assistant response extracted and displayed.
-   [ ] Follow-up question uses earlier conversation history.
-   [ ] `exit` or `quit` ends the loop.

### Cleanup

-   [ ] Resource Group deletion initiated.
-   [ ] Deletion status checked.
-   [ ] Soft-deleted resources reviewed if applicable.
-   [ ] Purge performed only if required and safe.
-   [ ] Local virtual environment removed if no longer needed.

------------------------------------------------------------------------

## 24. Revision questions and answers

### Q1. Why create a virtual environment for every lab?

To isolate package versions and dependencies. It prevents one project's
package changes from unexpectedly affecting another project.

### Q2. What does `pip install -r requirements.txt` do?

It reads the package names in `requirements.txt` and installs them into
the currently active Python environment.

### Q3. Why do we install Azure CLI?

It lets us authenticate to Azure and manage Azure resources from the
terminal.

### Q4. What is Bicep?

Bicep is a declarative language for defining Azure infrastructure. It is
compiled to an ARM template for deployment.

### Q5. What is a Resource Group?

A logical container for related Azure resources. It helps organize,
manage, and delete a group of resources together.

### Q6. What does `az deployment group create` do?

It submits a template deployment at Resource Group scope. Azure Resource
Manager processes the template and creates or updates the resources
described in it.

### Q7. What are Bicep outputs?

Values returned after a deployment, such as an endpoint or deployment
name. Applications and scripts can use them as configuration inputs.

### Q8. What is client-side orchestration?

The client application controls the interaction with the model,
including messages, conversation history, and request execution.

### Q9. What is server-side orchestration?

The application uses a hosted agent or orchestration service to handle
more of the workflow on the service side.

### Q10. Why do we need `DefaultAzureCredential`?

It provides a common way to obtain an Azure identity token from
supported credential sources, avoiding the need to hard-code an access
token.

### Q11. Does `DefaultAzureCredential` automatically give permission to call the model?

No. It obtains credentials. The identity still needs the appropriate
authorization to invoke the model.

### Q12. What is a system prompt?

An instruction that sets the assistant's behavior and context for the
conversation.

### Q13. Why do we store conversation history in a list?

So the program can send earlier user messages and assistant replies
along with the new message. This gives the model the context needed for
follow-up questions.

### Q14. Why do we append the assistant response?

So the next request includes both sides of the previous exchange, not
just the user's messages.

### Q15. What happens to the history when the program exits?

In this sample, the history exists only in memory. When the Python
process ends, it is lost.

### Q16. Is the deployment name always the same as the model catalog name?

No. The deployment name is the name assigned to the deployed model. The
SDK request commonly uses that deployment name in the `model` field for
the Azure OpenAI-compatible API.

### Q17. Why do token counts matter?

They help explain usage and cost. The full conversation is sent on each
turn in this sample, so input-token usage can grow as the history grows.

### Q18. Why delete the Resource Group?

To remove the lab resources and reduce the risk of ongoing Azure
charges. Confirm the group contains only resources you intend to delete.

### Q19. Does deleting a Resource Group always permanently erase every related resource?

Not necessarily. Some resource types support soft delete and may require
a separate purge operation for permanent removal.

### Q20. Does this lab create a production-ready chatbot?

No. It is a learning foundation. It does not include persistent
conversation storage, a web interface, application hosting,
comprehensive error handling, monitoring, or production security
controls.

------------------------------------------------------------------------

## 25. What to learn next

After this lab, useful next steps are:

1.  Move the Python code into a FastAPI application.
2.  Store conversation history in a database instead of keeping it only
    in memory.
3.  Add error handling for authentication, quota, network, and
    model-response failures.
4.  Add logging and usage monitoring without logging sensitive prompts
    or secrets.
5.  Explore Foundry-hosted agents and server-side orchestration.
6.  Compare the responsibilities of a direct model call and a hosted
    agent.
7.  Package the application with Docker and deploy it to an Azure
    hosting service.

## Final takeaway

This lab connects three important skills:

-   **Python environment management** prepares a clean development
    workspace.
-   **Bicep and Azure CLI** create the Foundry infrastructure
    repeatably.
-   **Python client-side orchestration** authenticates to the endpoint,
    sends messages to the deployed model, and maintains conversation
    history for the lifetime of the running program.

The most important concept to remember is that the Python program in
this lab manages the conversation history itself. It sends the system
instruction, previous user messages, previous assistant replies, and the
latest user message to the model on every turn. That is the foundation
for understanding more advanced orchestration patterns.
