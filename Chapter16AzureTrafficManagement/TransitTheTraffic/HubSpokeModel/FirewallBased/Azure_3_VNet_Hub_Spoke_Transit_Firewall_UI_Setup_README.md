# Azure 3-VNet Hub-and-Spoke Transit Network

## UI-Based Setup Guide --- Azure Firewall as the Central Transit Gateway

This practical creates three Azure Virtual Networks:

-   **Hub VNet** --- contains Azure Firewall, which acts as the central
    transit point.
-   **Spoke 1 VNet** --- contains a workload VM.
-   **Spoke 2 VNet** --- contains a second workload VM.

The two spokes are peered to the hub. User-defined routes (UDRs) send
spoke-to-spoke traffic to Azure Firewall in the hub. Azure Firewall
inspects and allows the traffic according to firewall network rules,
then forwards it to the destination spoke.

> **Terminology note:** In this guide, "transit gateway" means the
> **central transit hub using Azure Firewall**. It is not the Azure VPN
> Gateway **gateway transit** feature. VPN Gateway gateway transit
> shares a VPN/ExpressRoute gateway with spokes for hybrid connectivity;
> it does not make ordinary VNet peering transitive by itself. See the
> Microsoft Learn references at the end.

------------------------------------------------------------------------

## 1. Learning objectives

By completing this practical, you will learn how to:

-   Build a three-VNet hub-and-spoke topology.
-   Deploy Azure Firewall in the hub VNet.
-   Peer both spoke VNets with the hub.
-   Understand why VNet peering is non-transitive.
-   Configure **Allow forwarded traffic** on the hub-spoke peerings.
-   Create route tables and UDRs for both spoke subnets.
-   Use the firewall private IP as the next hop.
-   Create Azure Firewall network rules to allow selected spoke-to-spoke
    traffic.
-   Test traffic through the hub firewall and inspect firewall logs.
-   Troubleshoot routing, NSGs, firewall policy, and connectivity.

## 2. Final architecture

### VNet and subnet plan

  --------------------------------------------------------------------------------------
  Network        Name            Address space   Subnet                  Subnet range
  -------------- --------------- --------------- ----------------------- ---------------
  Hub            `vnet-hub`      `10.0.0.0/16`   `AzureFirewallSubnet`   `10.0.1.0/26`

  Spoke 1        `vnet-spoke1`   `10.1.0.0/16`   `snet-workload1`        `10.1.1.0/24`

  Spoke 2        `vnet-spoke2`   `10.2.0.0/16`   `snet-workload2`        `10.2.1.0/24`
  --------------------------------------------------------------------------------------

### Resources

  ------------------------------------------------------------------------
  Resource                Name                     Purpose
  ----------------------- ------------------------ -----------------------
  Resource group          `rg-hub-spoke-transit`   Holds the demo
                                                   resources

  Hub VNet                `vnet-hub`               Central transit network

  Spoke 1 VNet            `vnet-spoke1`            First workload network

  Spoke 2 VNet            `vnet-spoke2`            Second workload network

  Azure Firewall          `azfw-hub`               Central inspection and
                                                   transit

  Firewall public IP      `pip-azfw-hub`           Public IP required by
                                                   Azure Firewall

  Firewall policy         `afwp-hub`               Network rule policy

  VM 1                    `vm-spoke1`              Client/source workload

  VM 2                    `vm-spoke2`              Web/destination
                                                   workload

  Hub-to-Spoke 1 peering  `hub-to-spoke1`          Hub ↔ Spoke 1

  Hub-to-Spoke 2 peering  `hub-to-spoke2`          Hub ↔ Spoke 2

  Route table 1           `rt-spoke1`              Routes Spoke 1 traffic
                                                   to Spoke 2 through
                                                   firewall

  Route table 2           `rt-spoke2`              Routes return traffic
                                                   through firewall
  ------------------------------------------------------------------------

### Architecture diagram

