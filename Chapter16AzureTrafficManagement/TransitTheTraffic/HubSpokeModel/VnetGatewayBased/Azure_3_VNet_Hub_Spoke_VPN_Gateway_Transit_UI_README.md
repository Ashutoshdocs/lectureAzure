# Azure 3-VNet Hub-and-Spoke Using VPN Gateway Transit (Azure Portal UI)

## 1. Lab objective

Build a three-VNet hub-and-spoke network using an **Azure VPN Gateway**
in the hub VNet. Configure VNet peering so both spoke VNets can use the
hub's VPN gateway through **gateway transit**.

This lab demonstrates: - A VPN Gateway deployed in the hub VNet. -
Hub-to-spoke VNet peering. - **Allow gateway transit** on the hub-side
peering. - **Use remote gateways** on each spoke-side peering. - How
gateway routes can be learned by spoke VMs. - How to validate effective
routes in the Azure Portal.

> **Important distinction:** VPN gateway transit allows spoke VNets to
> use the hub VPN gateway to reach networks connected to that gateway
> (for example, an on-premises network over Site-to-Site VPN or
> Point-to-Site VPN). It does **not** make VNet peering transitive and
> does not automatically route Spoke1-to-Spoke2 traffic through the hub.
> For spoke-to-spoke communication, use direct peering or a network
> virtual appliance/Azure Firewall with appropriate UDRs.

## 2. Architecture

``` text
                     On-premises network (optional)
                         192.168.100.0/24
                                |
                       Site-to-Site VPN tunnel
                                |
                         Azure VPN Gateway
                         (GatewaySubnet)
                                |
                 +--------------+--------------+
                 |          HUB VNET            |
                 |        10.0.0.0/16           |
                 |                              |
                 |  GatewaySubnet 10.0.255.0/27 |
                 |  VPN Gateway                 |
                 +--------------+--------------+
                                |
                  VNet peering / gateway transit
                      /                     \
                     /                       \
       +------------+----------+  +-----------+-----------+
       |       SPOKE 1          |  |       SPOKE 2         |
       |     10.1.0.0/16        |  |     10.2.0.0/16       |
       |                        |  |                       |
       | snet-workload          |  | snet-workload         |
       | 10.1.1.0/24            |  | 10.2.1.0/24           |
       | vm-spoke1              |  | vm-spoke2             |
       +------------------------+  +-----------------------+

   Hub peering: Allow gateway transit = Enabled
   Spoke peerings: Use remote gateways = Enabled
```

The on-premises network and VPN tunnel are optional for creating the
VNet gateway transit topology, but they are required to demonstrate
actual access to a remote/on-premises network through the gateway. This
README creates the Azure VNets, gateway, peerings, and test VMs; the
remote VPN device configuration is a separate prerequisite.

## 3. Address plan

  Resource                       Address space / subnet
  ------------------------------ ------------------------
  `vnet-hub`                     `10.0.0.0/16`
  `GatewaySubnet`                `10.0.255.0/27`
  `vnet-spoke1`                  `10.1.0.0/16`
  `snet-workload` in Spoke1      `10.1.1.0/24`
  `vnet-spoke2`                  `10.2.0.0/16`
  `snet-workload` in Spoke2      `10.2.1.0/24`
  Optional on-premises network   `192.168.100.0/24`

Use non-overlapping address spaces. The on-premises address range must
not overlap with any Azure VNet range.

## 4. Prerequisites and cost warning

-   An Azure subscription with permission to create VNets, public IPs,
    VPN gateways, VMs, and peerings.
-   Choose one Azure region for all three VNets and the VPN Gateway for
    this basic lab.
-   A VPN Gateway can take a significant amount of time to deploy (often
    30--45 minutes or more).
-   VPN Gateway, public IP, and VMs are billable. Delete the lab
    resources after testing.
-   For a real Site-to-Site VPN, you need a supported on-premises VPN
    device or a separately configured VPN appliance, its public IP, and
    the required VPN parameters.

## 5. Create the resource group

