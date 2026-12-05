# Azure Key Vault vs Azure Key Vault Managed HSM — Portal-Based Practical

## Practical objective

Use the **Azure Portal** to create and compare:

1. An Azure Key Vault with a software-protected RSA key.
2. An Azure Key Vault Premium vault with an HSM-protected RSA-HSM key.
3. An Azure Key Vault Managed HSM with an HSM-protected RSA-HSM key.

By the end, learners should be able to explain why a company might choose Managed HSM instead of a normal Key Vault, and identify the differences in isolation, administration, key protection, and supported objects.

> **Important:** Managed HSM is dedicated, always-on capacity and can incur significant hourly charges even when no keys are being used. Check current pricing and regional availability before starting. Delete and purge the HSM after the lab, subject to its soft-delete and purge-protection settings.

---

## 1. Understand what you are building

| Feature | Key Vault Standard | Key Vault Premium | Managed HSM |
|---|---|---|---|
| Software-protected keys | Yes | Yes | No |
| HSM-protected keys | No | Yes | Yes |
| Secrets | Yes | Yes | No |
| Certificates | Yes | Yes | No |
| Service tenancy | Multi-tenant vault service | Multi-tenant vault service | Single-tenant HSM instance |
| Security domain controlled by customer | No | No | Yes |
| Key data-plane access control | Key Vault access configuration (Azure RBAC or vault access policies) | Same as Key Vault | Managed HSM local RBAC |
| Typical endpoint | `<vault>.vault.azure.net` | `<vault>.vault.azure.net` | `<hsm>.managedhsm.azure.net` |

**Critical teaching point:** An HSM-protected key is not exclusive to Managed HSM. Key Vault Premium can also hold HSM-protected keys. Managed HSM's main distinction is its dedicated single-tenant HSM instance, customer-controlled security domain, and separate local RBAC administration.

