# Azure Service Chaining Using a VPN Gateway (3-VNet Hub-and-Spoke) --- UI Lab

## 1. Objective

This practical demonstrates **Azure service chaining using a VPN Gateway
as the next hop**.

You will create: - One hub VNet with an Azure VPN Gateway. - Two spoke
VNets peered with the hub. - Gateway transit so both spokes can use the
hub VPN Gateway. - A route table (UDR) associated with a spoke subnet. -
A route whose next hop type is **Virtual network gateway**, directing
traffic for a remote/on-premises prefix toward the hub VPN Gateway. -
Optional Site-to-Site VPN connectivity to an on-premises network for
end-to-end testing.

### What is service chaining?

Service chaining is a routing pattern in which traffic from one VNet is
directed to a network appliance or gateway located in a peered VNet.
Azure supports UDRs that use a virtual appliance IP or a VPN gateway as
the next hop in supported peered-VNet designs.

In this lab, the chain is:

``` text
VM in Spoke1
    |
    | Destination: 192.168.100.0/24
    v
UDR on Spoke1 subnet
Next hop: Virtual network gateway
    |
    v
Hub VPN Gateway
    |
    | Site-to-Site IPsec tunnel (optional prerequisite)
    v
On-premises network: 192.168.100.0/24
```

> **Important:** Gateway transit and service chaining are related but
> different configurations. Gateway transit makes the hub gateway
> available to spokes and propagates gateway-connected routes. The UDR
> is the explicit route steering configuration used in this
> service-chaining exercise.

## 2. Architecture

``` text
                  ON-PREMISES NETWORK
                    192.168.100.0/24
                            |
                    VPN device / firewall
                            |
                     IPsec Site-to-Site
                            |
                    Azure VPN Gateway
                    vpngw-hub
                            |
       +--------------------+---------------------+
       |                 HUB VNET                 |
       |               10.0.0.0/16                |
       |                                          |
       |  GatewaySubnet: 10.0.255.0/27            |
       |  VPN Gateway: vpngw-hub                  |
       +--------------------+---------------------+
                            |
                    VNet Peering
                    Gateway Transit
                       /       \
                      /         \
       +-------------+--+     +--+--------------+
       |    SPOKE 1     |     |    SPOKE 2       |
       | 10.1.0.0/16    |     | 10.2.0.0/16     |
       |                |     |                  |
       | snet-app       |     | snet-app         |
       | 10.1.1.0/24    |     | 10.2.1.0/24     |
       | vm-spoke1      |     | vm-spoke2        |
       |                |     |                  |
       | Route table:   |     | Optional shared  |
       | 192.168.100.0/24|    | gateway transit  |
       | Next hop:      |     |                  |
       | Virtual network|     |                  |
       | gateway        |     |                  |
       +----------------+     +------------------+
```

The on-premises network and VPN device are optional for building the
Azure topology, but they are required to test real traffic through the
VPN tunnel.

## 3. Address plan

  Component                              Address
  -------------------------------------- --------------------
  Hub VNet                               `10.0.0.0/16`
  Hub GatewaySubnet                      `10.0.255.0/27`
  Spoke1 VNet                            `10.1.0.0/16`
  Spoke1 workload subnet                 `10.1.1.0/24`
  Spoke2 VNet                            `10.2.0.0/16`
  Spoke2 workload subnet                 `10.2.1.0/24`
  Remote/on-premises network (example)   `192.168.100.0/24`
  Example remote test host               `192.168.100.10`

All address spaces must be unique and non-overlapping. Replace the
sample on-premises prefix with the actual remote network prefix in your
environment.

## 4. Prerequisites and cost warning

-   Azure subscription with permission to create VNets, peerings, route
    tables, VMs, public IPs, and VPN gateways.
-   One Azure region for this basic lab.
-   A supported VPN Gateway SKU. Gateway transit is not supported on the
    Basic SKU.
-   An on-premises VPN device or supported VPN appliance for an actual
    Site-to-Site test.
-   VPN Gateway deployment can take 30--45 minutes or longer.
-   VPN Gateway, public IP, and VMs are billable. Delete the lab after
    testing.

## 5. Create a resource group

1.  Sign in to https://portal.azure.com.
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Resource group: `rg-service-chaining`.
5.  Region: choose a region, for example **Central India**.
6.  Select **Review + create** → **Create**.

