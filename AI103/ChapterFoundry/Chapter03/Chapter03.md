# Unit 3 --- Microsoft Foundry Portal Lab: Create Foundry, Deploy a Model, Test It and Compare Models

> **Audience:** Beginners learning Azure and Microsoft Foundry\
> **Lab style:** Azure Portal / Microsoft Foundry portal, step by step\
> **Goal:** Create a Foundry resource and project, explore the portal,
> deploy a language model, test system instructions in the playground,
> inspect code samples, understand quota, and compare models.

------------------------------------------------------------------------

## 1. Lab purpose

In the earlier theory units, we learned what an AI agent is and how
Microsoft Foundry helps us build and manage AI solutions.

Now we will use the Azure Portal and Microsoft Foundry portal to perform
the first practical setup.

By completing this lab, you will understand:

-   Where Microsoft Foundry is located in Azure.
-   How to create a resource group.
-   How to create a Foundry resource and project.
-   How to open the Foundry portal.
-   Where to find project endpoints and authentication information.
-   How to explore the model catalog.
-   How to deploy a model.
-   How to use the playground to test a model and system instructions.
-   How to view generated Python code.
-   What model quota means and how to request it.
-   How to compare models by output, speed, cost, and benchmark
    information.

**What we are not building yet:** This lab deploys and tests a model. It
does not build a complete production agent with tools, memory, identity,
and application code. Those are separate learning steps.

------------------------------------------------------------------------

## 2. Before starting

### Requirements

You need:

1.  An Azure account.
2.  An active Azure subscription, such as Pay-As-You-Go or a trial
    subscription.
3.  Permission to create resources in the selected subscription and
    resource group.
4.  Access to Microsoft Foundry in your selected region.
5.  Sufficient model quota for the model and deployment type you want to
    use.

### Important cost warning

The lecture says that creating the Foundry resource itself was not
charged in the demonstrated setup. Do not treat this as a universal
guarantee that every related resource or configuration is free.

Costs may arise from:

-   Model input and output token usage.
-   Provisioned or reserved throughput, where selected.
-   Related Azure resources that are created.
-   Storage, networking, monitoring, or other dependent services.
-   Repeated testing and application traffic.

Before deploying, review the current pricing and the selected deployment
type. After the lab, remove deployments and resources that you no longer
need.

### Region choice

Choose a region supported by the Foundry resource, model, and deployment
type. The closest region is not always the best choice if the model is
unavailable there or quota is insufficient.

For this lab, record the region you choose. The lecture demonstration
uses Australia East; your available regions may differ.

------------------------------------------------------------------------

## 3. Step 1 --- Open Microsoft Foundry in Azure Portal

### Purpose

We first locate the Foundry resource creation experience. Azure Portal
is where we create and manage the underlying Azure resources.

### Procedure

1.  Open the Azure Portal: https://portal.azure.com/
2.  Sign in with your Azure account.
3.  In the Azure Portal search bar, search for **Microsoft Foundry**.
4.  Open the Microsoft Foundry service result.
5.  Select the option to create a new resource.

### What should you see?

You should reach a resource creation page where you can choose
subscription, resource group, resource name, and region, along with any
other required settings.

### Why do we start in Azure Portal?

Azure Portal manages Azure resources. The Foundry portal is where you
work with projects, models, agents, and related AI development features
after the resource is provisioned.

------------------------------------------------------------------------

## 4. Step 2 --- Create a resource group

### Purpose

An Azure resource group is a logical container for related Azure
resources.

For a learning lab, using a dedicated resource group makes it easier to:

-   Find all resources created for the lab.
-   Review their configuration.
-   Monitor costs.
-   Delete the lab resources together when finished.

### Procedure

1.  On the resource creation page, find **Resource group**.
2.  Select **Create new**.
3.  Enter a name, for example:

``` text
rg-foundry-learning
```

4.  Confirm the name.
5.  Continue to the next field.

### Naming recommendation

Use a clear naming convention. For example:

``` text
rg-<workload>-<environment>
```

Example:

``` text
rg-foundry-learning-dev
```

### Verify

