# Azure Service Chaining Using a Virtual Appliance VM (NVA) --- UI-Based Practical

## 1. Objective

Build a three-VNet hub-and-spoke architecture in which an **Ubuntu VM
acts as a Network Virtual Appliance (NVA)** in the hub VNet.

Traffic from a workload VM in Spoke1 to a workload VM in Spoke2 must
pass through the NVA. User-defined routes (UDRs) in both spokes steer
traffic to the NVA's private IP address.

This practical demonstrates: - Three VNets: one hub and two spokes. -
VNet peering between the hub and each spoke. - An Ubuntu NVA VM in the
hub. - Azure NIC IP forwarding and Linux kernel IP forwarding. - UDRs on
both spokes to steer forward and return traffic through the NVA. -
End-to-end testing and route verification.

> **Key concept:** VNet peering is not transitive. Spoke1 cannot reach
> Spoke2 through the hub just because both spokes are peered with the
> hub. The NVA plus UDRs provides the routed transit path.

## 2. Architecture

``` text
                     HUB VNET
                    10.0.0.0/16
       +--------------------------------------+
       |                                      |
       |       snet-nva: 10.0.1.0/24          |
       |                                      |
       |       Ubuntu NVA VM                  |
       |       vm-nva                         |
       |       Private IP: 10.0.1.4           |
       |       IP forwarding: Enabled         |
       |                                      |
       +------------------+-------------------+
                          |
                VNet Peering (Hub-Spoke)
                 /                    \
                /                      \
 +--------------+---------+  +---------+--------------+
 |        SPOKE 1          |  |         SPOKE 2        |
 |       10.1.0.0/16       |  |        10.2.0.0/16     |
 |                         |  |                       |
 | snet-app1               |  | snet-app2              |
 | 10.1.1.0/24             |  | 10.2.1.0/24            |
 | vm-spoke1               |  | vm-spoke2              |
 |                         |  | Nginx / test service  |
 | UDR: 10.2.0.0/16        |  | UDR: 10.1.0.0/16       |
 | Next hop: 10.0.1.4      |  | Next hop: 10.0.1.4     |
 +-------------------------+  +------------------------+

Traffic:
vm-spoke1 -> UDR -> vm-nva -> VNet peering -> vm-spoke2
Return:
vm-spoke2 -> UDR -> vm-nva -> VNet peering -> vm-spoke1
```

## 3. IP address plan

  Resource            Address
  ------------------- ---------------
  Hub VNet            `10.0.0.0/16`
  NVA subnet          `10.0.1.0/24`
  NVA VM private IP   `10.0.1.4`
  Spoke1 VNet         `10.1.0.0/16`
  Spoke1 subnet       `10.1.1.0/24`
  Spoke2 VNet         `10.2.0.0/16`
  Spoke2 subnet       `10.2.1.0/24`

The NVA private IP `10.0.1.4` is an example. If Azure assigns a
different address, use the actual private IP in both route tables and
all configuration.

## 4. Prerequisites and cost warning

-   Azure subscription with permission to create VNets, VMs, NICs, route
    tables, and peerings.
-   Use one Azure region for this basic lab.
-   Ubuntu Server VM image for the NVA and workload VMs.
-   For private-only VMs, use Azure Bastion or a controlled jump host
    for administration.
-   VMs, disks, public IPs, and Bastion are billable. Remove lab
    resources after testing.

This is a learning NVA built from a Linux VM. It is not a hardened
production firewall appliance. Production deployments should use a
supported NVA image/vendor, high availability, health probes where
applicable, security hardening, logging, and a tested failover design.

## 5. Create a resource group

1.  Sign in to https://portal.azure.com.
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Resource group: `rg-nva-service-chaining`.
5.  Region: choose a region, for example **Central India**.
6.  Select **Review + create** → **Create**.

## 6. Create the Hub VNet

1.  Search **Virtual networks** → **Create**.
2.  Basics:
    -   Resource group: `rg-nva-service-chaining`
    -   Name: `vnet-hub`
    -   Region: same region.
3.  IP addresses:
    -   Address space: `10.0.0.0/16`
    -   Subnet name: `snet-nva`
    -   Subnet range: `10.0.1.0/24`
4.  Review + create → Create.

## 7. Create Spoke1

Create a VNet with:

-   Name: `vnet-spoke1`
-   Address space: `10.1.0.0/16`
-   Subnet name: `snet-app1`
-   Subnet range: `10.1.1.0/24`
-   Resource group: `rg-nva-service-chaining`
-   Region: same region.

## 8. Create Spoke2