1.  Open **Azure Portal**: https://portal.azure.com
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Subscription: select your lab subscription.
5.  Resource group: `rg-vnet-gateway-transit`.
6.  Region: choose a region, for example **Central India**.
7.  Select **Review + create** → **Create**.

## 6. Create the Hub VNet

1.  Search for **Virtual networks** → **Create**.
2.  Basics:
    -   Resource group: `rg-vnet-gateway-transit`
    -   Name: `vnet-hub`
    -   Region: same region selected above.
3.  IP addresses:
    -   IPv4 address space: `10.0.0.0/16`
    -   Add a subnet named exactly `GatewaySubnet`.
    -   Subnet range: `10.0.255.0/27`.
4.  Review + create → Create.

**Important:** The subnet name must be exactly `GatewaySubnet`. Do not
associate an NSG or route table with this subnet for this basic lab.

## 7. Create Spoke1 VNet

1.  Virtual networks → Create.
2.  Resource group: `rg-vnet-gateway-transit`.
3.  Name: `vnet-spoke1`.
4.  Region: same region.
5.  Address space: `10.1.0.0/16`.
6.  Create subnet:
    -   Name: `snet-workload`
    -   Range: `10.1.1.0/24`.
7.  Review + create → Create.

## 8. Create Spoke2 VNet

Repeat the process:

-   Name: `vnet-spoke2`
-   Address space: `10.2.0.0/16`
-   Subnet: `snet-workload`
-   Subnet range: `10.2.1.0/24`
-   Same resource group and region.

## 9. Create the VPN Gateway in the Hub

1.  Search for **Virtual network gateways**.
2.  Select **Create**.
3.  Configure:
    -   Name: `vpngw-hub`
    -   Region: same region as `vnet-hub`
    -   Gateway type: **VPN**
    -   VPN type: **Route-based**
    -   SKU: choose a supported lab SKU, such as `VpnGw1` (availability
        and pricing vary by region)
    -   Generation: select a generation supported by the chosen SKU.
    -   Virtual network: `vnet-hub`
    -   Public IP address: **Create new**
    -   Public IP name: `pip-vpngw-hub`
    -   Active-active mode: **Disabled** for this basic lab
    -   Configure BGP: **Disabled** unless your lab specifically
        requires BGP.
4.  Review + create → Create.
5.  Wait until deployment completes. Open the gateway resource and
    confirm **Provisioning state: Succeeded**.

Do not create a separate subnet named `GatewaySubnet` in the spokes.
Only the hub requires it for this topology.

## 10. Create Hub-to-Spoke1 peering (gateway transit enabled)

1.  Open `vnet-hub`.
2.  Under **Settings**, select **Peerings** → **Add**.
3.  Configure:
    -   Peering link name: `peer-hub-to-spoke1`
    -   Virtual network: `vnet-spoke1`
    -   Allow `vnet-spoke1` to access `vnet-hub`: **Enabled**
    -   Allow forwarded traffic from `vnet-spoke1` to `vnet-hub`: enable
        only if required by your design; for this gateway-transit lab,
        enable it for consistency.
    -   Allow gateway transit: **Enabled**
    -   Use remote gateways: **Disabled** on the hub side.
4.  Select **Add**.

Now open `vnet-spoke1` → Peerings → Add:

-   Peering link name: `peer-spoke1-to-hub`
-   Virtual network: `vnet-hub`
-   Allow `vnet-hub` to access `vnet-spoke1`: **Enabled**
-   Allow forwarded traffic from `vnet-hub` to `vnet-spoke1`: enable if
    required by your design.
-   Allow gateway transit: **Disabled**
-   Use remote gateways: **Enabled**
-   Add the peering.

## 11. Create Hub-to-Spoke2 peering (gateway transit enabled)

Repeat the same pattern for Spoke2.

On `vnet-hub` → Peerings → Add:

-   Peering name: `peer-hub-to-spoke2`
-   Remote VNet: `vnet-spoke2`
-   Allow virtual network access: **Enabled**
-   Allow forwarded traffic: enable if required by your design.
-   Allow gateway transit: **Enabled**
-   Use remote gateways: **Disabled**

On `vnet-spoke2` → Peerings → Add:

-   Peering name: `peer-spoke2-to-hub`
-   Remote VNet: `vnet-hub`
-   Allow virtual network access: **Enabled**
-   Allow forwarded traffic: enable if required by your design.
-   Allow gateway transit: **Disabled**
-   Use remote gateways: **Enabled**

### Peering settings summary

  -----------------------------------------------------------------------
  Peering side    Allow VNet access      Allow gateway         Use remote
                                               transit           gateways
  -------------- ------------------ ------------------ ------------------
  Hub → Spoke1              Enabled            Enabled           Disabled

  Spoke1 → Hub              Enabled           Disabled            Enabled

  Hub → Spoke2              Enabled            Enabled           Disabled

  Spoke2 → Hub              Enabled           Disabled            Enabled
  -----------------------------------------------------------------------

A VNet can use only one remote gateway. A spoke configured to use a
remote gateway cannot also have its own gateway. Ensure the hub gateway
exists and is provisioned before enabling remote gateway use on the
spokes.

## 12. Create test VMs

Create one Ubuntu VM in each spoke to inspect routes and test
connectivity.

### VM in Spoke1

1.  Search for **Virtual machines** → Create → Azure virtual machine.
2.  Resource group: `rg-vnet-gateway-transit`.
3.  Name: `vm-spoke1`.
4.  Region: same region.
5.  Image: Ubuntu Server 24.04 LTS (or another supported Ubuntu image).
6.  Size: choose a small lab size available in your subscription.
7.  Authentication: SSH public key.
8.  Networking:
    -   Virtual network: `vnet-spoke1`
    -   Subnet: `snet-workload`
    -   Public IP: None for a private-only lab, or create one
        temporarily for SSH access.
    -   Configure NSG to permit only the administration and test traffic
        you need.
9.  Review + create → Create.

### VM in Spoke2

Repeat with: - Name: `vm-spoke2` - VNet: `vnet-spoke2` - Subnet:
`snet-workload`

For private-only VMs, use Azure Bastion, a jump host, or another
approved management path. Do not open SSH to the entire internet for a
teaching lab.

## 13. Validate peering and gateway transit

### Check peering state

For each VNet: 1. Open **Virtual networks** → select the VNet →
**Peerings**. 2. Confirm the relevant peering state is **Connected**. 3.
Confirm gateway transit is enabled on both hub-to-spoke peerings. 4.
Confirm use remote gateways is enabled on both spoke-to-hub peerings.

### Check effective routes on each VM NIC

1.  Open **Virtual machines** → `vm-spoke1`.
2.  Select **Networking** → open the network interface.
3.  Under **Help**, select **Effective routes** (portal wording may
    vary).
4.  Review routes learned from the virtual network gateway.
5.  Repeat for `vm-spoke2`.

The gateway transit peering setting makes the hub gateway available to
the spokes. A route to an on-premises prefix will only appear when that
prefix is actually advertised/configured through the VPN connection (for
example, through a working Site-to-Site VPN or BGP).

## 14. Optional: connect an on-premises network

To prove that a spoke VM can reach an on-premises network through the
hub VPN Gateway, establish a Site-to-Site VPN:

1.  Identify the on-premises VPN device public IP.
2.  Create an Azure **Local network gateway**:
    -   Name: `lng-onprem`
    -   IP address: public IP of the on-premises VPN device
    -   Address space: `192.168.100.0/24` (replace with the real
        on-premises prefixes).
3.  Open `vpngw-hub` → **Connections** → Add.
4.  Connection type: **Site-to-site (IPsec)**.
5.  Select the hub VPN Gateway and `lng-onprem`.
6.  Configure a strong shared key and matching IPsec/IKE parameters on
    both sides.
7.  Configure the on-premises VPN device with the Azure VPN Gateway
    public IP and matching settings.