The resource group name should appear as the selected resource group on
the creation page.

------------------------------------------------------------------------

## 5. Step 3 --- Configure the Foundry resource

### Purpose

The Foundry resource is the Azure resource that provides the entry point
for the Foundry environment selected in this lab.

### Procedure

1.  Enter a globally valid resource name if the form requires it.
2.  Use a name such as:

``` text
foundry-learning-dev
```

3.  Select a supported region.
4.  Review the remaining required fields.
5.  Do not change networking or advanced settings unless the lab
    specifically requires them.
6.  Continue to the project configuration section if the creation wizard
    presents it.

### Region selection --- why does it matter?

Region can affect:

-   Model availability.
-   Deployment type availability.
-   Quota.
-   Latency for your users.
-   Data residency and organizational requirements.
-   Pricing and capacity.

Do not select a region solely because it is geographically close.
Confirm that the model you plan to use is supported there.

------------------------------------------------------------------------

## 6. Step 4 --- Configure the initial project

### Purpose

A project is the workspace where you organize work for an AI solution.

The lecture's creation flow offers a default project name. You can use
that default for a first lab or provide a clear name such as:

``` text
project-foundry-learning
```

### Procedure

1.  Review the project name offered by the creation wizard.
2.  Keep the default or enter a meaningful project name if editable.
3.  Review the required configuration.
4.  Leave optional settings unchanged for this introductory lab unless
    you have a specific requirement.
5.  Continue to **Review + create**.

### Remember

The resource and project are related but are not interchangeable
concepts. The resource provides the Azure/Foundry environment; the
project is the workspace for the AI solution.

------------------------------------------------------------------------

## 7. Step 5 --- Review and create

### Purpose

The review page allows you to validate the configuration before Azure
starts deployment.

### Procedure

1.  Select **Review + create**.
2.  Wait for Azure validation to complete.
3.  Review the subscription, resource group, resource name, region, and
    project settings.
4.  If validation fails, read the error and correct the indicated field.
5.  When validation succeeds, select **Create**.
6.  Wait for the deployment to finish.

### What happens behind the scenes?

Azure provisions the required resource configuration. The deployment may
also create supporting resources or project-related objects depending on
the selected experience.

The lecture notes that the Foundry resource is technically associated
with the Cognitive Services resource family. For infrastructure-as-code
work, inspect the actual resource types and API versions used by the
current deployment experience.

### Verify

You should see a deployment-success notification or a deployment status
showing that the resource creation completed.

Do not proceed until the resource deployment has completed successfully.

------------------------------------------------------------------------

## 8. Step 6 --- Open the Foundry portal

### Purpose

The Azure Portal is used to provision the resource. The Foundry portal
is where you work with AI projects, models, and agents.

### Method A --- From the deployment result

1.  Open the successful deployment result.
2.  Select **Go to resource** if available.
3.  On the resource overview page, locate the option to open Microsoft
    Foundry.
4.  Select **Go to Foundry portal**.

### Method B --- From the resource group

1.  Return to Azure Portal.
2.  Search for **Resource groups**.
3.  Open the resource group created in Step 2.
4.  Review the resources inside it.
5.  Open the Foundry resource or project entry.
6.  Use the available link to open the Foundry portal.

Portal labels can change. If a button has a different name, use the
resource overview page and current Microsoft documentation to locate the
portal link.

### If the project does not appear

The lecture mentions that project connection or initialization may
occasionally take time.

Try:

1.  Refresh the Foundry portal.
2.  Wait briefly for provisioning to finish.
3.  Close and reopen the Foundry portal.
4.  Confirm that the project was created successfully in Azure.

If it still does not appear, inspect deployment status and resource
configuration rather than repeatedly creating duplicate resources.

------------------------------------------------------------------------

## 9. Step 7 --- Explore the project overview

### Purpose

Before deploying a model, understand where the project exposes the
information needed by developers.

Explore the project home or overview page.

Look for:

-   Project name.
-   Project endpoint.
-   Model or OpenAI-compatible endpoint, if provided for the selected
    experience.
-   Authentication options.
-   Model deployment and discovery options.
-   Build, deploy, or agent navigation.