## 6. Create the Hub VNet

1.  Search **Virtual networks** → **Create**.
2.  Basics:
    -   Resource group: `rg-service-chaining`
    -   Name: `vnet-hub`
    -   Region: same region.
3.  IP addresses:
    -   Address space: `10.0.0.0/16`
    -   Add subnet:
        -   Name: `GatewaySubnet` (exact name required)
        -   Range: `10.0.255.0/27`
4.  Review + create → Create.

Do not associate a route table or NSG with `GatewaySubnet` for this
basic lab.

## 7. Create Spoke1

1.  Virtual networks → Create.
2.  Name: `vnet-spoke1`.
3.  Resource group: `rg-service-chaining`.
4.  Address space: `10.1.0.0/16`.
5.  Add subnet:
    -   Name: `snet-app`
    -   Range: `10.1.1.0/24`.
6.  Create.

## 8. Create Spoke2

Create another VNet:

-   Name: `vnet-spoke2`
-   Address space: `10.2.0.0/16`
-   Subnet name: `snet-app`
-   Subnet range: `10.2.1.0/24`
-   Resource group and region: same as above.

## 9. Deploy the VPN Gateway in the hub

1.  Search for **Virtual network gateways**.
2.  Select **Create**.
3.  Configure:
    -   Name: `vpngw-hub`
    -   Region: same as `vnet-hub`
    -   Gateway type: **VPN**
    -   VPN type: **Route-based**
    -   SKU: select a supported SKU such as `VpnGw1` (check regional
        availability and pricing).
    -   Virtual network: `vnet-hub`
    -   Public IP: create new, named `pip-vpngw-hub`
    -   Active-active: Disabled for this basic lab
    -   BGP: Disabled unless your network design requires it.
4.  Review + create → Create.
5.  Wait until the deployment finishes.
6.  Open `vpngw-hub` and confirm provisioning state is **Succeeded**.

## 10. Configure hub-and-spoke peering with gateway transit

Peering is configured in both directions. Create the hub-side peering
and spoke-side peering for each spoke.

### Hub to Spoke1

1.  Open `vnet-hub` → **Peerings** → **Add**.
2.  Peering link name: `peer-hub-to-spoke1`.
3.  Remote virtual network: `vnet-spoke1`.
4.  Enable:
    -   Allow virtual network access.
    -   Allow forwarded traffic.
    -   Allow gateway or route server in `vnet-hub` to forward traffic
        to the peered VNet (**Allow gateway transit**).
5.  Leave **Use remote gateways** disabled on the hub side.
6.  Select **Add**.

### Spoke1 to Hub

1.  Open `vnet-spoke1` → **Peerings** → **Add**.
2.  Peering link name: `peer-spoke1-to-hub`.
3.  Remote virtual network: `vnet-hub`.
4.  Enable:
    -   Allow virtual network access.
    -   Allow forwarded traffic.
    -   Enable `vnet-spoke1` to use `vnet-hub`'s remote gateway (**Use
        remote gateways**).
5.  Keep Allow gateway transit disabled on the spoke side.
6.  Select **Add**.

### Repeat for Spoke2

Create: - `peer-hub-to-spoke2` on the hub, with **Allow gateway
transit** enabled. - `peer-spoke2-to-hub` on Spoke2, with **Use remote
gateways** enabled.

Enable **Allow forwarded traffic** on both directions of each hub-spoke
peering for this forwarded-traffic design. Confirm all peerings show
**Connected**.

### Peering settings summary

  -----------------------------------------------------------------------
  Peering         Allow VNet          Allow  Allow gateway     Use remote
                      access      forwarded        transit       gateways
                                    traffic                
  ----------- -------------- -------------- -------------- --------------
  Hub →              Enabled        Enabled        Enabled       Disabled
  Spoke1                                                   

  Spoke1 →           Enabled        Enabled       Disabled        Enabled
  Hub                                                      

  Hub →              Enabled        Enabled        Enabled       Disabled
  Spoke2                                                   

  Spoke2 →           Enabled        Enabled       Disabled        Enabled
  Hub                                                      
  -----------------------------------------------------------------------

A spoke using a remote gateway cannot also have its own gateway or use
another remote gateway.

## 11. Create a route table for service chaining