``` text
                         AZURE
        +---------------------------------------------+
        |                                             |
        |               HUB VNET                      |
        |              10.0.0.0/16                    |
        |                                             |
        |   AzureFirewallSubnet 10.0.1.0/26           |
        |       +-------------------------+           |
        |       | Azure Firewall          |           |
        |       | azfw-hub                |           |
        |       | Private IP: 10.0.1.4    |           |
        |       +------------+------------+           |
        |                    |                        |
        +--------------------+------------------------+
                             |
                 VNet peering (both sides)
                    /                  \
                   /                    \
     +------------v----------+  +--------v-------------+
     | SPOKE 1 VNET          |  | SPOKE 2 VNET          |
     | 10.1.0.0/16           |  | 10.2.0.0/16           |
     |                       |  |                      |
     | snet-workload1        |  | snet-workload2       |
     | 10.1.1.0/24           |  | 10.2.1.0/24          |
     |                       |  |                      |
     | VM: vm-spoke1         |  | VM: vm-spoke2        |
     | 10.1.1.4              |  | 10.2.1.4             |
     |                       |  | Nginx : TCP 80       |
     +-----------------------+  +----------------------+

 Traffic from Spoke 1 to Spoke 2:
 VM1 -> UDR -> Azure Firewall -> Hub/Spoke peering -> VM2
 Return traffic:
 VM2 -> UDR -> Azure Firewall -> Hub/Spoke peering -> VM1
```

> The private IP `10.0.1.4` and VM IPs above are examples. Record the
> actual addresses allocated in your deployment and use those values in
> the UDRs and firewall rules.

------------------------------------------------------------------------

## 3. Important concept: Peering is non-transitive

If Spoke 1 is peered with Hub, and Spoke 2 is peered with Hub, that does
**not** automatically create Spoke 1 ↔ Spoke 2 connectivity through the
hub.

``` text
Spoke 1  <---- peering ---->  Hub  <---- peering ---->  Spoke 2

No automatic transitive route:
Spoke 1  ----------------X---------------->  Spoke 2
```

To route traffic through a central hub appliance, this practical uses:

1.  Azure Firewall as the transit appliance.
2.  `Allow forwarded traffic` on the required VNet peerings.
3.  UDRs on both spoke subnets with the firewall private IP as next hop.
4.  Azure Firewall network rules that permit the required traffic.

Microsoft documents this hub-and-spoke/NVA routing pattern. See the
references at the end.

------------------------------------------------------------------------

## 4. Prerequisites and cost warning

### Prerequisites

-   Azure subscription with permission to create VNets, VMs, public IPs,
    Azure Firewall, Firewall Policy, peerings, and route tables.