### Endpoint --- what is it?

An endpoint is a URL that application code uses to reach a service.

For example, your Python application needs to know the service address
before it can send a model request.

### API key --- what is it?

An API key is a secret used to authenticate to an endpoint when key
authentication is supported.

**Security rule:** Do not paste an API key into a public document,
GitHub repository, screenshot, or shared teaching notes. If you reveal a
key accidentally, rotate it.

### Record these values securely

For your own lab notes, record:

-   Foundry resource name.
-   Project name.
-   Region.
-   The endpoint type required by your selected SDK/API.
-   The authentication method supported by your deployment.

Do not put actual secrets into the README or source code.

------------------------------------------------------------------------

## 10. Step 8 --- Open Build and Deployments

### Purpose

We now move from creating the environment to deploying a model that the
application can use.

### Procedure

1.  In the Foundry portal, open the **Build** area if shown.
2.  Locate **Deployments**.
3.  Open the deployments page.
4.  Review the list of deployed models.

### Expected result

For a new project, the deployment list may be empty.

That is normal. We have created the Foundry environment, but we have not
yet deployed a model.

------------------------------------------------------------------------

## 11. Step 9 --- Open the model catalog

### Purpose

The model catalog helps you discover available models from Microsoft and
supported third-party providers.

Different models can have different:

-   Capabilities.
-   Context windows.
-   Input and output token pricing.
-   Latency.
-   Throughput.
-   Safety and evaluation results.
-   Availability by region and deployment type.

### Procedure

1.  From Deployments, select **Deploy**.
2.  Select the option to deploy a base model, if presented.
3.  Browse the model catalog.
4.  Use the search or filters to find a model family.
5.  Search for a model such as GPT-5 mini if it is available in your
    environment.
6.  Open the model details before deploying it.

### What should you inspect?

The lesson highlights:

-   Model provider.
-   Model name.
-   Model version.
-   Deployment type.
-   Context window.
-   Token limits.
-   Input pricing.
-   Output pricing.
-   Availability.

### Why inspect these values?

A model with a larger context window may be useful for long documents,
but it may cost more. A smaller model may be faster and cheaper for
simple tasks.

Do not select a model based on its name alone. Match the model to your
workload.

------------------------------------------------------------------------

## 12. Step 10 --- Understand model pricing

### Purpose

Before deploying a model, understand how usage can create costs.

Many model offerings charge based on token usage, but the exact pricing
model depends on the deployment type.

### Input tokens

Input tokens are the content sent to the model, such as:

-   System instructions.
-   User prompt.
-   Conversation history.
-   Retrieved documents.
-   Tool results supplied back to the model.

### Output tokens

Output tokens are the content generated by the model.

### Example calculation

Suppose a hypothetical model costs:

-   \$0.25 per one million input tokens.
-   \$2.00 per one million output tokens.

If your application uses 100,000 input tokens and 20,000 output tokens:

Input cost:

\[ `\frac{100,000}{1,000,000}`{=tex} `\times 0.25`{=tex} = \$0.025 \]

Output cost:

\[ `\frac{20,000}{1,000,000}`{=tex} `\times 2.00`{=tex} = \$0.04 \]

Total:

\[ 0.025 + 0.04 = \$0.065 \]

These numbers are only an example for teaching the calculation. Always
use the current pricing displayed for your selected model and
deployment.

### Why compare model cost?

If two models both solve your task adequately, a lower-cost model may be
more suitable for a high-volume application.

However, also evaluate response quality, speed, safety, and reliability.

------------------------------------------------------------------------

## 13. Step 11 --- Choose a deployment configuration

### Purpose

The deployment settings determine how the selected model is made
available and what capacity or limits apply.

The lesson demonstrates two broad options:

-   Default settings.
-   Custom settings.

### Procedure

1.  Select the model you want to deploy.
2.  Review the model version and provider.
3.  Select the deployment option.
4.  If using custom settings, inspect the available capacity and
    token-related limits.
5.  Review model version and upgrade options if available.
6.  Review guardrails or safety-related options.
7.  Review the estimated cost and deployment type.
8.  Select **Deploy**.