Create a VNet with:

-   Name: `vnet-spoke2`
-   Address space: `10.2.0.0/16`
-   Subnet name: `snet-app2`
-   Subnet range: `10.2.1.0/24`
-   Resource group: `rg-nva-service-chaining`
-   Region: same region.

## 9. Create the NVA VM in the Hub

1.  Search for **Virtual machines** → **Create** → **Azure virtual
    machine**.
2.  Basics:
    -   Resource group: `rg-nva-service-chaining`
    -   VM name: `vm-nva`
    -   Region: same region as the VNets
    -   Image: Ubuntu Server 24.04 LTS (or another supported Ubuntu
        image)
    -   Size: choose a small lab size supported by your subscription.
    -   Authentication: SSH public key.
3.  Networking:
    -   Virtual network: `vnet-hub`
    -   Subnet: `snet-nva`
    -   Public IP: None for private-only access; use Azure Bastion or a
        controlled jump host.
    -   NIC network security group: Basic or Advanced, with narrowly
        scoped administration rules.
4.  Review + create → Create.

### Assign a static private IP to the NVA

1.  Open `vm-nva` → **Networking**.
2.  Select the network interface.
3.  Open **IP configurations**.
4.  Select the IP configuration.
5.  Set private IP allocation to **Static**.
6.  Set private IP address to `10.0.1.4` (if available in the subnet).
7.  Save.

Record the actual private IP. The route tables must use this exact
address.

## 10. Enable IP forwarding on the NVA NIC

Azure must allow the NVA NIC to forward packets that are not addressed
to the NIC itself.

1.  Open the NVA network interface.
2.  Under **Settings**, select **IP configurations** or **Networking**
    (portal blade wording can vary).
3.  Find **IP forwarding**.
4.  Set it to **Enabled**.
5.  Save.

Do not confuse this setting with enabling IP forwarding inside Ubuntu.
Both are required.

## 11. Configure Linux IP forwarding inside Ubuntu

Connect to `vm-nva` using Azure Bastion or your approved administration
path.

Enable IPv4 forwarding immediately:

``` bash
sudo sysctl -w net.ipv4.ip_forward=1
```

Make the setting persistent:

``` bash
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-nva-forwarding.conf
sudo sysctl --system
```

Verify:

``` bash
sysctl net.ipv4.ip_forward
```

Expected:

``` text
net.ipv4.ip_forward = 1
```

### Permit forwarding through the Ubuntu VM

For this isolated teaching lab, the following iptables rules permit
routed traffic between the two spoke prefixes. Review the VM's existing
firewall before applying them.

``` bash
sudo iptables -A FORWARD -s 10.1.0.0/16 -d 10.2.0.0/16 -j ACCEPT
sudo iptables -A FORWARD -s 10.2.0.0/16 -d 10.1.0.0/16 -j ACCEPT
```

Check the rules:

``` bash
sudo iptables -L FORWARD -n -v
```

These rules are not a complete production firewall policy. For
production, use least-privilege rules, persistent firewall
configuration, logging, and a supported security appliance. If the
Ubuntu image has a different firewall stack or restrictive default
forwarding policy, configure the active firewall accordingly.

**Do not add masquerading/NAT for this routed lab.** The goal is to
preserve the original VM source IP and demonstrate routing through the
NVA. NAT would change the source address and obscure the routing lesson.

## 12. Create the two workload VMs

### Create `vm-spoke1`

1.  Virtual machines → Create.
2.  Name: `vm-spoke1`.
3.  Resource group: `rg-nva-service-chaining`.
4.  Region: same region.
5.  Image: Ubuntu Server 24.04 LTS.
6.  Authentication: SSH public key.
7.  Networking:
    -   VNet: `vnet-spoke1`
    -   Subnet: `snet-app1`
    -   Public IP: None for a private-only lab.
8.  Create.

### Create `vm-spoke2`

Repeat with: - Name: `vm-spoke2` - VNet: `vnet-spoke2` - Subnet:
`snet-app2` - Same region and resource group.

## 13. Install a test web server on Spoke2

Connect to `vm-spoke2` through Bastion or your approved management path:

``` bash
sudo apt-get update
sudo apt-get install -y nginx
echo "Hello from vm-spoke2 - traffic passed through the NVA" | sudo tee /var/www/html/index.html
sudo systemctl enable --now nginx
```

Check locally on Spoke2:

``` bash
curl http://localhost
```

## 14. Configure VNet peering

Create peering in both directions between the hub and each spoke.

### Hub to Spoke1