-   Access to [Azure Portal](https://portal.azure.com).
-   A browser and SSH client.
-   Basic Linux command knowledge.

### Cost warning

**Azure Firewall is a billable service and can be a significant cost for
a short lab.** Public IPs, VM compute, disks, and data processing can
also incur charges. Check current regional pricing before deployment.
Create the firewall only when ready to run the practical and delete the
resource group after testing.

For a simpler low-cost learning exercise, you can demonstrate basic
hub-spoke peering without Azure Firewall, but that will not demonstrate
centralized transit inspection or spoke-to-spoke forwarding through a
firewall.

------------------------------------------------------------------------

## 5. Step 1 --- Create the Resource Group

1.  Open [Azure Portal](https://portal.azure.com).
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Region: choose one region for this single-region lab, for
        example `Central India`.
5.  Select **Review + Create** → **Create**.

For this demo, place all three VNets and the firewall in the same Azure
region to keep the topology straightforward.

------------------------------------------------------------------------

## 6. Step 2 --- Create the Hub VNet

1.  Search **Virtual networks** → **Create**.
2.  On **Basics**:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `vnet-hub`.
    -   Region: `Central India`.
3.  On **IP Addresses**:
    -   Address space: `10.0.0.0/16`.
4.  Add a subnet:
    -   Name: `AzureFirewallSubnet` (exact name required).
    -   Address range: `10.0.1.0/26`.
5.  Review and create.

**Important:** The Azure Firewall subnet must be named exactly
`AzureFirewallSubnet`. Use at least `/26` for this lab and to align with
current Azure Firewall subnet requirements. Do not place VMs in this
subnet.

------------------------------------------------------------------------

## 7. Step 3 --- Create Spoke 1 VNet

1.  Search **Virtual networks** → **Create**.
2.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `vnet-spoke1`.
    -   Region: `Central India`.
3.  Address space: `10.1.0.0/16`.
4.  Add subnet:
    -   Name: `snet-workload1`.
    -   Range: `10.1.1.0/24`.
5.  Review and create.

## 8. Step 4 --- Create Spoke 2 VNet

1.  Search **Virtual networks** → **Create**.
2.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `vnet-spoke2`.
    -   Region: `Central India`.
3.  Address space: `10.2.0.0/16`.
4.  Add subnet:
    -   Name: `snet-workload2`.
    -   Range: `10.2.1.0/24`.
5.  Review and create.

Ensure the three VNet address spaces do not overlap.

------------------------------------------------------------------------

## 9. Step 5 --- Create the Azure Firewall Policy

1.  Search for **Firewall policies**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `afwp-hub`.
    -   Region: `Central India`.
    -   Policy tier: choose a tier supported by the Azure Firewall SKU
        selected for the lab.
4.  Select **Review + Create** → **Create**.

The policy will hold the network rule that allows the test traffic from
Spoke 1 to Spoke 2.

------------------------------------------------------------------------

## 10. Step 6 --- Create Azure Firewall in the Hub

1.  Search for **Firewalls**.
2.  Select **Create**.
3.  On **Basics**, configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Firewall name: `azfw-hub`.
    -   Region: `Central India`.
    -   Availability zone: select the option appropriate for your region
        and subscription.
    -   Firewall SKU: select a tier supported in your region, for
        example Standard for this demonstration.
    -   Firewall management: choose the standard virtual network
        deployment option.
    -   Firewall policy: `afwp-hub`.
4.  On **Virtual network**:
    -   Select `vnet-hub`.
    -   Select the existing `AzureFirewallSubnet`.
5.  On **Public IP**:
    -   Create a new Standard static public IP.
    -   Name: `pip-azfw-hub`.
6.  Review and create.

Wait for the firewall deployment to complete. This can take several
minutes.

### Record the Firewall private IP

1.  Open `azfw-hub`.
2.  Open **Overview** or **Firewall** configuration.
3.  Find the private IP address associated with the firewall.
4.  Record it.

For the sample configuration below, we use `10.0.1.4`. Replace this with
the actual firewall private IP shown in your deployment.

------------------------------------------------------------------------

## 11. Step 7 --- Create the two spoke VMs

Create one Ubuntu VM in each spoke. For this lab, the VMs do not need
public IPs. Use Azure Bastion or another approved private administration
method to connect. If you use a temporary public IP for SSH, restrict
SSH to your trusted source IP and remove it after the lab.

### VM in Spoke 1

1.  Search **Virtual machines** → **Create**.
2.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `vm-spoke1`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS or a supported Ubuntu LTS image.
    -   Authentication: SSH public key.
    -   Username: `azureuser`.
3.  Networking:
    -   VNet: `vnet-spoke1`.
    -   Subnet: `snet-workload1`.
    -   Public IP: None (recommended).
4.  Advanced → Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - curl
  - netcat-openbsd
runcmd:
  - echo "Spoke 1 client VM" > /tmp/lab-info.txt
```

5.  Review and create.

### VM in Spoke 2

Repeat with: - Name: `vm-spoke2`. - VNet: `vnet-spoke2`. - Subnet:
`snet-workload2`. - Public IP: None.

Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
  - curl
  - netcat-openbsd
runcmd:
  - echo "Hello from Spoke 2 through Azure Firewall" > /var/www/html/index.html
  - systemctl enable --now nginx
```

Record the private IP address of each VM from its NIC or VM Overview
page. The examples used later are: - `vm-spoke1`: `10.1.1.4` -
`vm-spoke2`: `10.2.1.4`

Replace them with the actual IPs.

------------------------------------------------------------------------

## 12. Step 8 --- Configure Hub-to-Spoke Peerings

Create peering in both directions for each VNet pair.

### Hub to Spoke 1

1.  Open `vnet-hub`.
2.  Select **Peerings** → **Add**.
3.  Configure:
    -   Peering name: `hub-to-spoke1`.
    -   Remote VNet: `vnet-spoke1`.
    -   Allow virtual network access: Enabled.
    -   Allow forwarded traffic from the remote VNet: Enabled where the
        portal exposes this setting.
    -   Allow gateway transit: Disabled (no VPN/ExpressRoute gateway in
        this firewall-only lab).
4.  Add.

### Spoke 1 to Hub

1.  Open `vnet-spoke1` → **Peerings** → **Add**.
2.  Configure:
    -   Peering name: `spoke1-to-hub`.
    -   Remote VNet: `vnet-hub`.
    -   Allow virtual network access: Enabled.
    -   Allow forwarded traffic: Enabled.
    -   Use remote gateways: Disabled.
3.  Add.

Repeat the same process for Spoke 2:

-   Hub side peering: `hub-to-spoke2`.
-   Spoke side peering: `spoke2-to-hub`.

Ensure both directions of both peering relationships show **Connected**.

> The key setting for this firewall transit design is allowing forwarded
> traffic through the peerings. Gateway transit and Use remote gateways
> are VPN/ExpressRoute gateway-sharing settings and are not used in this
> Azure Firewall-only lab.

------------------------------------------------------------------------

## 13. Step 9 --- Add an Azure Firewall Network Rule

The firewall must explicitly allow the test traffic.

1.  Open **Firewall policies** → `afwp-hub`.
2.  Select **Network rule collections**.
3.  Select **Add a network rule collection**.
4.  Configure:
    -   Name: `allow-spoke1-to-spoke2`.
    -   Priority: `100` (or an unused priority).
    -   Action: `Allow`.
5.  Add a rule:
    -   Rule name: `allow-http-from-spoke1`.
    -   Source type: IP addresses.
    -   Source: `10.1.0.0/16` (or restrict to the VM IP `10.1.1.4`).
    -   Destination type: IP addresses.
    -   Destination: `10.2.1.4` (replace with the actual Spoke 2 VM IP).
    -   Protocol: TCP.
    -   Destination port: `80`.
6.  Save the rule collection.

This allows HTTP from Spoke 1 to the Nginx VM in Spoke 2. Add a
reverse-direction rule only if you also want Spoke 2 to initiate new
HTTP connections to Spoke 1.

Azure Firewall is stateful, so response packets for an allowed
connection are tracked. The return network path must still be routed
correctly.

------------------------------------------------------------------------

## 14. Step 10 --- Create the Spoke 1 Route Table

The route table forces traffic destined for Spoke 2 through Azure
Firewall.

1.  Search **Route tables**.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-hub-spoke-transit`.
    -   Name: `rt-spoke1`.
    -   Region: `Central India`.
    -   Propagate gateway routes: No (not needed for this firewall-only
        lab).
4.  Create the route table.
5.  Open `rt-spoke1` → **Routes** → **Add**.
6.  Configure:
    -   Route name: `to-spoke2-via-firewall`.
    -   Destination type: IP addresses.
    -   Destination CIDR: `10.2.0.0/16`.
    -   Next hop type: Virtual appliance.
    -   Next hop address: actual Azure Firewall private IP (example
        `10.0.1.4`).
7.  Save.
8.  Open **Subnets** → **Associate**.
9.  Select:
    -   VNet: `vnet-spoke1`.
    -   Subnet: `snet-workload1`.
10. Save.

------------------------------------------------------------------------

## 15. Step 11 --- Create the Spoke 2 Route Table

The return route must also send traffic to Spoke 1 through the firewall.

1.  Search **Route tables** → **Create**.
2.  Configure:
    -   Name: `rt-spoke2`.
    -   Resource group: `rg-hub-spoke-transit`.
    -   Region: `Central India`.
    -   Propagate gateway routes: No.
3.  Create the route table.
4.  Add a route:
    -   Route name: `to-spoke1-via-firewall`.
    -   Destination CIDR: `10.1.0.0/16`.
    -   Next hop type: Virtual appliance.
    -   Next hop address: actual Azure Firewall private IP (example
        `10.0.1.4`).
5.  Save.
6.  Associate the route table with:
    -   VNet: `vnet-spoke2`.
    -   Subnet: `snet-workload2`.

### Routing summary

  Route table   Destination     Next hop
  ------------- --------------- ---------------------------
  `rt-spoke1`   `10.2.0.0/16`   Azure Firewall private IP
  `rt-spoke2`   `10.1.0.0/16`   Azure Firewall private IP

Both directions are important. If the return route bypasses the
firewall, traffic may fail because the forward and return paths are
asymmetric.

------------------------------------------------------------------------

## 16. Step 12 --- Verify NSG Rules

Review the NSGs associated with the spoke subnets or VM NICs.

For the test flow, ensure: - Spoke 1 allows outbound TCP 80 to the Spoke
2 VM or its subnet. - Spoke 2 allows inbound TCP 80 from the expected
source range. - No higher-priority deny rule blocks the traffic. - The
hub firewall subnet is not associated with a custom NSG unless the Azure
Firewall documentation explicitly supports the intended configuration.

Azure Firewall network rules and NSGs are separate controls. The traffic
must be allowed by both the firewall policy and the relevant NSGs.

------------------------------------------------------------------------

## 17. Step 13 --- Test Spoke-to-Spoke Traffic Through the Hub

Connect to `vm-spoke1` using Bastion or your private management method.

Run:

``` bash
curl -v http://10.2.1.4
```

Replace `10.2.1.4` with the actual private IP of `vm-spoke2`.

Expected response:

``` text
Hello from Spoke 2 through Azure Firewall
```

You can also test TCP port 80:

``` bash
nc -vz 10.2.1.4 80
```

Expected: TCP connection succeeds.

### Verify the traffic path

The intended route is:

``` text
vm-spoke1
   |
   | Destination 10.2.0.0/16
   v
UDR rt-spoke1
   |
   | Next hop: Virtual appliance
   v
Azure Firewall (Hub)
   |
   | Firewall network rule allows TCP 80
   v
Hub-to-Spoke 2 peering
   |
   v
vm-spoke2 (Nginx)
```

Return traffic follows the corresponding route table on Spoke 2 and
passes through the firewall.

------------------------------------------------------------------------

## 18. Step 14 --- Demonstrate firewall inspection and logs

1.  Open Azure Firewall `azfw-hub`.
2.  Open **Monitoring** or **Diagnostic settings**.
3.  Configure diagnostic settings to send supported firewall logs to a
    Log Analytics workspace.
4.  Select the relevant Azure Firewall network rule and flow log
    categories offered by the portal.
5.  Save the diagnostic setting.
6.  Generate traffic again from `vm-spoke1`:

``` bash
curl http://10.2.1.4
```

7.  Open the Log Analytics workspace and query the relevant Azure
    Firewall log tables.

Depending on the diagnostic destination and log format, the available
table names can differ. Check the tables populated by your diagnostic
setting before running a query. Firewall Policy rule collection logs and
network rule logs can help show which rule matched the test flow.

------------------------------------------------------------------------

## 19. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             What to check
  ----------------------------------- -----------------------------------
  Spoke 1 cannot reach Spoke 2        Both peerings Connected, UDR
                                      association, firewall IP, firewall
                                      network rule, NSGs

  Traffic bypasses firewall           Check effective routes on the
                                      source VM NIC and confirm the UDR
                                      destination prefix

  Firewall denies traffic             Verify rule collection priority,
                                      source, destination, protocol,
                                      port, and policy association

  Request times out                   Verify Nginx is running, TCP 80 is
                                      allowed, both route tables are
                                      associated, and return route is
                                      present

  Peering is disconnected             Verify both directions and remote
                                      VNet selection

  Next hop is not the firewall        Check the route table association
                                      and effective routes

  VM cannot install packages          Check outbound connectivity design;
                                      this lab's focus is spoke-to-spoke
                                      transit, not internet egress

  Logs are missing                    Verify diagnostic settings,
                                      workspace destination, selected
                                      categories, and time for ingestion
  -----------------------------------------------------------------------

Useful commands on the VMs:

``` bash
# On Spoke 2: verify Nginx
sudo systemctl status nginx
curl http://localhost

# On Spoke 1: test destination
curl -v http://10.2.1.4
nc -vz 10.2.1.4 80
```

In Azure Portal, inspect: - VM → Networking → effective security rules
(where available). - VM NIC → Effective routes. - VNet → Peerings →
peering state. - Route table → Routes and Subnets. - Azure Firewall →
Logs / Diagnostic settings.

------------------------------------------------------------------------

## 20. Important distinction: Azure Firewall transit vs VPN Gateway transit

These are different Azure networking features.

  -----------------------------------------------------------------------
  Topic                   Azure Firewall transit  VPN Gateway gateway
                          (this practical)        transit
  ----------------------- ----------------------- -----------------------
  Main purpose            Centralized inspection  Share a hub
                          and routing between     VPN/ExpressRoute
                          networks                gateway with spokes

  Main component          Azure Firewall or       Azure VPN Gateway or
                          another NVA             ExpressRoute Gateway

  Spoke routing           UDRs point to firewall  Peering uses Allow
                          private IP              gateway transit / Use
                                                  remote gateways

  Typical scenario        Spoke-to-spoke          Spokes reaching
                          inspection and          on-premises through a
                          controlled routing      shared hub gateway

  Does peering become     No; UDRs and forwarding No; gateway routes are
  transitive              appliance are           shared for gateway
  automatically?          configured              connectivity
  -----------------------------------------------------------------------

If your intended lab is specifically **VPN Gateway gateway transit**,
the design is different: - Create `GatewaySubnet` in the hub. - Deploy
an Azure VPN Gateway in the hub. - On hub-to-spoke peering, enable
**Allow gateway transit**. - On each spoke-to-hub peering, enable **Use
remote gateways**. - A remote VPN site or on-premises network is needed
to demonstrate actual hybrid connectivity.

Do not treat the VPN gateway transit feature as a generic spoke-to-spoke
router. Microsoft recommends an NVA/firewall routing pattern for
controlled spoke-to-spoke traffic through a hub.

------------------------------------------------------------------------

## 21. Cleanup

Azure Firewall is billed while deployed. Delete the resources when the
demo is complete.

1.  Open **Resource groups**.
2.  Select `rg-hub-spoke-transit`.
3.  Review the resources and confirm there is nothing you need to
    retain.
4.  Select **Delete resource group**.
5.  Enter the resource group name and confirm.

This removes the firewall, public IP, policy, VMs, disks, VNets,
peerings, and route tables created in the resource group.

------------------------------------------------------------------------

## 22. Teaching recap

  -----------------------------------------------------------------------
  Azure feature                       What it does
  ----------------------------------- -----------------------------------
  Hub VNet                            Central shared network

  Spoke VNet                          Isolated workload network

  VNet Peering                        Private connectivity between two
                                      VNets

  Azure Firewall                      Central traffic inspection and
                                      forwarding

  Allow forwarded traffic             Permits traffic forwarded by an
                                      appliance through peering

  UDR                                 Sends selected destination prefixes
                                      to a chosen next hop

  Virtual appliance next hop          Routes traffic to Azure Firewall's
                                      private IP

  Network rule                        Allows or denies traffic based on
                                      source, destination, protocol, and
                                      port
  -----------------------------------------------------------------------

### The most important concept

**Spoke 1 → UDR → Azure Firewall in Hub → Hub/Spoke peering → Spoke 2**

VNet peering alone is not transitive. The firewall, forwarded-traffic
peering settings, and UDRs create the controlled transit path.

------------------------------------------------------------------------

## 23. Practical completion checklist

-   [ ] Create `rg-hub-spoke-transit`.
-   [ ] Create `vnet-hub` and `AzureFirewallSubnet`.
-   [ ] Create `vnet-spoke1` and `snet-workload1`.
-   [ ] Create `vnet-spoke2` and `snet-workload2`.
-   [ ] Create Azure Firewall Policy.
-   [ ] Deploy Azure Firewall in the hub.
-   [ ] Record the firewall private IP.
-   [ ] Deploy `vm-spoke1`.
-   [ ] Deploy `vm-spoke2` with Nginx.
-   [ ] Configure hub-to-spoke1 and spoke1-to-hub peering.
-   [ ] Configure hub-to-spoke2 and spoke2-to-hub peering.
-   [ ] Enable forwarded traffic on the required peering settings.
-   [ ] Add an Azure Firewall network rule for TCP 80.
-   [ ] Create `rt-spoke1` and its route to Spoke 2 through the
    firewall.
-   [ ] Associate `rt-spoke1` with `snet-workload1`.
-   [ ] Create `rt-spoke2` and its route to Spoke 1 through the
    firewall.
-   [ ] Associate `rt-spoke2` with `snet-workload2`.
-   [ ] Verify NSG rules.
-   [ ] Test HTTP from Spoke 1 to Spoke 2.
-   [ ] Inspect effective routes and firewall logs.
-   [ ] Delete the resource group after the practical.

------------------------------------------------------------------------

## 24. Microsoft documentation

-   [Hub-and-spoke network topology in
    Azure](https://learn.microsoft.com/azure/networking/design-guide/hub-spoke)
-   [Virtual network connectivity options and spoke-to-spoke
    communication](https://learn.microsoft.com/azure/architecture/reference-architectures/hybrid-networking/virtual-network-peering)
-   [Create and configure Azure virtual network
    peering](https://learn.microsoft.com/azure/virtual-network/virtual-network-manage-peering)
-   [Azure Firewall
    documentation](https://learn.microsoft.com/azure/firewall/)
-   [Azure Firewall subnet
    requirements](https://learn.microsoft.com/azure/firewall/firewall-faq)