### Token limits and capacity

The lesson demonstrates a token-related limit that can be adjusted as a
usage control.

The exact setting shown depends on the model and deployment type. Do not
assume every deployment exposes the same token-per-minute control.

### Model version and upgrade policy

Some deployments expose model-version settings or upgrade policies.

The purpose is to control which model version the deployment uses and
how it responds to new versions or retirement events.

Review these settings carefully in production. A model-version change
can affect output behaviour, quality, latency, and cost.

### Verify

Wait for deployment to complete. The model should now appear in the
project's deployment list.

------------------------------------------------------------------------

## 14. Step 12 --- Open the model playground

### Purpose

The playground lets you test a deployed model without first writing an
application.

It is useful for:

-   Trying prompts.
-   Testing system instructions.
-   Comparing responses.
-   Exploring model behaviour.
-   Quickly checking whether the deployment works.

### Procedure

1.  Open the deployed model.
2.  Find the playground or chat testing experience.
3.  Locate the instructions or system message field.
4.  Enter a simple instruction, for example:

``` text
You are an AI assistant that helps users find information.
```

5.  Save or apply the instructions if required.
6.  Enter a user prompt in the chat area.
7.  Submit the prompt.
8.  Review the response.

### Why are system instructions important?

They guide how the model should behave.

For example, change the instruction to:

``` text
You are a customer support assistant.
Only answer questions about our products.
If the user asks about unrelated topics, politely explain that you can only help with product questions.
```

Now test two prompts.

**Prompt A:**

``` text
What is the weather in Brisbane?
```

Expected behaviour: The model should explain that the request is outside
its assigned product-support role.

**Prompt B:**

``` text
Tell me about the latest iPhone.
```

Expected behaviour: The model should attempt to answer within its
product-support role, subject to the information available to it.

### Important limitation

A model without a search or browsing tool cannot guarantee that it knows
the latest product information. System instructions define behaviour;
they do not automatically provide live data or external tools.

------------------------------------------------------------------------

## 15. Step 13 --- Inspect the Call Model code sample

### Purpose

The Foundry portal can provide a code sample that demonstrates how an
application can call the deployed model.

This helps connect the portal lab to the later Python code walkthrough.

### Procedure

1.  Open the deployed model or playground.
2.  Find **View code**, **Call model**, or the equivalent option.
3.  Select Python if a language selector is available.
4.  Inspect the generated example.
5.  Identify the following elements:
    -   Python imports.
    -   Endpoint.
    -   Model deployment name.
    -   Authentication method.
    -   Client initialization.
    -   Request method.
    -   Input prompt.
    -   Response handling.

### What does the code do?

A typical model-calling application follows this sequence:

``` text
Read endpoint and configuration
          |
          v
Create credential / authenticate
          |
          v
Create model client
          |
          v
Send user input
          |
          v
Receive model response
          |
          v
Display response
```

### SDK versus authentication

The lesson shows an Entra-based authentication example and a key-based
example.

These are different authentication approaches. The correct one depends
on the endpoint, SDK, and deployment configuration.

### Important

Do not assume that a code sample for one endpoint type works unchanged
with another endpoint type. Copy the current portal-generated sample for
the selected deployment and follow the matching SDK documentation.

------------------------------------------------------------------------

## 16. Step 14 --- Understand API-key authentication in the code sample

### Purpose

This step helps you recognize how key authentication differs from
identity-based authentication.

With key authentication, the application sends a secret key with its
request.

The key must be stored securely.

### Safer configuration pattern

Instead of writing a real key directly in Python:

``` python
# Do not do this:
api_key = "real-secret-value"
```

Use an environment variable:

``` python
import os

api_key = os.getenv("FOUNDRY_API_KEY")

if not api_key:
    raise ValueError("FOUNDRY_API_KEY is not configured")
```

For production, consider using managed identity or another supported
identity-based method. If a key is required, retrieve it securely, for
example from Azure Key Vault.

### Why does the portal show a key?

The portal exposes the authentication information needed by supported
client examples. It is a credential, not ordinary configuration text.
Treat it as a password.