8.  Wait for the connection status to become **Connected**.
9.  Ensure the on-premises firewall permits the required traffic from
    `10.1.0.0/16` and `10.2.0.0/16`.
10. From the spoke VMs, test access to an approved on-premises host in
    `192.168.100.0/24`.

Do not use the sample on-premises prefix unless it is genuinely assigned
to your test environment. The VPN device configuration depends on the
device vendor/model and selected tunnel parameters.

## 15. What this setup does and does not do

**It does:** - Centralize a VPN Gateway in the hub VNet. - Allow both
spokes to use that hub gateway. - Provide a hub-and-spoke foundation for
spoke-to-on-premises connectivity when a VPN connection and remote
routes are configured.

**It does not:** - Create automatic Spoke1-to-Spoke2 connectivity. -
Turn VNet peering into transitive peering. - Replace Azure Firewall or
an NVA for centralized inspection/filtering of spoke-to-spoke traffic. -
Create an on-premises VPN tunnel merely by deploying the Azure VPN
Gateway.

If you need Spoke1-to-Spoke2 traffic to traverse a central inspection
point, deploy Azure Firewall or an NVA in the hub and configure UDRs on
both spokes. If direct spoke-to-spoke communication is acceptable,
create direct VNet peering between the spokes and allow the required
traffic with NSGs.

## 16. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             What to check
  ----------------------------------- -----------------------------------
  Cannot enable Use remote gateways   Confirm the hub VPN Gateway is
                                      deployed and provisioned; confirm
                                      the spoke has no own gateway and is
                                      not using another remote gateway.

  Peering is not Connected            Check both peering objects,
                                      address-space overlap, and
                                      deployment state.

  No on-premises route in effective   Confirm the S2S connection is
  routes                              connected and the on-premises
                                      prefixes are configured/advertised.

  Spoke cannot reach on-premises host Check VPN tunnel status, local
                                      network gateway prefixes,
                                      on-premises routes, firewalls,
                                      NSGs, and return routes.

  Spoke1 cannot reach Spoke2          Expected unless you add direct
                                      peering or deploy a routing
                                      appliance/firewall with UDRs.
                                      Gateway transit alone does not
                                      provide spoke-to-spoke transit.

  VPN Gateway deployment fails        Check regional SKU availability,
                                      subscription quota, subnet
                                      name/range, and address-space
                                      overlap.
  -----------------------------------------------------------------------

## 17. Cleanup

To avoid ongoing charges:

1.  Delete `vm-spoke1` and `vm-spoke2`.
2.  Delete any Site-to-Site connection and Local network gateway created
    for the optional extension.
3.  Delete `vpngw-hub` (gateway deletion can take time).
4.  Delete `vnet-spoke1`, `vnet-spoke2`, and `vnet-hub`.
5.  Delete `rg-vnet-gateway-transit` after confirming it contains only
    lab resources.

## 18. Teaching takeaways

1.  A VPN Gateway is deployed inside a VNet using the reserved
    `GatewaySubnet`.
2.  Gateway transit is configured on the hub-side peering using **Allow
    gateway transit**.
3.  Each spoke opts in using **Use remote gateways** on its peering to
    the hub.
4.  This lets spoke VNets use the hub VPN Gateway to reach networks
    connected to that gateway.
5.  VNet peering is non-transitive: gateway transit is not a
    general-purpose mechanism for routing between spokes.
6.  Use Azure Firewall/NVA plus UDRs when centralized inspection and
    spoke-to-spoke transit are required.

## 19. Microsoft Learn references

-   VNet peering overview:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-peering-overview
-   Create, change, or delete a virtual network peering:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-manage-peering
-   VPN Gateway overview:
    https://learn.microsoft.com/azure/vpn-gateway/vpn-gateway-about-vpngateways
-   Site-to-Site VPN tutorial:
    https://learn.microsoft.com/azure/vpn-gateway/tutorial-site-to-site-portal
-   Gateway transit:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-peering-overview#gateway-transit