1.  Open `vnet-hub` → **Peerings** → **Add**.
2.  Peering name: `peer-hub-to-spoke1`.
3.  Remote VNet: `vnet-spoke1`.
4.  Enable:
    -   Allow virtual network access.
    -   Allow forwarded traffic.
5.  Leave gateway transit options disabled; this lab uses an NVA VM, not
    a VPN Gateway.
6.  Add.

### Spoke1 to Hub

1.  Open `vnet-spoke1` → **Peerings** → **Add**.
2.  Peering name: `peer-spoke1-to-hub`.
3.  Remote VNet: `vnet-hub`.
4.  Enable:
    -   Allow virtual network access.
    -   Allow forwarded traffic.
5.  Add.

### Repeat for Spoke2

Create: - `peer-hub-to-spoke2` on the hub, remote VNet `vnet-spoke2`. -
`peer-spoke2-to-hub` on Spoke2, remote VNet `vnet-hub`.

Enable **Allow forwarded traffic** on both directions of both hub-spoke
peerings. Confirm all peering states are **Connected**.

> Do not create direct Spoke1-to-Spoke2 peering for this demonstration.
> The goal is to show the NVA forwarding path through the hub.

## 15. Create the route table for Spoke1

1.  Search **Route tables** → **Create**.
2.  Name: `rt-spoke1-via-nva`.
3.  Resource group: `rg-nva-service-chaining`.
4.  Region: same region.
5.  Leave BGP route propagation enabled for this lab unless your design
    has a reason to disable it.
6.  Review + create → Create.

### Add the route

1.  Open `rt-spoke1-via-nva` → **Routes** → **Add**.
2.  Configure:
    -   Route name: `route-to-spoke2-via-nva`
    -   Destination type: **IP Addresses**
    -   Destination CIDR: `10.2.0.0/16`
    -   Next hop type: **Virtual appliance**
    -   Next hop address: `10.0.1.4`
3.  Save.

### Associate it with Spoke1 subnet

1.  Open route table → **Subnets** → **Associate**.
2.  Virtual network: `vnet-spoke1`.
3.  Subnet: `snet-app1`.
4.  Save.

## 16. Create the return route table for Spoke2

The return path must also pass through the NVA. Without a return route,
the request may reach Spoke2 but the reply can take a different path or
fail.

1.  Create another route table:
    -   Name: `rt-spoke2-via-nva`
    -   Resource group: `rg-nva-service-chaining`
    -   Region: same region.
2.  Open it → **Routes** → **Add**.
3.  Configure:
    -   Route name: `route-to-spoke1-via-nva`
    -   Destination type: **IP Addresses**
    -   Destination CIDR: `10.1.0.0/16`
    -   Next hop type: **Virtual appliance**
    -   Next hop address: `10.0.1.4`
4.  Save.
5.  Open **Subnets** → **Associate**.
6.  VNet: `vnet-spoke2`.
7.  Subnet: `snet-app2`.
8.  Save.

### UDR summary

  ---------------------------------------------------------------------------------------------
  Route table           Subnet association        Destination     Next hop type  Next hop IP
  --------------------- ------------------------- --------------- -------------- --------------
  `rt-spoke1-via-nva`   `vnet-spoke1/snet-app1`   `10.2.0.0/16`   Virtual        `10.0.1.4`
                                                                  appliance      

  `rt-spoke2-via-nva`   `vnet-spoke2/snet-app2`   `10.1.0.0/16`   Virtual        `10.0.1.4`
                                                                  appliance      
  ---------------------------------------------------------------------------------------------

If you changed the NVA private IP, replace `10.0.1.4` in both routes
with the actual static private IP.

## 17. Configure NSGs

Check NSGs attached to the workload NICs/subnets and the NVA NIC/subnet.

For this lab, permit only the required traffic: - Spoke1 to Spoke2: TCP
80 for the web test. - Spoke2 to Spoke1: only required return/related
traffic according to the active firewall policy. - Workload VMs to NVA:
routed traffic to the NVA private IP. - Administration: SSH only from a
trusted management source or use Bastion.

Azure NSGs are stateful, but they still need rules that allow the
initiating flow. The NVA's own Linux firewall must also allow
forwarding. Do not broadly allow all inbound traffic from the internet.

## 18. Validate the service chain

### A. Check peering

On each VNet: 1. Open **Peerings**. 2. Confirm the peering status is
**Connected**. 3. Confirm forwarded traffic is enabled on both sides.

### B. Check route table association

Open each route table → **Subnets**. Confirm the correct spoke subnet is
associated.

### C. Check effective routes