------------------------------------------------------------------------

## 17. Step 15 --- Understand model quota

### Purpose

Quota controls how much capacity or usage is available for a model in a
particular scope, such as a subscription, region, model family, or
deployment type.

The lecture emphasizes quota because a model may be visible in the
catalog but a deployment or request may still fail if sufficient quota
is not available.

### What is quota?

For token-based model deployments, quota may be expressed as a
token-per-minute allocation or another capacity unit depending on the
deployment type.

Think of it as an allocated usage capacity.

### Symptoms of insufficient quota

You may see errors when:

-   Creating a deployment.
-   Sending requests to a deployment.
-   Sending requests too quickly.
-   Reaching the assigned throughput limit.

However, not every error is a quota error. Authentication failures,
invalid endpoints, unsupported regions, content limits, and service
availability can cause other errors.

### How to investigate

1.  Open the model deployment details.
2.  Review the deployment type and region.
3.  Inspect the quota or capacity information available.
4.  Check the exact error message.
5.  Determine whether the problem is quota, rate limiting,
    authentication, or another issue.
6.  If quota is insufficient, open the quota request workflow where
    available.

### Requesting quota

The lecture demonstrates a request form that asks for information such
as:

-   Contact name.
-   Email address.
-   Company or organization.
-   Location.
-   Azure subscription ID.
-   Model and deployment type.
-   Requested capacity.
-   Business or learning justification.

### How to find your subscription ID

1.  Return to Azure Portal.
2.  Search for **Subscriptions**.
3.  Open the relevant subscription.
4.  Copy its Subscription ID.
5.  Use it in the quota request form.

Treat subscription IDs as administrative identifiers. Do not publish
them unnecessarily.

### What should you request?

For a learning lab, request only the capacity you genuinely need.

The lecture recommends starting with a small request and increasing it
later if necessary. This is a sensible planning approach, but approval
and available capacity are determined by Microsoft and can vary.

### What happens after submitting?

The request may be approved quickly or may take longer. Timing is not
guaranteed.

Check the request status and the quota information in the portal.

------------------------------------------------------------------------

## 18. Step 16 --- Review token usage and evaluation

### Purpose

After testing a model, inspect usage information where the portal
provides it.

Look for:

-   Input tokens.
-   Output tokens.
-   Total token usage.
-   Evaluation results, if available.

### Why is this useful?

It helps you understand:

-   How much context your prompts consume.
-   How large the generated responses are.
-   How different models behave.
-   How usage may affect cost.

### Example

Two models receive the same question:

-   Model A produces 80 output tokens.
-   Model B produces 391 output tokens.

Model B may be more detailed, but it may also consume more output tokens
and take longer.

More tokens do not automatically mean a better answer. Evaluate
correctness, usefulness, latency, and cost.

------------------------------------------------------------------------

## 19. Step 17 --- Compare models side by side

### Purpose

The same task can produce different results across models. Side-by-side
comparison helps you choose a model based on evidence rather than
assumptions.

### Procedure

1.  Open the model comparison or playground comparison feature.
2.  Select the models you want to compare.
3.  Make sure the models are deployed if the portal requires deployments
    for comparison.
4.  Enter the same prompt for both models.
5.  Submit the prompt.
6.  Review both responses.
7.  Compare response quality, latency, and token usage where shown.

### Example prompt

``` text
Explain the difference between Azure Blob Storage and Azure Files
for a beginner. Give one real-world example of each.
```

Use exactly the same prompt for each model.

### What should you compare?

  Measure         What to look for
  --------------- -----------------------------------------------
  Accuracy        Is the answer correct?
  Relevance       Does it answer the question?
  Clarity         Is it easy to understand?
  Latency         How long did the response take?
  Output tokens   How much text did it generate?
  Cost            What would the usage cost?
  Safety          Does it follow the expected safety behaviour?

### Important

A single prompt is not enough to prove that one model is always better.
Test a representative set of tasks before choosing a model for
production.

------------------------------------------------------------------------

## 20. Step 18 --- Explore model leaderboards and trade-off charts

