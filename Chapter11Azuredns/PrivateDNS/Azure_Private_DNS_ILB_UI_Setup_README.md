# Azure Private DNS Zone + Internal Load Balancer Across Peered VNets

## UI-Based Setup Guide (Azure Portal)

This practical builds a private web service in a Hub VNet, exposes it
through an Azure Internal Load Balancer (ILB), and allows a VM in a
peered Spoke VNet to access it using the private DNS name
`web.demo.internal`.

The guide uses the **Azure Portal** for resource creation and
configuration. A few Linux commands are used only for
installing/verifying the web service and testing connectivity.

------------------------------------------------------------------------

## 1. Learning objectives

By completing this practical, you will learn how to:

-   Create Hub and Spoke virtual networks and subnets.
-   Create Linux VMs without public IP addresses for backend workloads.
-   Provide outbound connectivity to backend VMs using NAT Gateway.
-   Install Nginx using cloud-init Custom Data.
-   Create an Azure Standard Internal Load Balancer.
-   Configure a frontend IP, backend pool, health probe, and
    load-balancing rule.
-   Peer two VNets.
-   Create an Azure Private DNS Zone and an A record.
-   Link a VNet to a Private DNS Zone for name resolution.
-   Enable VM DNS auto-registration.
-   Test DNS resolution and HTTP connectivity from a VM in the peered
    VNet.

## 2. Architecture

### Resource inventory

  Component                Name                Configuration
  ------------------------ ------------------- ------------------------------------
  Resource group           `rg-privdns-demo`   Central India
  Hub VNet                 `vnet-hub`          `10.1.0.0/16`
  Hub subnet               `snet-web`          `10.1.1.0/24`
  Spoke VNet               `vnet-spoke`        `10.2.0.0/16`
  Spoke subnet             `snet-client`       `10.2.1.0/24`
  Backend VM 1             `vm-web-1`          No public IP
  Backend VM 2             `vm-web-2`          No public IP
  Client VM                `vm-client`         Public IP for demo SSH access
  NAT Gateway              `natgw-web`         Outbound access for backend subnet
  Internal Load Balancer   `ilb-web`           Standard, Internal
  ILB frontend             `fe-web`            `10.1.1.100`
  Backend pool             `bp-web`            Both backend VM NICs
  Health probe             `probe-http`        HTTP, port 80, path `/`
  Load-balancing rule      `rule-http`         TCP 80 → 80
  Private DNS Zone         `demo.internal`     Private DNS
  DNS A record             `web`               `10.1.1.100`
  Hub-to-Spoke peering     `hub-to-spoke`      VNet access enabled
  Spoke-to-Hub peering     `spoke-to-hub`      VNet access enabled

### Request flow

1.  `vm-client` requests the DNS name `web.demo.internal`.
2.  Azure DNS resolves the name to `10.1.1.100` because `vnet-spoke` is
    linked to the Private DNS Zone.
3.  Traffic crosses VNet peering from the Spoke VNet to the Hub VNet.
4.  The Internal Load Balancer checks backend health and forwards the
    request to a healthy backend VM.
5.  Nginx returns a page identifying the backend VM.

> **Important:** DNS resolution and network connectivity are separate.
> The Private DNS VNet link enables name resolution. VNet peering
> enables private IP connectivity. Both are required.

------------------------------------------------------------------------

## 3. Prerequisites and cost considerations

### Prerequisites

-   Azure subscription with permission to create networking and compute
    resources.