For `vm-spoke1`: 1. Open VM → **Networking**. 2. Open its NIC. 3. Select
**Effective routes**. 4. Find destination `10.2.0.0/16`. 5. Confirm the
route uses the virtual appliance next hop `10.0.1.4`.

For `vm-spoke2`, confirm `10.1.0.0/16` uses the same NVA next hop.

### D. Test from Spoke1 to Spoke2

Connect to `vm-spoke1` and run:

``` bash
curl -v http://10.2.1.4
```

Replace `10.2.1.4` with the actual private IP of `vm-spoke2`.

Expected response:

``` text
Hello from vm-spoke2 - traffic passed through the NVA
```

### E. Observe traffic on the NVA

On `vm-nva`, identify the network interface:

``` bash
ip -br addr
```

Capture traffic on the interface (replace `eth0` if your interface has
another name):

``` bash
sudo tcpdump -ni eth0 'host 10.1.1.4 and host 10.2.1.4'
```

Then run the `curl` test again from Spoke1. You should observe packets
traversing the NVA. Replace the sample VM addresses with the actual
private IPs.

## 19. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             Checks
  ----------------------------------- -----------------------------------
  Spoke1 cannot reach Spoke2          Check both UDRs, route table
                                      associations, peering state, NSGs,
                                      and NVA forwarding.

  Effective route does not show NVA   Check route prefix, route table
                                      association, and next hop private
                                      IP.

  Request reaches Spoke2 but response Ensure Spoke2 has the return UDR
  fails                               for `10.1.0.0/16` via the NVA.

  NVA receives packets but does not   Check Azure NIC IP forwarding,
  forward                             `net.ipv4.ip_forward=1`, Linux
                                      firewall FORWARD rules, and OS
                                      routing.

  NVA does not see packets            Check the source VM's effective
                                      route, peering forwarded-traffic
                                      settings, and NSGs.

  Nginx test fails                    Confirm Nginx is running, verify
                                      the destination VM IP, and allow
                                      TCP 80 in NSGs and the guest
                                      firewall.

  Direct spoke-to-spoke path appears  Confirm no direct peering exists
                                      and inspect effective routes for
                                      more-specific routes that could
                                      override the UDR.
  -----------------------------------------------------------------------

Useful NVA commands:

``` bash
sysctl net.ipv4.ip_forward
ip route
sudo iptables -L FORWARD -n -v
sudo tcpdump -ni any 'net 10.1.0.0/16 or net 10.2.0.0/16'
```

## 20. Production considerations

This single-VM NVA is for learning only. A production service chain
needs more design work:

-   Use a supported NVA vendor/image or a properly hardened appliance.
-   Deploy redundant NVAs across Availability Zones where supported.
-   Plan route failover and health monitoring.
-   Avoid a single point of failure.
-   Use narrowly scoped NSGs and appliance firewall policies.
-   Enable diagnostics, logging, and monitoring.
-   Validate asymmetric routing, stateful firewall behavior, and return
    paths.
-   Review Azure limits, NVA vendor guidance, and the chosen
    architecture before deployment.

## 21. Cleanup

To avoid ongoing charges:

1.  Delete `vm-spoke1`, `vm-spoke2`, and `vm-nva`.
2.  Delete `rt-spoke1-via-nva` and `rt-spoke2-via-nva`.
3.  Delete the four hub-spoke peering objects (remove both directions).
4.  Delete `vnet-spoke1`, `vnet-spoke2`, and `vnet-hub`.
5.  Delete resource group `rg-nva-service-chaining` after confirming it
    contains only lab resources.

## 22. Teaching takeaways

1.  VNet peering is non-transitive.
2.  The NVA VM is placed in a hub subnet and has a stable private IP.
3.  Azure NIC IP forwarding must be enabled on the NVA.
4.  Linux kernel IP forwarding must also be enabled inside the VM.
5.  Hub-spoke peerings must allow forwarded traffic.
6.  UDRs in both spokes use **Virtual appliance** and the NVA private
    IP.
7.  Both forward and return paths must be steered through the NVA.
8.  Effective routes and packet capture help prove the traffic path.

## 23. Microsoft Learn references

-   VNet peering overview and service chaining:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-peering-overview
-   User-defined routes:
    https://learn.microsoft.com/azure/virtual-network/virtual-networks-udr-overview
-   Enable or disable IP forwarding:
    https://learn.microsoft.com/azure/virtual-network/virtual-network-network-interface#enable-or-disable-ip-forwarding
-   Hub-spoke network topology:
    https://learn.microsoft.com/azure/networking/fundamentals/networking-overview
