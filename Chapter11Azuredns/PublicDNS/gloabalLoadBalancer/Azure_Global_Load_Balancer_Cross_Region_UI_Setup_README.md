# Azure Global Load Balancer (Cross-Region Load Balancer)

## UI-Based Setup Guide --- Two Azure Regions, Regional Load Balancers, and Global DNS

This practical builds a globally reachable web application across two
Azure regions. Each region has its own Virtual Network, two Ubuntu web
VMs, and a **Standard Public Regional Load Balancer**. An **Azure Global
Load Balancer (Standard SKU, Global tier)** sits in front of the two
regional load balancers and provides one static anycast public IP
address.

Users access one DNS name, such as `www.your-domain.com`. Azure Public
DNS resolves that name to the global frontend IP. Azure Global Load
Balancer routes traffic to a healthy regional deployment and can fail
over when a regional deployment becomes unhealthy.

> **Terminology:** Azure documentation calls this feature **Global Load
> Balancer** or **Cross-region Load Balancer**. It is the Global tier of
> Azure Standard Load Balancer. It is not Azure Front Door and it is not
> Azure Traffic Manager.

------------------------------------------------------------------------

## 1. Learning objectives

By completing this practical, you will learn how to:

-   Deploy application infrastructure in two Azure regions.
-   Create a VNet and subnet in each region.
-   Deploy Linux web VMs in each region.
-   Install Nginx using cloud-init Custom Data.
-   Create one Standard Public Regional Load Balancer per region.
-   Configure regional frontend IPs, backend pools, health probes, and
    rules.
-   Create a Global tier Standard Load Balancer.
-   Add regional Load Balancer frontend configurations to the global
    backend pool.
-   Create a single global public IP endpoint.
-   Configure Azure Public DNS to point a domain name to the global IP.
-   Test normal traffic routing and regional failover.

## 2. Final architecture

### Example deployment

  -----------------------------------------------------------------------
  Component               Region 1                Region 2
  ----------------------- ----------------------- -----------------------
  Azure region            Central India           Southeast Asia

  VNet                    `vnet-ci`               `vnet-sea`

  Address space           `10.10.0.0/16`          `10.20.0.0/16`

  Web subnet              `snet-web` ---          `snet-web` ---
                          `10.10.1.0/24`          `10.20.1.0/24`

  VM 1                    `vm-ci-1`               `vm-sea-1`

  VM 2                    `vm-ci-2`               `vm-sea-2`

  Regional LB             `lb-ci`                 `lb-sea`

  Regional frontend       `fe-ci`                 `fe-sea`

  Regional backend pool   `bp-ci`                 `bp-sea`

  Regional health probe   `probe-http`            `probe-http`

  Regional rule           TCP 80 → 80             TCP 80 → 80
  -----------------------------------------------------------------------

Global resources:

  -----------------------------------------------------------------------
  Component               Example name            Configuration
  ----------------------- ----------------------- -----------------------
  Resource group          `rg-global-lb-demo`     Organize global
                                                  resources

  Global LB               `lb-global`             Standard SKU, Global
                                                  tier, Public

  Global home region      Southeast Asia          Must be an eligible
                                                  Global-tier home region

  Global public IP        `pip-global`            Standard SKU, Global
                                                  tier, Static

  Global frontend         `fe-global`             Uses `pip-global`

  Global backend pool     `bp-global`             Regional LB frontends
                                                  `fe-ci` and `fe-sea`

  Global rule             `rule-global-http`      TCP 80 → 80

  Azure DNS zone          Your registered domain  Example: `example.com`

  DNS A record            `www`                   Global public IP
  -----------------------------------------------------------------------

The VM private IP addresses shown below are illustrative. Azure may
assign different addresses unless you configure static private IPs on
the NICs.

### Architecture diagram

``` text
                         INTERNET USERS
                               |
                     www.your-domain.com
                               |
                       Azure Public DNS
                               |
                       A record -> Global IP
                               |
                 +-------------v--------------+
                 |  AZURE GLOBAL LOAD BALANCER |
                 |  Standard / Global tier     |
                 |  Static anycast public IP   |
                 |  Frontend: TCP 80           |
                 +-------------+--------------+
                               |
                   Global backend pool
                  /                         \
                 /                           \
       +---------v----------+       +---------v----------+
       | CENTRAL INDIA      |       | SOUTHEAST ASIA     |
       | Regional Public LB |       | Regional Public LB |
       | lb-ci              |       | lb-sea             |
       | Public IP: CI      |       | Public IP: SEA     |
       +---------+----------+       +---------+----------+
                 |                            |
             Backend pool                 Backend pool
              /      \                      /      \
             v        v                    v        v
          vm-ci-1  vm-ci-2              vm-sea-1 vm-sea-2
           Nginx    Nginx                 Nginx    Nginx
```