This is the key service-chaining configuration.

1.  Search for **Route tables**.
2.  Select **Create**.
3.  Configure:
    -   Name: `rt-spoke1-to-hub-vpngw`
    -   Resource group: `rg-service-chaining`
    -   Region: same region.
    -   Propagate gateway routes: leave enabled for this initial lab
        unless your routing design requires otherwise.
4.  Select **Review + create** → **Create**.

### Add a user-defined route

1.  Open `rt-spoke1-to-hub-vpngw`.
2.  Select **Routes** → **Add**.
3.  Configure:
    -   Route name: `route-onprem-via-vpngw`
    -   Destination type: **IP Addresses**
    -   Destination IP addresses/CIDR: `192.168.100.0/24`
    -   Next hop type: **Virtual network gateway**
4.  Save.

This route explicitly directs traffic for `192.168.100.0/24` to the VPN
gateway associated with the VNet. In this topology, Spoke1 uses the
hub's remote VPN gateway through gateway transit. Confirm that the
portal accepts the route in your selected region/SKU/topology and
validate the effective route on the VM NIC after association.

> Do not choose **Virtual appliance** for this route. That next hop is
> used when forwarding to an NVA's private IP address. This exercise is
> specifically demonstrating the **Virtual network gateway** next hop.

## 12. Associate the route table with the Spoke1 subnet

1.  Open `rt-spoke1-to-hub-vpngw`.
2.  Select **Subnets** → **Associate**.
3.  Virtual network: `vnet-spoke1`.
4.  Subnet: `snet-app`.
5.  Select **OK**.

The UDR now applies to network interfaces in `vnet-spoke1/snet-app`.

For a comparative teaching exercise, you can create a second route table
and associate it with Spoke2 only if you want Spoke2 to use the same
explicit route. Keep this first test focused on Spoke1.

## 13. Create test VMs

Create one VM in each spoke.

### `vm-spoke1`

-   Resource group: `rg-service-chaining`
-   VNet: `vnet-spoke1`
-   Subnet: `snet-app`
-   OS: Ubuntu Server 24.04 LTS (or another supported Ubuntu image)
-   Authentication: SSH public key
-   Public IP: None for a private-only lab; use Azure Bastion or a
    controlled jump host for management.

### `vm-spoke2`

Repeat with: - Name: `vm-spoke2` - VNet: `vnet-spoke2` - Subnet:
`snet-app`

Ensure NSGs permit the test traffic required by your lab. Avoid exposing
SSH to the whole internet.

## 14. Configure the optional Site-to-Site VPN

To send packets beyond the hub gateway to a real remote network,
configure an actual S2S VPN connection.

1.  Obtain the public IP address of the on-premises VPN device.
2.  Search **Local network gateways** → **Create**.
3.  Configure:
    -   Name: `lng-onprem`
    -   IP address: public IP of the on-premises VPN device.
    -   Address space: actual remote prefix, for example
        `192.168.100.0/24`.
4.  Create the Local network gateway.
5.  Open `vpngw-hub` → **Connections** → **Add**.
6.  Connection type: **Site-to-site (IPsec)**.
7.  Select the hub VPN Gateway and `lng-onprem`.
8.  Configure a strong shared key and matching IKE/IPsec parameters.
9.  Configure the on-premises VPN device with the Azure gateway public
    IP and matching parameters.
10. Wait for connection status **Connected**.
11. Ensure the remote firewall permits traffic from `10.1.0.0/16` and
    has a return route to the Azure spoke prefix.

Use the real on-premises address space and VPN device settings. The
sample values in this guide are placeholders, not a ready-made remote
VPN configuration.

## 15. Validate service chaining

### A. Check peering

For each VNet: 1. Open **Peerings**. 2. Confirm status is **Connected**.
3. Confirm gateway transit is enabled on the hub-to-spoke peerings. 4.
Confirm use remote gateways is enabled on the spoke-to-hub peerings.

### B. Check route table association

1.  Open `rt-spoke1-to-hub-vpngw`.
2.  Select **Subnets**.
3.  Confirm `vnet-spoke1/snet-app` is listed.

### C. Check effective routes

1.  Open `vm-spoke1` → **Networking**.
2.  Open the VM network interface.
3.  Select **Effective routes**.
4.  Look for the route covering `192.168.100.0/24`.
5.  Confirm the selected next hop reflects the VPN gateway path and
    inspect the route source/state shown by the portal.