Reference: [Microsoft Learn — About keys](https://learn.microsoft.com/azure/key-vault/keys/about-keys).

---

## 2. Prerequisites

- An active Azure subscription.
- Permission to create resource groups, Key Vaults, and Managed HSM resources.
- Permission to assign the required roles.
- A Microsoft Entra user account to act as the lab administrator.
- A region where Managed HSM is available for your subscription.

Use a dedicated resource group for this practical, for example:

- Resource group: `rg-hsm-ui-demo`
- Region: choose a region supported by your subscription, for example `Central India` if Managed HSM is available to you there.
- Key Vault Standard name: a globally unique name such as `kv-ui-demo-<unique>`
- Key Vault Premium name: a globally unique name such as `kv-premium-ui-<unique>`
- Managed HSM name: a globally unique name such as `hsm-ui-demo-<unique>`

Names shown above are examples. Replace `<unique>` with a short unique suffix.

---

# Part A — Create a Key Vault Standard and a software-protected key

## 3. Create the Standard Key Vault in the portal

1. Sign in to the [Azure portal](https://portal.azure.com/).
2. In the top search bar, search for **Key vaults**.
3. Open **Key vaults** and select **Create**.
4. On the **Basics** tab, enter:
   - Subscription: your lab subscription.
   - Resource group: `rg-hsm-ui-demo` (create it if needed).
   - Key vault name: your unique Standard vault name.
   - Region: your selected region.
   - Pricing tier: **Standard**.
5. On the **Access configuration** tab, select **Azure role-based access control (RBAC)** if that is the access model you want to teach.
6. Review the remaining tabs. For a simple classroom lab, keep networking at an appropriate lab setting; for production, use private networking and restrict public access.
7. Select **Review + create**, review the configuration, then select **Create**.
8. When deployment completes, select **Go to resource**.

### Create a software-protected RSA key

1. In the Key Vault resource menu, open **Objects → Keys**.
2. Select **Generate/Import**.
3. Set:
   - Options: **Generate**.
   - Name: `demo-software-rsa`.
   - Key type: **RSA**.
   - RSA key size: **2048**.
   - Allowed operations: leave the defaults or select only the operations needed for the lesson.
   - Activation and expiration dates: optional for this demonstration.
4. Select **Create**.
5. Open the new key and inspect its properties.

**What to point out:** This key is a software-protected RSA key in the Standard Key Vault. The vault also supports secrets and certificates.

---

# Part B — Create a Key Vault Premium and an HSM-protected key

## 4. Create the Premium Key Vault

1. Return to **Key vaults** in the Azure portal.
2. Select **Create**.
3. On **Basics**, choose:
   - Resource group: `rg-hsm-ui-demo`.
   - Key vault name: your unique Premium vault name.
   - Region: a supported region.
   - Pricing tier: **Premium**.
4. On **Access configuration**, select **Azure role-based access control (RBAC)** for this lab.
5. Review the networking and other settings.
6. Select **Review + create → Create**.
7. Open the deployed vault.

### Create an HSM-protected key inside Key Vault Premium

1. In the Premium vault, open **Objects → Keys**.
2. Select **Generate/Import**.
3. Choose **Generate**.
4. Enter:
   - Name: `demo-hsm-rsa`.
   - Key type: **RSA-HSM** (the portal may label this as an HSM-backed RSA option).
   - Key size: **2048**.
   - Allowed operations: choose the operations needed for your demonstration.
5. Select **Create**.
6. Open the key and inspect its key type and properties.

**What to point out:** This key is HSM-protected, even though it is stored in Azure Key Vault Premium rather than Managed HSM.

If the portal does not offer the HSM key type, check that the vault's pricing tier is Premium and that the selected region and configuration support the key type.

---

# Part C — Create and activate Azure Key Vault Managed HSM

## 5. Provision the Managed HSM resource

Managed HSM creation has two separate stages:

1. Provision the Managed HSM resource.
2. Activate it by downloading its Security Domain.

Until activation is complete, data-plane operations such as creating keys are unavailable.

1. In the Azure portal search bar, search for **Managed HSM**.
2. Open **Managed HSM Pools**.
3. Select **Create**.
4. On the **Basics** tab, enter:
   - Subscription: your lab subscription.
   - Resource group: `rg-hsm-ui-demo`.
   - Managed HSM name: your unique HSM name.
   - Region: a region supported for Managed HSM in your subscription.
   - Initial administrator(s): select your Microsoft Entra user account.
5. Review **Advanced**, **Networking**, and **Tags**. Use secure networking settings for production. For a classroom lab, understand the exposure created by the networking choice.
6. Select **Review + create**.
7. Review the configuration and select **Create**.
8. Wait for deployment to complete, then open the Managed HSM resource.

**Teaching point:** The initial administrator is important. Only designated initial administrators can perform the initial activation process.

Official guide: [Provision and activate Managed HSM using the Azure portal](https://learn.microsoft.com/azure/key-vault/managed-hsm/quick-create-portal).

## 6. Activate Managed HSM using the Security Domain page

The Security Domain is essential recovery/root-of-trust material. It is not an ordinary key or password.

You need:
- At least **three** RSA key pairs (maximum ten).
- A quorum value: the minimum number of private keys required to recover/decrypt the Security Domain.
- The public-key certificates uploaded to the portal.
- A secure place to store the resulting Security Domain file and the corresponding private keys.

### 6.1 Prepare the guardian key pairs

The portal activation flow asks you to upload RSA public-key certificates. Prepare the required certificates before starting.

For a disposable classroom environment, you may generate self-signed RSA certificates using an approved local certificate-generation tool. Keep each corresponding private key protected and separate from the public certificate.

**Production requirement:** Generate guardian keys using an air-gapped system or an on-premises HSM, and follow organizational dual-control procedures. Do not generate or store production guardian private keys on a shared classroom VM.

### 6.2 Download the Security Domain in the portal

1. Open the Managed HSM resource.
2. In the left navigation, under **Settings**, select **Security domain**.
3. Follow the portal's activation workflow.
4. Upload at least three RSA public-key certificates.
5. Set the quorum. For example, with three guardian keys, a quorum of two means any two corresponding private keys are required for the recovery operation.
6. Review the selection and start the Security Domain download.
7. Save the downloaded Security Domain file to a secure location.
8. Confirm that the portal reports the HSM as activated/active.

**Do not lose these materials.** Store the Security Domain file and guardian private keys in separate secure locations with controlled access. Losing the required recovery materials can prevent recovery of the HSM and its keys.

Never:
- Commit the Security Domain or guardian private keys to Git.
- Upload them to a shared class folder.
- Send them through email or chat.
- Put them inside the student project ZIP.
- Use the same guardian private key for unrelated HSMs.

---

# Part D — Configure Managed HSM permissions and create a key

## 7. Understand the two authorization layers

Managed HSM has separate control-plane and data-plane authorization:

- **Azure RBAC (control plane):** manage the Managed HSM resource in Azure, such as creating, viewing, moving, or deleting the resource.
- **Managed HSM local RBAC (data plane):** work with keys and cryptographic operations inside the HSM.

A subscription Owner is not automatically a Managed HSM key administrator. The required data-plane role must be assigned through Managed HSM local RBAC.

Reference: [Managed HSM access control](https://learn.microsoft.com/azure/key-vault/managed-hsm/access-control).

## 8. Assign a Managed HSM local role in the portal

1. Open your Managed HSM resource in the Azure portal.
2. In the left navigation, find **Access control (IAM)** or the Managed HSM **Local RBAC / Role assignments** experience, depending on the current portal blade.
3. Open the Managed HSM role-assignment experience (not merely the subscription/resource-group IAM blade).
4. Select **Add role assignment**.
5. Choose the least-privileged role needed for the task. For creating and managing keys in this lab, use the appropriate Managed HSM crypto-administration role, such as **Managed HSM Crypto Officer**.
6. Select your Microsoft Entra user.
7. Review and create the assignment.
8. Allow time for permissions to propagate.

If the portal does not expose the local role-assignment experience for your account, use the documented Managed HSM role-management method for your current portal/API version. Do not substitute a subscription Owner role for the data-plane role.

Reference: [Managed HSM role management](https://learn.microsoft.com/azure/key-vault/managed-hsm/role-management).

## 9. Create an HSM key in Managed HSM

1. Open the Managed HSM resource.
2. In the left navigation, select **Keys**.
3. Select **Generate/Import**.
4. Choose **Generate**.
5. Enter:
   - Name: `demo-managed-hsm-rsa`.
   - Key type: **RSA-HSM**.
   - Key size: **2048**.
   - Allowed operations: choose the operations needed for your lesson.
6. Select **Create**.
7. Open the key and inspect its properties.

**What to point out:** Managed HSM only supports HSM-protected keys. It does not provide the Key Vault secrets and certificates object store.

---

# Part E — Compare the three keys in the portal

## 10. Inspect the key properties

Open each key in its respective resource and record the displayed key type and resource:

| Resource | Key name | Expected key type | Protection |
|---|---|---|---|
| Key Vault Standard | `demo-software-rsa` | RSA | Software-protected |
| Key Vault Premium | `demo-hsm-rsa` | RSA-HSM | HSM-protected |
| Managed HSM | `demo-managed-hsm-rsa` | RSA-HSM | HSM-protected |

Ask learners:

1. Are both `RSA-HSM` keys hardware-protected? **Yes.**
2. Does Key Vault Premium require a dedicated single-tenant Managed HSM pool? **No.**
3. Does Managed HSM store application secrets and certificates like Key Vault? **No.**
4. What is the major Managed HSM distinction? **Dedicated single-tenant HSM capacity, customer-controlled Security Domain, and Managed HSM local RBAC.**

## 11. Demonstrate the different endpoints

Show the endpoint on each resource's Overview or Properties page:

- Key Vault: `https://<vault-name>.vault.azure.net`
- Managed HSM: `https://<hsm-name>.managedhsm.azure.net`

Explain that applications use the relevant service endpoint and must have the correct authentication and data-plane authorization.

## 12. What this portal lab proves — and what it does not

This portal practical proves that:
- A Standard Key Vault can create a software-protected RSA key.
- A Premium Key Vault can create an HSM-protected RSA-HSM key.
- Managed HSM creates HSM-protected keys after activation.
- The two HSM-backed choices have different service isolation and administration models.

The portal comparison does **not** benchmark encryption speed or prove that one key is categorically safer for every workload. To demonstrate actual application encryption/decryption or signing, use a small application or a supported SDK/CLI client after the portal setup.

---

# Part F — Relate the practical to the encryption selection screen

The original Azure screen offers:

- **Select Azure key vault and key**
- **Select Azure key vault managed HSM and key**
- **Enter key from URI**

Explain the choices:

- **Azure Key Vault and key:** select a key stored in a Key Vault. Depending on the vault SKU and key type, it can be software-protected or HSM-protected.
- **Azure Key Vault Managed HSM and key:** select an HSM-protected key stored in a Managed HSM instance.
- **Enter key from URI:** provide the key identifier URI when the workflow supports specifying the key directly.

The message about trusting Azure Resource Manager means that the Managed HSM must be configured to trust ARM for the supported management operation being requested, such as listing or creating keys on the user's behalf. This is a management integration and does not change the key's protection type.

---

# Part G — Cleanup and cost control

## 13. Remove the lab resources

Managed HSM is billed while provisioned, even when idle.

1. Confirm that you have finished the lesson and no other lab depends on these resources.
2. In the Azure portal, open **Resource groups**.
3. Open `rg-hsm-ui-demo`.
4. Review the resource list carefully.
5. Select **Delete resource group**.
6. Enter the resource group name to confirm.
7. Select **Delete**.
8. After deletion, locate the soft-deleted Managed HSM and purge it if permitted by its retention and purge-protection settings.
9. Verify that the Managed HSM is fully purged and review **Cost Management** to confirm that charges stop.

**Important:** Deleting the resource group does not necessarily stop Managed HSM billing immediately. A soft-deleted HSM can continue to incur charges until it is purged. Purge protection can prevent immediate purge until the retention period expires.

Never delete the Security Domain and guardian recovery materials until your organization's retention and recovery policy permits it.

---

## Instructor wrap-up: when should a company choose each option?

### Choose Key Vault Standard when:
- The application needs keys, secrets, and certificates.
- Software-protected keys satisfy the security requirements.
- A simple, general-purpose key-management service is appropriate.

### Choose Key Vault Premium when:
- The application needs keys, secrets, and certificates in one vault.
- HSM-backed keys are required.
- A dedicated single-tenant HSM pool and customer-controlled Security Domain are not required.

### Choose Managed HSM when:
- Dedicated single-tenant HSM isolation is required.
- The organization needs customer control over the HSM Security Domain/root of trust.
- High-value cryptographic keys and separate HSM administration are important.
- The organization accepts the higher cost and operational responsibilities.

**Final lesson:** Do not choose Managed HSM just because it sounds more secure. Choose it when the application's compliance, isolation, key-sovereignty, and administrative requirements justify a dedicated HSM service.

---

## Official Microsoft documentation

- [Managed HSM portal quickstart](https://learn.microsoft.com/azure/key-vault/managed-hsm/quick-create-portal)
- [Azure Key Vault key types and protection methods](https://learn.microsoft.com/azure/key-vault/keys/about-keys)
- [Managed HSM access control](https://learn.microsoft.com/azure/key-vault/managed-hsm/access-control)
- [Managed HSM role management](https://learn.microsoft.com/azure/key-vault/managed-hsm/role-management)
- [Managed HSM overview](https://learn.microsoft.com/azure/key-vault/managed-hsm/overview)