### Request flow

1.  The user opens `http://www.your-domain.com`.
2.  Azure Public DNS returns the global Load Balancer public IP.
3.  The global anycast frontend receives the connection.
4.  Global Load Balancer uses geo-proximity and regional health
    information to select a suitable healthy regional Load Balancer.
5.  The selected regional Load Balancer sends the connection to a
    healthy VM in its backend pool.
6.  Nginx responds with the VM and region identity.

If one regional deployment becomes unavailable, Global Load Balancer
removes that regional endpoint from rotation after detecting the
unhealthy regional deployment and routes new traffic to another healthy
region.

------------------------------------------------------------------------

## 3. Important design concepts

### There are three load-balancing layers to understand

  Layer         Resource              What it balances
  ------------- --------------------- ------------------------------------
  Global        `lb-global`           Across regional Load Balancers
  Regional      `lb-ci` or `lb-sea`   Across VMs in one region
  Application   Nginx                 Serves the web response on each VM

**Important:** The global backend pool contains the **frontend
configurations of regional Load Balancers**, not the individual VMs. The
regional Load Balancers contain the VM NICs in their own backend pools.

### Global Load Balancer is Layer 4

Azure Global Load Balancer is a pass-through Layer 4 service. It does
not provide HTTP path-based routing, URL rewrites, or TLS termination.
Use Azure Front Door when you need global Layer 7 routing, WAF, caching,
or application-level HTTP routing.

------------------------------------------------------------------------

## 4. Prerequisites and cost considerations

### Prerequisites

-   Azure subscription with permission to create networking, VMs, public
    IPs, Load Balancers, and DNS zones.