If the route is absent or the next hop is not what you expect, recheck
the route table association, peering gateway-transit settings, and
whether the route is supported by the gateway topology.

### D. Test actual connectivity

From `vm-spoke1`, test an approved host in the remote network, for
example:

``` bash
ping -c 4 192.168.100.10
```

ICMP may be blocked. A TCP test is often more useful:

``` bash
nc -vz 192.168.100.10 443
```

Use a port that the remote host actually listens on and that its
firewall allows.

A successful effective route alone does not prove the VPN tunnel or
remote firewall is working. Confirm the VPN connection is Connected and
test an application port end-to-end.

## 16. What this lab proves --- and what it does not

**This lab demonstrates:** - Hub-and-spoke VNet peering. - Sharing the
hub VPN Gateway with spokes through gateway transit. - A UDR with next
hop type **Virtual network gateway**. - Explicit route steering from a
spoke toward a remote/on-premises address prefix. - Effective-route
inspection and connectivity testing.

**This lab does not demonstrate:** - A general-purpose Layer 7 service
chain or firewall inspection policy. - Automatic Spoke1-to-Spoke2
connectivity just because both spokes use the hub gateway. - An
operational on-premises tunnel without a configured remote VPN
endpoint. - Azure Firewall/NVA filtering. For that, use a firewall or
NVA as the next hop and configure UDRs to its private IP.

## 17. Troubleshooting

  -----------------------------------------------------------------------
  Issue                               Checks
  ----------------------------------- -----------------------------------
  Cannot enable Use remote gateways   Confirm hub gateway is provisioned,
                                      hub peering has gateway transit
                                      enabled, and the spoke has no own
                                      gateway.

  Route table cannot be associated    Check VNet/subnet/region
                                      compatibility and ensure the subnet
                                      has no other route table
                                      association.

  UDR does not appear in effective    Check subnet association, route
  routes                              prefix, and NIC effective routes.

  Route exists but traffic fails      Check VPN connection state, remote
                                      VPN configuration, remote firewall,
                                      NSGs, and return route.

  Gateway transit route missing       Confirm both peering directions are
                                      Connected and settings are correct;
                                      confirm remote prefixes are
                                      learned/configured through the
                                      gateway.

  Spoke1 cannot reach Spoke2          Gateway transit does not make VNet
                                      peering transitive. Configure
                                      direct peering or an NVA/Azure
                                      Firewall routing design if
                                      spoke-to-spoke traffic is required.
  -----------------------------------------------------------------------

## 18. Cleanup

To stop ongoing charges:

1.  Delete the VMs.
2.  Delete the Site-to-Site connection and Local network gateway, if
    created.
3.  Delete the route table `rt-spoke1-to-hub-vpngw`.
4.  Delete the VPN Gateway `vpngw-hub` (gateway deletion may take time).
5.  Delete the VNets `vnet-spoke1`, `vnet-spoke2`, and `vnet-hub`.
6.  Delete resource group `rg-service-chaining` after confirming it
    contains only lab resources.

## 19. Teaching summary

-   **Peering** connects the hub and spoke VNets.
-   **Allow gateway transit** is enabled on the hub-side peering.
-   **Use remote gateways** is enabled on the spoke-side peering.
-   **UDR** defines the destination prefix and next-hop type.
-   **Virtual network gateway** as next hop directs matching traffic to
    the VNet's VPN gateway.
-   **Service chaining** is the route-steering pattern; **gateway
    transit** makes the hub gateway available to the spoke.
-   A real Site-to-Site VPN endpoint is required to prove traffic
    reaches an on-premises network.

## 20. Microsoft Learn references

-   VNet peering and service chaining:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-peering-overview
-   VPN gateway transit:
    https://learn.microsoft.com/azure/vpn-gateway/vpn-gateway-peering-gateway-transit
-   User-defined routes and Azure routing:
    https://learn.microsoft.com/azure/virtual-network/virtual-networks-udr-overview
-   Site-to-Site VPN tutorial:
    https://learn.microsoft.com/azure/vpn-gateway/tutorial-site-to-site-portal
-   Hub-and-spoke network topology:
    https://learn.microsoft.com/azure/networking/design-guide/hub-spoke