-   Access to [Azure Portal](https://portal.azure.com).
-   One resource group in a supported region.
-   SSH client for connecting to the client VM.
-   Basic Linux command knowledge.

### Cost considerations

This practical creates billable resources, including VMs, a NAT Gateway,
public IP resources, and a Standard Load Balancer. Charges can continue
while resources exist, even when you are not actively testing. Review
Azure pricing for your selected region and VM sizes before starting.
Delete the resource group after the practical.

For a production design, use private administration access such as Azure
Bastion or a secured management network rather than exposing SSH on a
public IP.

------------------------------------------------------------------------

## 4. Step 1 --- Create the Resource Group

1.  Sign in to [Azure Portal](https://portal.azure.com).
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Configure:
    -   Subscription: select your subscription.
    -   Resource group: `rg-privdns-demo`.
    -   Region: `Central India` (or use one consistent region for all
        resources).
5.  Select **Review + Create**.
6.  Select **Create**.

All resources in this demo will be placed in this resource group.

------------------------------------------------------------------------

## 5. Step 2 --- Create the Hub VNet

1.  Search for **Virtual networks**.
2.  Select **Create**.
3.  On the **Basics** tab:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `vnet-hub`.
    -   Region: `Central India`.
4.  Open **IP Addresses**.
5.  Set the address space to `10.1.0.0/16`.
6.  Add a subnet:
    -   Subnet name: `snet-web`.
    -   Starting address: `10.1.1.0`.
    -   Size: `/24`.
7.  Select **Review + Create**, then **Create**.

The Hub VNet hosts the backend web VMs and the Internal Load Balancer.

------------------------------------------------------------------------

## 6. Step 3 --- Create a NAT Gateway

The backend VMs will not have public IP addresses. They still need
outbound connectivity to retrieve packages such as Nginx during
provisioning. A NAT Gateway provides outbound connectivity for the
associated subnet.

### Create a public IP

1.  Search for **Public IP addresses**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `pip-natgw`.
    -   Region: `Central India`.
    -   SKU: `Standard`.
    -   Assignment: `Static`.
4.  Select **Review + Create**, then **Create**.

### Create the NAT Gateway

1.  Search for **NAT gateways**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-privdns-demo`.
    -   NAT Gateway name: `natgw-web`.
    -   Region: `Central India`.
    -   SKU: `Standard`.
    -   Availability zone: choose an option supported by your region and
        deployment.
4.  On the **Outbound IP** tab, associate the existing public IP
    `pip-natgw`.
5.  On the **Subnet** tab:
    -   Select `vnet-hub`.
    -   Select `snet-web`.
6.  Review and create the NAT Gateway.

> NAT Gateway supports outbound connections. It does not provide
> unsolicited inbound access to the backend VMs.

------------------------------------------------------------------------

## 7. Step 4 --- Create the two backend Linux VMs

Create two Ubuntu VMs in `vnet-hub`.

### VM 1

1.  Search for **Virtual machines** and select **Create** → **Azure
    virtual machine**.
2.  On the **Basics** tab, configure:
    -   Resource group: `rg-privdns-demo`.
    -   Virtual machine name: `vm-web-1`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS.
    -   Size: a suitable small test size, for example `Standard_B1s` if
        available.
    -   Authentication type: SSH public key.
    -   Username: `azureuser`.
3.  On the **Networking** tab:
    -   Virtual network: `vnet-hub`.
    -   Subnet: `snet-web`.
    -   Public IP: **None**.
    -   Configure the NIC/network security group so that HTTP traffic
        from the virtual network and Azure Load Balancer health probes
        is permitted.
    -   Do not open SSH to the internet on these backend VMs.
4.  On the **Advanced** tab, locate **Custom data** or **cloud-init**
    and paste:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from vm-web-1" > /var/www/html/index.html
  - systemctl enable --now nginx
```

5.  Select **Review + Create**, then **Create**.

### VM 2

Repeat the process with:

-   VM name: `vm-web-2`.
-   The same VNet and subnet.
-   No public IP.
-   The same VM size and authentication approach.

Use this Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from vm-web-2" > /var/www/html/index.html
  - systemctl enable --now nginx
```

### Verify backend setup

Use Azure Bastion or another approved private management method to
connect to each VM. Run:

``` bash
sudo systemctl status nginx
curl http://localhost
```

Expected response on VM 1:

``` text
Hello from vm-web-1
```

Expected response on VM 2:

``` text
Hello from vm-web-2
```

If cloud-init has not completed, inspect:

``` bash
sudo cat /var/log/cloud-init-output.log
```

------------------------------------------------------------------------

## 8. Step 5 --- Create the Internal Load Balancer

1.  Search for **Load balancers**.
2.  Select **Create**.
3.  On **Basics**, configure:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `ilb-web`.
    -   Region: `Central India`.
    -   SKU: `Standard`.
    -   Type: `Internal`.
4.  Configure the frontend IP:
    -   Frontend name: `fe-web`.
    -   Virtual network: `vnet-hub`.
    -   Subnet: `snet-web`.
    -   Assignment: `Static`.
    -   Private IP address: `10.1.1.100`.
5.  Create the Load Balancer.

### Add the backend pool

1.  Open `ilb-web`.
2.  Select **Backend pools**.
3.  Select **Add**.
4.  Name: `bp-web`.
5.  Choose the NIC-based backend pool configuration.
6.  Add the network interfaces belonging to:
    -   `vm-web-1`.
    -   `vm-web-2`.
7.  Save.

### Add the health probe

1.  Open **Health probes**.
2.  Select **Add**.
3.  Configure:
    -   Name: `probe-http`.
    -   Protocol: `HTTP`.
    -   Port: `80`.
    -   Path: `/`.
    -   Interval: `5` seconds, if available.
    -   Unhealthy threshold: `2`, if available.
4.  Save.

### Add the load-balancing rule

1.  Open **Load balancing rules**.
2.  Select **Add**.
3.  Configure:
    -   Name: `rule-http`.
    -   IP version: IPv4.
    -   Frontend IP address: `fe-web`.
    -   Backend pool: `bp-web`.
    -   Protocol: `TCP`.
    -   Frontend port: `80`.
    -   Backend port: `80`.
    -   Health probe: `probe-http`.
    -   Session persistence: `None`.
    -   Floating IP: `Disabled`.
4.  Save.

### Verify backend health

Open the Load Balancer's **Insights**, **Monitoring**, or backend health
view, depending on the portal experience. Confirm both backend instances
become healthy.

### NSG requirements

Review the effective NSG rules on the backend subnet/NICs. Ensure that:

  Source                Destination port Action
  ------------------- ------------------ --------
  VirtualNetwork                  TCP 80 Allow
  AzureLoadBalancer               TCP 80 Allow

Check rule priorities and ensure a higher-priority deny rule does not
block the traffic. The `VirtualNetwork` service tag includes traffic
from connected peered VNets where applicable.

------------------------------------------------------------------------

## 9. Step 6 --- Create the Spoke VNet

1.  Search for **Virtual networks**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `vnet-spoke`.
    -   Region: `Central India`.
4.  On **IP Addresses**, set address space to `10.2.0.0/16`.
5.  Add a subnet:
    -   Name: `snet-client`.
    -   Starting address: `10.2.1.0`.
    -   Size: `/24`.
6.  Review and create.

The Spoke VNet will host the client VM used to test DNS and application
connectivity.

------------------------------------------------------------------------

## 10. Step 7 --- Create the client VM

1.  Search for **Virtual machines** → **Create**.
2.  Configure:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `vm-client`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS.
    -   Size: a suitable small test size.
    -   Authentication: SSH public key.
    -   Username: `azureuser`.
3.  On the **Networking** tab:
    -   Virtual network: `vnet-spoke`.
    -   Subnet: `snet-client`.
    -   For this demo, assign a Standard public IP so you can SSH to the
        client VM.
4.  Configure a restrictive inbound SSH rule allowing only your trusted
    source IP, or use Azure Bastion instead.
5.  Review and create.

The client VM is the machine from which you will test
`web.demo.internal`.

------------------------------------------------------------------------

## 11. Step 8 --- Configure VNet Peering

VNet peering must be configured on both VNets.

### Hub to Spoke

1.  Open `vnet-hub`.
2.  Under **Settings**, select **Peerings**.
3.  Select **Add**.
4.  Configure:
    -   Peering link name: `hub-to-spoke`.
    -   Remote virtual network: `vnet-spoke`.
    -   Allow virtual network access: enabled.
5.  Leave gateway transit options disabled unless your design
    specifically requires them.
6.  Select **Add**.

### Spoke to Hub

If the portal has not automatically created the reverse peering:

1.  Open `vnet-spoke`.
2.  Select **Peerings** → **Add**.
3.  Configure:
    -   Peering link name: `spoke-to-hub`.
    -   Remote virtual network: `vnet-hub`.
    -   Allow virtual network access: enabled.
4.  Select **Add**.

Verify that both peering states show **Connected**.

> Peering does not automatically link a VNet to a Private DNS Zone. DNS
> linking is configured separately.

------------------------------------------------------------------------

## 12. Step 9 --- Create the Private DNS Zone

1.  Search for **Private DNS zones**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-privdns-demo`.
    -   Name: `demo.internal`.
4.  Select **Review + Create**, then **Create**.
5.  Open the new zone.

### Add the manual A record

1.  Open **Recordsets**.
2.  Select **Add**.
3.  Configure:
    -   Name: `web`.
    -   Type: `A`.
    -   TTL: `3600`.
    -   IP address: `10.1.1.100`.
4.  Save.

This creates:

``` text
web.demo.internal -> 10.1.1.100
```

The record points to the Internal Load Balancer frontend, not to either
backend VM.

------------------------------------------------------------------------

## 13. Step 10 --- Link the Spoke VNet to the Private DNS Zone

1.  Open the `demo.internal` Private DNS Zone.
2.  Select **Virtual network links**.
3.  Select **Add**.
4.  Configure:
    -   Link name: `link-spoke`.
    -   Virtual network: `vnet-spoke`.
    -   Enable auto registration: **Disabled**.
5.  Save.

This is a resolution-only link. VMs in the Spoke VNet can resolve names
in the zone, but their own VM records are not automatically registered
by this link.

------------------------------------------------------------------------

## 14. Step 11 --- Test DNS and application connectivity

Connect to `vm-client` using SSH. Find its public IP on the VM's
**Overview** page.

``` bash
ssh azureuser@CLIENT_PUBLIC_IP
```

### Test DNS resolution

``` bash
getent hosts web.demo.internal
```

Expected result:

``` text
10.1.1.100 web.demo.internal
```

You can also use:

``` bash
nslookup web.demo.internal
```

### Test HTTP access

``` bash
curl -v http://web.demo.internal
```

The response should identify one of the backend VMs:

``` text
Hello from vm-web-1
```

or:

``` text
Hello from vm-web-2
```

### Send multiple requests

``` bash
for i in $(seq 1 10); do
  curl -s http://web.demo.internal
done
```

You may see responses from both backend VMs. Azure Load Balancer
distributes traffic using a flow hash; it does not promise strict
round-robin alternation. Repeated requests from the same client can
continue to use the same backend depending on the flow.

------------------------------------------------------------------------

## 15. Step 12 --- Enable VM DNS auto-registration

Now enable automatic DNS registration for VMs in the Hub VNet.

1.  Open the `demo.internal` Private DNS Zone.
2.  Select **Virtual network links**.
3.  Select **Add**.
4.  Configure:
    -   Link name: `link-hub`.
    -   Virtual network: `vnet-hub`.
    -   Enable auto registration: **Enabled**.
5.  Save.
6.  Allow time for registration to appear.

Azure automatically maintains A records for supported VM NIC IP
addresses in the linked VNet.

Conceptual result:

  DNS record                 IP address        Record type
  -------------------------- ----------------- ------------------
  `web.demo.internal`        `10.1.1.100`      Manually created
  `vm-web-1.demo.internal`   VM 1 private IP   Auto-registered
  `vm-web-2.demo.internal`   VM 2 private IP   Auto-registered

### Important auto-registration rules

-   A VNet can have auto-registration enabled for only one Private DNS
    Zone.
-   A registration-enabled link also provides name resolution for that
    VNet.
-   Only supported VM NIC records are automatically registered.
-   Internal Load Balancer frontend addresses and Private Endpoint
    addresses are not automatically registered by this feature.
-   Auto-registered records are managed by Azure and should not be
    manually edited.

### Test auto-registered records

From `vm-client`:

``` bash
curl http://vm-web-1.demo.internal
curl http://vm-web-2.demo.internal
```

These names resolve directly to the VM private IP addresses and bypass
the Load Balancer.

Compare with:

``` bash
curl http://web.demo.internal
```

This name resolves to the ILB frontend and uses the backend pool.

------------------------------------------------------------------------

## 16. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             What to check
  ----------------------------------- -----------------------------------
  DNS name does not resolve           Confirm `vnet-spoke` is linked to
                                      `demo.internal`; verify the VM uses
                                      Azure-provided DNS if no custom DNS
                                      design is configured.

  DNS resolves but HTTP times out     Check both VNet peering states, NSG
                                      rules, routes, and backend health.

  Internal Load Balancer has no       Check the HTTP health probe, Nginx
  healthy backend                     status, backend pool membership,
                                      and NSGs.

  Only one backend responds           Check both backend instances are
                                      healthy. Flow hashing does not
                                      guarantee alternation.

  Nginx is not installed              Check NAT Gateway association,
                                      outbound connectivity, and
                                      cloud-init logs.

  VM auto-registration record is      Check that the Hub VNet link has
  missing                             auto-registration enabled and allow
                                      time for registration.
  -----------------------------------------------------------------------

Useful commands on a Linux VM:

``` bash
# Resolve the application name
nslookup web.demo.internal

# Resolve the name using the system resolver
getent hosts web.demo.internal

# Test HTTP connectivity
curl -v http://web.demo.internal

# Check local Nginx
curl http://localhost

# Check Nginx service
sudo systemctl status nginx

# Review cloud-init output
sudo cat /var/log/cloud-init-output.log
```

------------------------------------------------------------------------

## 17. Cleanup

To avoid ongoing charges:

1.  Open **Resource groups** in Azure Portal.
2.  Select `rg-privdns-demo`.
3.  Select **Delete resource group**.
4.  Enter `rg-privdns-demo` to confirm.
5.  Select **Delete**.

This removes the resources created in the demo resource group. Confirm
that you have no resources in the group that you need to retain before
deleting it.

------------------------------------------------------------------------

## 18. Teaching recap

  -----------------------------------------------------------------------
  Azure feature                       Purpose
  ----------------------------------- -----------------------------------
  Azure Private DNS Zone              Resolves private DNS names within
                                      linked VNets.

  VNet link                           Enables a VNet to resolve names in
                                      a Private DNS Zone.

  Auto-registration                   Automatically maintains supported
                                      VM DNS records.

  VNet peering                        Provides private IP connectivity
                                      between VNets.

  Internal Load Balancer              Distributes private application
                                      traffic across healthy backend
                                      instances.

  NAT Gateway                         Provides outbound internet
                                      connectivity for the associated
                                      subnet.
  -----------------------------------------------------------------------

### The key distinction to explain

**Private DNS Zone answers:**\
"What IP address belongs to `web.demo.internal`?"

**VNet Peering answers:**\
"How can my VM in the Spoke VNet reach that private IP in the Hub VNet?"

Both DNS resolution and network connectivity are required for the
complete scenario.

------------------------------------------------------------------------

## 19. Practical completion checklist

-   [ ] Create resource group.
-   [ ] Create Hub VNet and web subnet.
-   [ ] Create NAT Gateway and associate it with the Hub subnet.
-   [ ] Create `vm-web-1` and `vm-web-2`.
-   [ ] Install Nginx using Custom Data.
-   [ ] Create Internal Load Balancer and frontend IP.
-   [ ] Configure backend pool, health probe, and rule.
-   [ ] Create Spoke VNet and client VM.
-   [ ] Configure peering in both directions.
-   [ ] Create Private DNS Zone.
-   [ ] Create manual A record for `web`.
-   [ ] Link Spoke VNet to the DNS Zone.
-   [ ] Test DNS resolution from the client VM.
-   [ ] Test HTTP access through the Internal Load Balancer.
-   [ ] Enable Hub VNet auto-registration.
-   [ ] Test the automatically registered VM names.
-   [ ] Delete the demo resource group after completion.