-   Access to [Azure Portal](https://portal.azure.com).
-   A registered domain if you want to test a friendly public DNS name.
-   SSH client for administration.
-   Two Azure regions supported by the required resources.
-   Confirm that your chosen **Global Load Balancer home region** is on
    Microsoft's current eligible home-region list.

### Region selection note

This example uses **Central India** and **Southeast Asia** as regional
application deployments. Southeast Asia is used as the example Global
Load Balancer home region. The home region is where the Global-tier
resource/public IP is deployed; it does not determine the region
selected for user traffic.

Check the current eligible home-region list before deployment because
not every Azure region can host the Global-tier resource. Regional
backend Load Balancers can be deployed in publicly available Azure
regions.

### Cost considerations

This practical creates resources in two regions: VMs, disks, networking,
NAT Gateways (if used), public IPs, and three Standard Load Balancers.
These resources can incur charges while deployed. Review pricing for
both regions and delete the demo resources after testing.

------------------------------------------------------------------------

## 5. Step 1 --- Create resource groups

For a clear teaching demonstration, use separate resource groups for
each regional deployment and the global resource.

Create these in Azure Portal:

  -----------------------------------------------------------------------
  Resource group          Region                  Purpose
  ----------------------- ----------------------- -----------------------
  `rg-global-ci`          Central India           VNet, VMs, NAT Gateway,
                                                  regional LB

  `rg-global-sea`         Southeast Asia          VNet, VMs, NAT Gateway,
                                                  regional LB

  `rg-global-core`        Southeast Asia          Global LB, global
                                                  public IP, optional DNS
                                                  zone
  -----------------------------------------------------------------------

Portal steps:

1.  Search **Resource groups**.
2.  Select **Create**.
3.  Enter the resource group name and region from the table.
4.  Select **Review + Create** → **Create**.
5.  Repeat for all three resource groups.

You can use one resource group instead, but separate groups make
regional ownership and cleanup easier to demonstrate.

------------------------------------------------------------------------

## 6. Step 2 --- Create the Central India VNet

1.  Search **Virtual networks** → **Create**.
2.  On **Basics**:
    -   Resource group: `rg-global-ci`.
    -   Name: `vnet-ci`.
    -   Region: `Central India`.
3.  On **IP Addresses**:
    -   Address space: `10.10.0.0/16`.
    -   Subnet name: `snet-web`.
    -   Subnet range: `10.10.1.0/24`.
4.  Select **Review + Create** → **Create**.

## 7. Step 3 --- Create the Southeast Asia VNet

1.  Search **Virtual networks** → **Create**.
2.  On **Basics**:
    -   Resource group: `rg-global-sea`.
    -   Name: `vnet-sea`.
    -   Region: `Southeast Asia`.
3.  On **IP Addresses**:
    -   Address space: `10.20.0.0/16`.
    -   Subnet name: `snet-web`.
    -   Subnet range: `10.20.1.0/24`.
4.  Select **Review + Create** → **Create**.

The VNets use non-overlapping address spaces. VNet peering between the
regions is not required for this Global Load Balancer design.

------------------------------------------------------------------------

## 8. Step 4 --- Provide outbound access for VM package installation

The backend VMs do not need their own public IP addresses. They do need
outbound connectivity to download Nginx during cloud-init.

A suitable teaching setup is to create a NAT Gateway in each region and
associate it with that region's web subnet.

Repeat the following in each region:

1.  Create a Standard static public IP:
    -   Central India: `pip-nat-ci`.
    -   Southeast Asia: `pip-nat-sea`.
2.  Search **NAT gateways** → **Create**.
3.  Create:
    -   Central India: `nat-ci`.
    -   Southeast Asia: `nat-sea`.
4.  Associate the matching public IP with the NAT Gateway.
5.  On the **Subnet** tab, associate it with the matching VNet and
    `snet-web`.
6.  Review and create.

NAT Gateway is for outbound connections. It is not the inbound public
application endpoint.

------------------------------------------------------------------------

## 9. Step 5 --- Create two backend VMs in Central India

Create `vm-ci-1` and `vm-ci-2`.

### VM 1

1.  Search **Virtual machines** → **Create** → **Azure virtual
    machine**.
2.  Configure:
    -   Resource group: `rg-global-ci`.
    -   Name: `vm-ci-1`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS or a supported Ubuntu LTS image.
    -   Size: a suitable small test size available in the region.
    -   Authentication: SSH public key.
    -   Username: `azureuser`.
3.  On **Networking**:
    -   VNet: `vnet-ci`.
    -   Subnet: `snet-web`.
    -   Public IP: **None**.
    -   Configure the NSG to permit application HTTP traffic and Azure
        Load Balancer health probes.
4.  On **Advanced**, paste this Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from Central India - vm-ci-1" > /var/www/html/index.html
  - systemctl enable --now nginx
```

5.  Select **Review + Create** → **Create**.

### VM 2

Repeat with:

-   Name: `vm-ci-2`.
-   Same resource group, region, VNet, and subnet.
-   Public IP: None.

Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from Central India - vm-ci-2" > /var/www/html/index.html
  - systemctl enable --now nginx
```

------------------------------------------------------------------------

## 10. Step 6 --- Create two backend VMs in Southeast Asia

Create `vm-sea-1` and `vm-sea-2`.

Use the following configuration:

  Setting          Value
  ---------------- -------------------------
  Resource group   `rg-global-sea`
  Region           Southeast Asia
  VNet             `vnet-sea`
  Subnet           `snet-web`
  Image            Ubuntu Server 22.04 LTS
  Authentication   SSH public key
  Public IP        None

For `vm-sea-1`, use:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from Southeast Asia - vm-sea-1" > /var/www/html/index.html
  - systemctl enable --now nginx
```

For `vm-sea-2`, use:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from Southeast Asia - vm-sea-2" > /var/www/html/index.html
  - systemctl enable --now nginx
```

Wait for all four VMs to finish provisioning and for cloud-init to
complete.

------------------------------------------------------------------------

## 11. Step 7 --- Configure regional NSG rules

For each regional backend subnet or VM NIC, review the effective NSG
rules.

Ensure the backend VMs permit:

  -----------------------------------------------------------------------------
  Source                Protocol              Destination port Action
  --------------------- ---------------- --------------------- ----------------
  `AzureLoadBalancer`   TCP                                 80 Allow health
  service tag                                                  probes

  `Internet` or         TCP                                 80 Allow
  suitable client                                              application
  source                                                       traffic
  -----------------------------------------------------------------------------

The Standard Public Load Balancer does not remove the need for NSG
rules. Check priorities and any higher-priority deny rules.

Keep SSH private. Use Azure Bastion, a secured jump host, or a
restricted management path rather than opening SSH to the entire
internet.

------------------------------------------------------------------------

## 12. Step 8 --- Create the Central India Regional Public Load Balancer

Create the first regional Load Balancer.

1.  Search **Load balancers** → **Create**.
2.  On **Basics**:
    -   Resource group: `rg-global-ci`.
    -   Name: `lb-ci`.
    -   Region: `Central India`.
    -   SKU: `Standard`.
    -   Type: `Public`.
    -   Tier: `Regional`.
3.  On **Frontend IP configuration**:
    -   Add frontend name: `fe-ci`.
    -   Create a new Standard static public IP: `pip-lb-ci`.
    -   Select an appropriate availability zone configuration for your
        deployment.
4.  On **Backend pools**:
    -   Add pool: `bp-ci`.
    -   Select VNet: `vnet-ci`.
    -   Add the NICs for `vm-ci-1` and `vm-ci-2`.
5.  On **Health probes**:
    -   Name: `probe-http`.
    -   Protocol: `HTTP`.
    -   Port: `80`.
    -   Path: `/`.
    -   Choose an appropriate interval and unhealthy threshold.
6.  On **Load balancing rules**:
    -   Name: `rule-http`.
    -   Frontend IP: `fe-ci`.
    -   Backend pool: `bp-ci`.
    -   Protocol: `TCP`.
    -   Frontend port: `80`.
    -   Backend port: `80`.
    -   Health probe: `probe-http`.
    -   Session persistence: `None`.
    -   Floating IP: `Disabled`.
7.  Review and create.

Record the public IP address assigned to `fe-ci`. The Global Load
Balancer backend pool will reference the **frontend IP configuration
resource**, not simply a manually typed IP address.

------------------------------------------------------------------------

## 13. Step 9 --- Create the Southeast Asia Regional Public Load Balancer

Repeat the previous step in Southeast Asia:

  Setting          Value
  ---------------- -------------------------
  Resource group   `rg-global-sea`
  Name             `lb-sea`
  Region           Southeast Asia
  SKU              Standard
  Type             Public
  Tier             Regional
  Frontend name    `fe-sea`
  Public IP name   `pip-lb-sea`
  Backend pool     `bp-sea`
  Backend VMs      `vm-sea-1`, `vm-sea-2`
  Health probe     HTTP, port 80, path `/`
  Rule             TCP 80 → 80

Save the regional Load Balancer.

At this point, each regional public IP should serve its own regional
Nginx application. Test each regional Load Balancer public IP before
creating the global Load Balancer.

------------------------------------------------------------------------

## 14. Step 10 --- Verify both regional deployments

From an internet-connected machine, test the two regional public IPs:

``` bash
curl http://<CENTRAL-INDIA-REGIONAL-LB-PUBLIC-IP>
curl http://<SOUTHEAST-ASIA-REGIONAL-LB-PUBLIC-IP>
```

Expected examples:

``` text
Hello from Central India - vm-ci-1
```

or:

``` text
Hello from Central India - vm-ci-2
```

And:

``` text
Hello from Southeast Asia - vm-sea-1
```

or:

``` text
Hello from Southeast Asia - vm-sea-2
```

Confirm that both regional Load Balancers have healthy backend instances
before proceeding.

------------------------------------------------------------------------

## 15. Step 11 --- Create the Azure Global Load Balancer

### Important home-region selection

The Global Load Balancer resource and its Global-tier public IP must be
deployed in an eligible **home region**. The home region does not
control user traffic routing. This example uses Southeast Asia as the
home region; verify the current supported home-region list in Microsoft
documentation before deployment.

### Create the Global Load Balancer

1.  Search **Load balancers** in Azure Portal.
2.  Select **Create**.
3.  On **Basics**, configure:
    -   Resource group: `rg-global-core`.
    -   Name: `lb-global`.
    -   Region: `Southeast Asia` (example home region; confirm current
        eligibility).
    -   SKU: `Standard`.
    -   Type: `Public`.
    -   Tier: `Global`.
4.  Select **Next: Frontend IP configuration**.

### Add the Global frontend

1.  Select **Add a frontend IP**.
2.  Name: `fe-global`.
3.  IP version: IPv4.
4.  Public IP address: **Create new**.
5.  Name: `pip-global`.
6.  Ensure the public IP configuration uses:
    -   SKU: `Standard`.
    -   Tier: `Global`.
    -   Assignment: Static.
7.  Save the frontend configuration.

The global frontend public IP is the single public endpoint used by
clients.

### Add the Global backend pool

1.  Select **Next: Backend pools**.
2.  Select **Add a backend pool**.
3.  Name: `bp-global`.
4.  In the **Load balancers** section, add the first regional Load
    Balancer:
    -   Select `lb-ci`.
    -   Select its frontend configuration `fe-ci`.
    -   Verify the displayed frontend IP is the Central India regional
        public IP.
5.  Add the second regional Load Balancer:
    -   Select `lb-sea`.
    -   Select its frontend configuration `fe-sea`.
    -   Verify the displayed frontend IP is the Southeast Asia regional
        public IP.
6.  Select **Add**.

> The Global backend pool contains the regional Load Balancer frontend
> configurations. Do not add the four VM NICs directly to this global
> pool.

### Add the Global load-balancing rule

1.  Select **Next: Inbound rules**.
2.  Select **Add a load-balancing rule**.
3.  Configure:
    -   Name: `rule-global-http`.
    -   IP version: IPv4.
    -   Frontend IP: `fe-global`.
    -   Protocol: `TCP`.
    -   Port: `80`.
    -   Backend pool: `bp-global`.
    -   Session persistence: `None`.
    -   Idle timeout: use an appropriate value, such as 15 minutes if
        available.
    -   TCP reset: Enabled, if available.
    -   Floating IP: Disabled.
4.  Select **Add**.
5.  Select **Review + Create**.
6.  Select **Create**.

### Critical port-matching rule

The Global Load Balancer rule's backend port must match the frontend
port of the regional Standard Load Balancer rule or inbound NAT rule. In
this demo:

``` text
Global frontend port:           80
Global rule backend port:       80
Regional LB frontend port:      80
Regional LB backend port:       80
```

Keep the port configuration consistent across both regions.

------------------------------------------------------------------------

## 16. Step 12 --- Understand Global health and routing

Global Load Balancer uses the health of the regional Load Balancers to
decide where to distribute traffic. The regional Load Balancers must
have their own health probes configured.

Important behavior:

-   Global health checks are performed automatically, approximately
    every five seconds, when regional health probes are configured.
-   If a regional Load Balancer's availability drops to zero, Global
    Load Balancer detects the failure and removes that regional endpoint
    from rotation.
-   Routing uses geo-proximity and regional health. It is not a simple
    round-robin DNS response.
-   Traffic enters a participating Azure region and is routed across the
    Microsoft global network to the selected regional deployment.
-   The user's nearest participating region does not necessarily have to
    be one of the two regions hosting your backend Load Balancers.

------------------------------------------------------------------------

## 17. Step 13 --- Create Azure Public DNS Zone (Optional but recommended)

If you want users to browse using a friendly domain name instead of an
IP address, configure Azure Public DNS.

### Create a DNS zone

1.  Search **DNS zones**.
2.  Select **Create**.
3.  Resource group: `rg-global-core`.
4.  Name: your registered domain, for example `your-domain.com`.
5.  Select **Review + Create** → **Create**.
6.  Open the DNS zone and copy the exact name servers assigned by Azure.

### Delegate your domain to Azure DNS

1.  Sign in to your domain registrar.
2.  Open your domain's name-server settings.
3.  Replace the current authoritative name servers with the exact Azure
    DNS name servers shown in the zone.
4.  Save the change.
5.  Allow DNS delegation to propagate.

Before switching delegation, review and recreate any existing website,
email, verification, or other DNS records that must continue working.

### Create the A record

1.  Open the Azure DNS zone.
2.  Select **Recordsets** → **Add**.
3.  Configure:
    -   Name: `www`.
    -   Type: `A`.
    -   TTL: `3600`.
    -   IP address: the actual public IP assigned to `pip-global`.
4.  Save.

Expected DNS mapping:

``` text
www.your-domain.com -> GLOBAL_PUBLIC_IP
```

Do not point the `www` record to either regional Load Balancer IP. The
record should point to the Global Load Balancer's Global-tier public IP.

------------------------------------------------------------------------

## 18. Step 14 --- Test Global Load Balancer

### Test 1: Browse using the global public IP

Open the `pip-global` resource or the `lb-global` frontend configuration
and copy its public IP.

From an internet-connected machine:

``` bash
curl http://<GLOBAL_PUBLIC_IP>
```

Expected response will identify a backend VM in one of the healthy
regions.

### Test 2: Test using the DNS name

After DNS delegation and record propagation:

``` bash
nslookup www.your-domain.com
curl http://www.your-domain.com
```

The DNS answer should be the Global Load Balancer public IP. The HTTP
response should come from a VM behind one of the regional Load
Balancers.

### Test 3: Demonstrate regional failover

Perform this test carefully in a demo environment:

1.  Confirm both regional Load Balancers and their backend pools are
    healthy.
2.  Send requests to the global public IP or DNS name.
3.  Open the Central India regional VMs.
4.  Stop Nginx on **both** Central India backend VMs, or otherwise make
    the entire Central India regional backend deployment unhealthy.
5.  Wait for the regional health status to update and for the global
    health mechanism to detect the regional failure.
6.  Send new requests to the same global endpoint.
7.  Confirm that requests are routed to the healthy Southeast Asia
    deployment.
8.  Restore Nginx on both Central India VMs.
9.  Wait for the region to become healthy again.

Useful VM command for the controlled test:

``` bash
sudo systemctl stop nginx
```

Restore service:

``` bash
sudo systemctl start nginx
```

For a clean regional-failover demonstration, make sure both backend
instances in the selected region are unhealthy. Stopping only one VM
should demonstrate **regional Load Balancer** failover between VMs, not
global regional failover.

Existing TCP connections may not migrate seamlessly when a backend
region fails. Test with new connections/requests and allow health
detection and routing convergence time.

------------------------------------------------------------------------

## 19. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             What to check
  ----------------------------------- -----------------------------------
  Global Load Balancer cannot be      Verify selected home region is
  created                             eligible for Global tier.

  Global public IP cannot be selected Confirm Standard SKU, Global tier,
                                      static allocation, and supported IP
                                      version.

  Regional LB not available in Global Confirm it is a Standard Public
  backend pool                        Regional Load Balancer and the
                                      frontend configuration exists.

  Global traffic does not reach a     Check regional frontend, backend
  region                              pool, regional health probe, NSGs,
                                      and regional LB rule.

  Both regional IPs work but global   Check Global backend pool
  IP fails                            membership, Global rule, port
                                      matching, and Global frontend.

  DNS name does not resolve           Verify domain delegation, Azure DNS
                                      A record, and TTL/cache.

  Only one VM responds within a       Check the health of both VM
  region                              backends; flow hashing does not
                                      guarantee strict alternation.

  Failover does not happen            Verify both VMs in the failed
  immediately                         region are unhealthy, allow probe
                                      detection time, and test new
                                      connections.

  Ping fails                          ICMP is not supported by Global
                                      Load Balancer; use TCP/HTTP tests
                                      instead.
  -----------------------------------------------------------------------

Useful commands:

``` bash
# Check DNS record
nslookup www.your-domain.com

# Test the Global frontend
curl -v http://<GLOBAL_PUBLIC_IP>

# Test regional frontends individually
curl -v http://<CENTRAL_INDIA_REGIONAL_LB_IP>
curl -v http://<SOUTHEAST_ASIA_REGIONAL_LB_IP>

# On backend VMs
sudo systemctl status nginx
curl http://localhost
```

------------------------------------------------------------------------

## 20. Important limitations and design notes

-   Global frontend IP configurations are public only; an internal
    Global Load Balancer frontend is not supported.
-   The Global backend pool accepts regional Load Balancers, not
    internal/private Load Balancers.
-   Global Load Balancer does not support outbound rules. Configure
    outbound connectivity using regional Load Balancer outbound rules or
    NAT Gateway.
-   Global Load Balancer is Layer 4; it does not provide HTTP path
    routing, TLS termination, or WAF.
-   ICMP is not supported; ping tests are expected to fail.
-   The frontend and backend IP versions must match; NAT64 translation
    is not supported.
-   The Global Load Balancer's backend port must match the regional Load
    Balancer frontend port.
-   The Global Load Balancer home region must be one of the supported
    home regions. Backend regional deployments can be in other publicly
    available Azure regions.

For production, also consider HTTPS, certificate management, application
data replication, database failover, monitoring, backup, and
application-level recovery. Global network routing alone does not
replicate application data between regions.

------------------------------------------------------------------------

## 21. Cleanup

To avoid ongoing charges:

1.  Remove or update the DNS record and domain delegation if the DNS
    zone is being deleted.
2.  Delete the global Load Balancer and its global public IP.
3.  Delete the Central India regional Load Balancer and resources in
    `rg-global-ci`.
4.  Delete the Southeast Asia regional Load Balancer and resources in
    `rg-global-sea`.
5.  Delete the global DNS zone only after ensuring your domain has a
    working DNS provider and the required records have been recreated.
6.  Review all resource groups for disks, public IPs, NAT Gateways, and
    other resources that may remain.

Deleting a resource group removes all resources in it. Verify that no
resources you need to retain are present before deletion.

------------------------------------------------------------------------

## 22. Teaching recap

  -----------------------------------------------------------------------
  Question                            Answer
  ----------------------------------- -----------------------------------
  What does Global Load Balancer do?  Routes traffic across regional Load
                                      Balancers.

  What is its backend pool made of?   Regional Load Balancer frontend
                                      configurations.

  What is in a regional LB backend    VM NICs or supported backend
  pool?                               instances in that region.

  What does the global public IP      One global anycast entry point.
  represent?                          

  How does Azure choose a region?     Geo-proximity and regional health.

  What happens if one region becomes  New traffic is directed to another
  unhealthy?                          healthy regional deployment.

  Does Azure Public DNS perform the   No. DNS resolves the name to the
  regional failover?                  global IP; Global Load Balancer
                                      handles regional routing and
                                      failover.

  Is this Azure Front Door?           No. This is a Layer 4 cross-region
                                      Load Balancer.
  -----------------------------------------------------------------------

### The most important concept

**DNS → Global Load Balancer → Regional Load Balancer → Backend VM**

-   DNS resolves the application name to one global IP.
-   Global Load Balancer selects a healthy regional Load Balancer.
-   Regional Load Balancer selects a healthy VM.
-   The VM serves the application response.

------------------------------------------------------------------------

## 23. Practical completion checklist

-   [ ] Create resource groups for Central India, Southeast Asia, and
    global resources.
-   [ ] Create `vnet-ci` and `snet-web`.
-   [ ] Create `vnet-sea` and `snet-web`.
-   [ ] Configure outbound access for backend VM package installation.
-   [ ] Create `vm-ci-1` and `vm-ci-2`.
-   [ ] Create `vm-sea-1` and `vm-sea-2`.
-   [ ] Install Nginx on all four VMs.
-   [ ] Configure regional NSG rules.
-   [ ] Create Central India Standard Public Regional Load Balancer.
-   [ ] Configure its frontend, backend pool, probe, and TCP 80 rule.
-   [ ] Create Southeast Asia Standard Public Regional Load Balancer.
-   [ ] Configure its frontend, backend pool, probe, and TCP 80 rule.
-   [ ] Test both regional Load Balancers independently.
-   [ ] Confirm an eligible Global Load Balancer home region.
-   [ ] Create `lb-global` with Standard SKU and Global tier.
-   [ ] Create the Global-tier Standard static public IP.
-   [ ] Add `fe-ci` and `fe-sea` as Global backend pool members.
-   [ ] Configure the Global TCP 80-to-80 rule.
-   [ ] Verify Global and regional port matching.
-   [ ] Create Azure Public DNS zone (optional).
-   [ ] Delegate the domain to Azure DNS.
-   [ ] Create `www` A record pointing to the Global public IP.
-   [ ] Test the global endpoint.
-   [ ] Make one regional deployment unhealthy and demonstrate failover.
-   [ ] Restore the region and verify recovery.
-   [ ] Clean up resources after the practical.

------------------------------------------------------------------------

## 24. Microsoft documentation

Use the current Microsoft Learn documentation for portal screenshots,
supported regions, limitations, and any portal changes:

-   [Global Load Balancer
    overview](https://learn.microsoft.com/azure/load-balancer/cross-region-overview)
-   [Create a Global Load Balancer using the Azure
    portal](https://learn.microsoft.com/azure/load-balancer/tutorial-cross-region-portal)
-   [Azure Load Balancer portal
    settings](https://learn.microsoft.com/azure/load-balancer/manage)
-   [Azure Public IP with Load
    Balancer](https://learn.microsoft.com/azure/virtual-network/ip-services/configure-public-ip-load-balancer)