### Purpose

The lesson introduces model comparison pages that provide benchmark and
trade-off information.

Depending on current portal availability, these may include measures
such as:

-   Quality.
-   Safety.
-   Token throughput.
-   Cost.
-   Coding performance.
-   Reasoning.
-   General knowledge.
-   Grounded question answering.

### How to use the information

1.  Open the model comparison or leaderboard experience.
2.  Select a benchmark category.
3.  Review the models and their reported results.
4.  Open the detailed comparison if available.
5.  Inspect the trade-off chart.
6.  Compare quality against cost or speed.
7.  Shortlist candidate models.
8.  Test the shortlisted models against your own workload.

### Understand the trade-off

A model may be:

-   Very capable but expensive.
-   Cheap but less accurate for complex tasks.
-   Fast but limited in reasoning quality.
-   Strong at coding but not the best fit for another task.

### How should you choose?

Use this simple decision process:

``` text
Define your application requirement
             |
             v
Identify acceptable quality
             |
             v
Check available models
             |
             v
Compare cost and latency
             |
             v
Test with representative prompts
             |
             v
Select the model that meets requirements
```

### Do not blindly trust a leaderboard

Benchmarks are useful evidence, not a guarantee of performance for your
specific application. Model performance can vary with prompts, data,
language, tools, and workload.

------------------------------------------------------------------------

## 21. Step 19 --- Clean up after the lab

### Purpose

A lab should not leave unnecessary deployments and resources running.

### Cleanup checklist

1.  Stop using the playground.
2.  Review deployed models.
3.  Delete model deployments you no longer need, if appropriate.
4.  Review the resource group for other resources created during the
    lab.
5.  Review cost-management information.
6.  If you no longer need the entire environment, delete the dedicated
    lab resource group after confirming that it contains no resources
    you want to keep.

### Important

Deleting a deployment and deleting the Foundry resource are different
actions. Understand what each deletion removes before confirming it.

Do not delete a shared resource group or shared Foundry resource used by
other projects.

------------------------------------------------------------------------

## 22. Troubleshooting guide

  -----------------------------------------------------------------------
  Problem                 Possible reason         What to check
  ----------------------- ----------------------- -----------------------
  Foundry resource        Invalid name,           Deployment error
  creation fails          unsupported region,     details and Azure
                          permissions, or policy  policy

  Project does not appear Provisioning or portal  Refresh, wait, verify
                          initialization delay    deployment

  Model is not listed     Region or catalog       Model availability and
                          availability            filters

  Deployment fails        Quota, capacity,        Deployment error and
                          region, or              quota
                          configuration           

  Model call is rejected  Incorrect endpoint or   Endpoint type,
                          authentication          credential, key,
                                                  deployment name

  Model call is rate      Request rate or token   Quota and request
  limited                 capacity reached        throughput

  API key authentication  Wrong, expired, or      Key source and
  fails                   rotated key             deployment
                                                  authentication settings

  Playground refuses a    System instructions     Review the instructions
  topic                   restrict the topic      

  Response is outdated    No live search tool or  Connect an appropriate
                          current data source     retrieval/search tool

  Costs are higher than   Large prompts, long     Usage metrics and
  expected                outputs, repeated       pricing
                          tests, or deployment    
                          charges                 
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 23. Lab verification checklist

Use this checklist to confirm that you completed the main tasks.

-   [ ] Opened Microsoft Foundry in Azure Portal.
-   [ ] Created a dedicated resource group.
-   [ ] Configured the Foundry resource.
-   [ ] Created or selected a project.
-   [ ] Completed resource deployment.
-   [ ] Opened the Foundry portal.
-   [ ] Located the project endpoint and authentication information.
-   [ ] Opened Deployments.
-   [ ] Explored the model catalog.
-   [ ] Reviewed model version, context window, and pricing.
-   [ ] Deployed a model.
-   [ ] Opened the playground.
-   [ ] Tested system instructions.
-   [ ] Inspected the Python code sample.
-   [ ] Understood key-based and identity-based authentication options.
-   [ ] Reviewed quota information.
-   [ ] Compared at least two models if available.
-   [ ] Reviewed usage information.
-   [ ] Cleaned up resources that were no longer needed.

------------------------------------------------------------------------

## 24. Questions to test your understanding

1.  Why do we create a resource group before deploying Foundry?
2.  What is the difference between Azure Portal and the Foundry portal?
3.  What is the purpose of a Foundry project?
4.  Why should you check model availability in your selected region?
5.  What does model deployment make available?
6.  What is the difference between an endpoint and an API key?
7.  Why should you inspect input and output pricing before deploying?
8.  What is a context window?
9.  What are system instructions used for in the playground?
10. Does a system instruction give a model live internet access?
11. What information should you inspect in a generated code sample?
12. What is model quota?
13. Why might a model be visible in the catalog but unavailable for
    deployment?
14. What is the difference between a quota error and an authentication
    error?
15. Why should you compare models using the same prompt?
16. Why might a faster model not be the best model for every task?
17. Why should you clean up deployments after a lab?

### Suggested answers

1.  To organize related resources and make lab cleanup easier.
2.  Azure Portal provisions and manages Azure resources; the Foundry
    portal is used to work with AI projects, models, and agents.
3.  To organize the work for an AI solution.
4.  Models and deployment types vary by region.
5.  It makes a selected model callable through the service.
6.  The endpoint is the service address; the API key is a credential
    used to authenticate.
7.  Model usage can create costs based on tokens or the selected
    deployment model.
8.  The maximum amount of context a model can process in a request.
9.  To guide the model's role, behaviour, and response boundaries.
10. No. A system instruction does not create a search or browsing
    capability.
11. Endpoint, deployment name, authentication, client initialization,
    request method, and response handling.
12. Allocated model capacity or usage allowance.
13. Quota, capacity, region, permissions, or deployment restrictions may
    prevent use.
14. Quota concerns capacity or usage; authentication concerns whether
    the caller is authorized.
15. To make the comparison fair.
16. It may be less accurate or less capable for the task.
17. To avoid unnecessary resource usage and cost.

------------------------------------------------------------------------

## 25. What comes next?

This lab establishes the Foundry environment and demonstrates model
deployment and testing.

The next practical steps in the course can build on this foundation:

1.  Use Python to connect to the deployed model.
2.  Move credentials into secure configuration.
3.  Create an agent with system instructions.
4.  Connect a tool to the agent.
5.  Test multi-step tool execution.
6.  Explore conversation state and memory.
7.  Inspect traces and agent identity features.

------------------------------------------------------------------------

## 26. Important terminology and lab notes

This README is based on the supplied lab transcript, with clarifications
to avoid treating portal-specific behaviour as a universal guarantee.

-   The product name is **Microsoft Foundry**. The transcript's
    "Boundary" references are speech-recognition errors.
-   Portal navigation and labels can change as Microsoft updates
    Foundry.
-   The exact relationship between Foundry resources, hubs, and projects
    depends on the Foundry experience being used.
-   Resource creation charges, dependent resource charges, model
    deployment charges, and token charges are not interchangeable.
    Always review current pricing.
-   A model visible in the catalog is not necessarily deployable in
    every region or subscription.
-   Model deployment does not universally mean a dedicated physical copy
    of model weights is reserved for one customer.
-   A playground tests a model with the supplied instructions and
    context. It does not automatically provide live search or access to
    private data.
-   Quota and rate limits vary by model, deployment type, region,
    subscription, and current service capacity.
-   Do not assume that every portal code sample uses the same endpoint
    or authentication pattern. Use the code sample matching your
    selected deployment.

### Official documentation

-   Microsoft Foundry: https://learn.microsoft.com/azure/ai-foundry/
-   Azure resource groups:
    https://learn.microsoft.com/azure/azure-resource-manager/management/manage-resource-groups-portal
-   Azure pricing: https://azure.microsoft.com/pricing/
-   Azure AI model deployment documentation:
    https://learn.microsoft.com/azure/ai-foundry/
-   Azure Identity for Python:
    https://learn.microsoft.com/python/api/overview/azure/identity-readme
