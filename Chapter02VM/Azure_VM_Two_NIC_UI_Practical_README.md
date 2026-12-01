# Azure VM with Two Network Interfaces (NICs)
## UI-Based Practical: Create, Attach, Configure, Use, and Prove Two NICs

**Level:** Beginner to Intermediate  
**Platform:** Microsoft Azure Portal  
**Suggested OS:** Ubuntu Server 24.04 LTS  
**Lab objective:** Create two network interfaces, attach both to one Azure VM, configure them for two subnets, and prove from the Azure Portal and inside the guest operating system that both interfaces are present and usable.

---

## 1. What are we proving?

A VM does **not** need one NIC per subnet to communicate with multiple subnets. Azure can route between subnets in the same VNet when routing and security rules permit it.

A second NIC is useful when the VM needs a **separate network attachment**, for example:

- A network virtual appliance (NVA) with an external/untrusted-facing interface and an internal/trusted-facing interface.
- Separate management and data interfaces.
- A workload that must use distinct NIC-level IP configurations, NSG associations, or routing behavior.

This lab demonstrates two NICs on one VM. It does **not** turn the VM into a firewall automatically. Forwarding traffic between interfaces requires IP forwarding, guest OS routing/firewall configuration, and suitable Azure routes.

### Lab topology

Use one VNet with two subnets:

| Resource | Name | Address |
|---|---|---|
| Resource group | `rg-two-nic-lab` | Choose a region |
| Virtual network | `vnet-two-nic-lab` | `10.20.0.0/16` |
| Subnet 1 | `snet-frontend` | `10.20.1.0/24` |
| Subnet 2 | `snet-backend` | `10.20.2.0/24` |
| NIC 1 | `nic-frontend-01` | Dynamic private IP |
| NIC 2 | `nic-backend-01` | Dynamic private IP |
| VM | `vm-two-nic-01` | Ubuntu Server |

Example IPs shown later are illustrative. Azure assigns the actual private IPs from each subnet.

### Diagram

```text
                 vnet-two-nic-lab (10.20.0.0/16)
       +-----------------------------------------------+
       |                                               |
       |  snet-frontend              snet-backend       |
       |  10.20.1.0/24               10.20.2.0/24      |
       |       |                           |           |
       |  nic-frontend-01             nic-backend-01    |
       |       |                           |           |
       |       +-----------+   +-----------+           |
       |                   |   |                       |
       |             +------------------+              |
       |             |  vm-two-nic-01   |              |
       |             |  Ubuntu           |              |
       |             |  NIC 1 + NIC 2    |              |
       |             +------------------+              |
       |                                               |
       +-----------------------------------------------+
```

---

## 2. Important Azure rules before starting

1. Both NICs attached to a VM must be connected to the **same virtual network**. They can be connected to different subnets within that VNet.
2. The VM size must support at least two NICs. Check the selected size's maximum NIC count before deployment.
3. Create the NICs in the same Azure region and VNet as the VM.
4. A VM has one primary NIC. The other NIC is secondary.
5. Azure supports attaching and detaching NICs on supported VM sizes, but the VM generally must be **stopped (deallocated)** before changing its NIC configuration.
6. Do not configure competing default gateways in the guest OS without a deliberate routing design.
7. A NIC being attached does not automatically enable IP forwarding or firewall functionality.
8. Public IPs are optional. For this lab, use one public IP on the primary NIC only if you need SSH access from your computer. Restrict SSH inbound access to your own public IP.

---

## 3. Create the resource group

1. Sign in to the [Azure Portal](https://portal.azure.com/).
2. Search for **Resource groups**.
3. Select **Create**.
4. Select your subscription.
5. Resource group name: `rg-two-nic-lab`.
6. Choose a region, for example **Central India**.
7. Select **Review + create**, then **Create**.

**Proof:** Open the resource group and confirm that it exists.

---

## 4. Create the virtual network and two subnets

1. In the Azure Portal, search for **Virtual networks**.
2. Select **Create**.
3. On **Basics**:
   - Resource group: `rg-two-nic-lab`
   - Name: `vnet-two-nic-lab`
   - Region: same region as the resource group
4. On **IP addresses**:
   - IPv4 address space: `10.20.0.0/16`
   - Create or edit the first subnet:
     - Name: `snet-frontend`
     - Subnet range: `10.20.1.0/24`
   - Add the second subnet:
     - Name: `snet-backend`
     - Subnet range: `10.20.2.0/24`
5. Select **Review + create**, then **Create**.

**Portal verification:**

1. Open `vnet-two-nic-lab`.
2. Select **Subnets** under **Settings**.
3. Confirm both subnet names and address ranges.

Take a screenshot of the Subnets page for your lab record.

---

## 5. Create NIC 1 – Frontend

1. Search for **Network interfaces** in the Azure Portal.
2. Select **Create**.
3. Enter:
   - Resource group: `rg-two-nic-lab`
   - Name: `nic-frontend-01`
   - Region: same region as the VNet
   - Virtual network: `vnet-two-nic-lab`
   - Subnet: `snet-frontend`
   - Private IP assignment: **Dynamic**
4. For this teaching lab, a public IP is optional. If you plan to SSH into the VM, you can create a public IP on this primary NIC. Keep SSH restricted to your own public IP.
5. Leave IP forwarding disabled for this normal workload demonstration.
6. Select **Review + create**, then **Create**.

**Verify NIC 1:**

1. Open `nic-frontend-01`.
2. On **Overview**, note the private IP address.
3. On **IP configurations**, confirm its subnet is `snet-frontend`.
4. Note whether a public IP is associated.

Record the actual IP. Do not assume it will always be `.4` or `.10`.

---

## 6. Create NIC 2 – Backend

1. Return to **Network interfaces**.
2. Select **Create**.
3. Enter:
   - Resource group: `rg-two-nic-lab`
   - Name: `nic-backend-01`
   - Region: same region
   - Virtual network: `vnet-two-nic-lab`
   - Subnet: `snet-backend`
   - Private IP assignment: **Dynamic**
4. Do not associate a public IP for this lab's secondary NIC.
5. Leave IP forwarding disabled for the basic two-NIC demonstration.
6. Select **Review + create**, then **Create**.

**Verify NIC 2:**

Open `nic-backend-01` and record its private IP. Confirm that its subnet is `snet-backend`.

At this stage, the NIC resources exist, but they are not yet attached to a VM.

---

## 7. Create the VM using NIC 1 as the primary NIC

1. Search for **Virtual machines**.
2. Select **Create** > **Azure virtual machine**.
3. On **Basics**:
   - Resource group: `rg-two-nic-lab`
   - VM name: `vm-two-nic-01`
   - Region: same region as the NICs
   - Image: Ubuntu Server 24.04 LTS (or another supported Linux image)
   - Size: choose a size that supports at least two NICs
   - Authentication: SSH public key is recommended
4. On **Networking**:
   - Virtual network: `vnet-two-nic-lab`
   - Subnet: `snet-frontend`
   - NIC: use `nic-frontend-01` if the portal offers the option to select an existing NIC; otherwise create the VM with a NIC in the frontend subnet and use that NIC as the primary NIC.
   - Public IP: optional. If used, associate it with the primary NIC.
   - NIC network security group: Basic or Advanced, as appropriate for your lab.
   - Allow inbound SSH (TCP 22) only from **your own public IP**. Do not expose SSH to Any/Internet.
5. Review the configuration and create the VM.
6. Wait until deployment completes.

**Important:** If the VM creation wizard creates a new primary NIC rather than using `nic-frontend-01`, you can use that created NIC as NIC 1. Rename it if desired, or delete the unused unattached NIC after checking it is not in use.

---

## 8. Attach NIC 2 to the existing VM

The VM must support two NICs.

1. In the Azure Portal, open `vm-two-nic-01`.
2. Select **Stop** and wait until the VM is **Stopped (deallocated)**. Do not proceed while it is merely stopping.
3. Under **Settings**, select **Networking** or **Network settings** (the exact portal label can vary).
4. Find **Attach network interface**.
5. Select **nic-backend-01**.
6. Save/apply the change.
7. Wait for the operation to complete.
8. Start the VM again.

If **Attach network interface** is unavailable:
- Confirm the VM is stopped (deallocated).
- Confirm the VM size supports at least two NICs.
- Confirm the NIC is in the same VNet and region.
- Confirm the NIC is not already attached to another VM.
- Confirm the VM/NIC combination is supported.

**Proof in Azure Portal:**

1. Open the VM.
2. Go to **Networking**.
3. Confirm two NICs are listed.
4. Open each NIC:
   - NIC 1 should be in `snet-frontend`.
   - NIC 2 should be in `snet-backend`.
5. Note both private IP addresses and identify which NIC is primary.

Take a screenshot showing both NICs attached to the VM.

---

## 9. Prove both NICs inside Ubuntu

Connect to the VM using SSH through the primary NIC's public IP, or use **Connect** in the Azure Portal.

Run:

```bash
ip -br address
```

You should see two network interfaces (names vary, for example `eth0` and `eth1`) with private IP addresses.

For detailed interface information:

```bash
ip address show
```

For routing information:

```bash
ip route
```

For the route selected to reach a destination:

```bash
ip route get 10.20.2.10
```

Replace `10.20.2.10` with the actual private IP of a reachable backend resource. The result shows which interface and source IP the Linux routing table selects.

Compare the IP addresses shown inside Ubuntu with the private IPs shown on the two NIC resources in the Azure Portal.

**What this proves:** The guest operating system detects both network interfaces and their assigned private IP configurations.

> Linux interface names and IP addresses may differ from the examples. Do not assume the interfaces will be named `eth0` and `eth1`.

---

## 10. Prove the VM can use both networks

To prove actual connectivity, create or use a separate test VM in each subnet. A NIC attached to the same VM is not, by itself, a separate destination host.

### Test A – Frontend-side connectivity

1. Create a small test VM in `snet-frontend`, or use an existing permitted host.
2. Ensure its NSG allows the test traffic from the lab VM.
3. From `vm-two-nic-01`, test the frontend test VM's private IP:

```bash
ping -c 4 <FRONTEND_TEST_VM_PRIVATE_IP>
```

ICMP may be blocked by NSGs or the guest firewall. If so, test a permitted TCP port instead.

### Test B – Backend-side connectivity

1. Create a small test VM in `snet-backend`, or use an existing permitted host.
2. Ensure the destination NSG and guest firewall allow the test traffic.
3. From `vm-two-nic-01`, test the backend test VM's private IP:

```bash
ping -c 4 <BACKEND_TEST_VM_PRIVATE_IP>
```

If ICMP is blocked, test a permitted application port. For example, if the destination is listening on TCP 8080:

```bash
nc -vz <BACKEND_TEST_VM_PRIVATE_IP> 8080
```

Install netcat if required:

```bash
sudo apt update
sudo apt install -y netcat-openbsd
```

**Important interpretation:** A successful connection to both subnets does not, by itself, prove that both NICs were required. Azure can route between subnets through one NIC. To demonstrate which interface is selected, inspect the route:

```bash
ip route get <DESTINATION_PRIVATE_IP>
```

To test a specific interface/source IP, use:

```bash
ping -I <NIC2_PRIVATE_IP> -c 4 <DESTINATION_PRIVATE_IP>
```

Use this only when the destination is reachable through that NIC and the guest OS routing, Azure routing, NSGs, and firewalls permit it. Source selection alone does not guarantee the packet will be routed successfully.

---

## 11. Prove the difference: one NIC versus two NICs

This is the most important teaching section.

### Experiment 1 – One NIC

- A VM with one NIC in `snet-frontend` can still communicate with a backend VM in `snet-backend` if VNet routing and security rules allow it.
- Run `ip route get <BACKEND_PRIVATE_IP>` to see the interface and source address selected by Linux.

### Experiment 2 – Two NICs

- Attach `nic-backend-01` to the same VM.
- Run `ip -br address` and confirm the second interface and its private IP appear.
- Run `ip route` and `ip route get <DESTINATION_PRIVATE_IP>` again.
- Observe the routes and source interface selected by the guest OS.

### Conclusion for students

A second NIC is **not required just because a VM must reach another subnet**. It is used when the design requires another network interface with its own IP configuration and network attachment. A multi-NIC design needs deliberate routing and security configuration.

---

## 12. Optional advanced practical – Use the VM as a router/firewall

Only perform this extension if you specifically want to demonstrate traffic forwarding through the VM.

A two-NIC VM does not forward packets between NICs by default. For a Linux NVA demonstration, you must:

1. Enable **IP forwarding** on the Azure NIC(s) that need to forward packets. Open each NIC in the portal, go to **IP configurations** or **Settings**, and enable **IP forwarding** where available.
2. Enable IPv4 forwarding inside Linux.
3. Configure Linux firewall/forwarding rules.
4. Create a route table with a user-defined route (UDR) on the subnet whose traffic should pass through the NVA.
5. Set the next-hop type to **Virtual appliance** and the next-hop address to the NVA's appropriate private IP.
6. Ensure NSGs and guest firewall rules allow the intended traffic.
7. Test from a separate source VM to a separate destination VM.

Enable Linux IPv4 forwarding for a temporary lab test:

```bash
sudo sysctl -w net.ipv4.ip_forward=1
```

Check it:

```bash
sysctl net.ipv4.ip_forward
```

A result of `net.ipv4.ip_forward = 1` means forwarding is enabled in the running kernel. For persistence, configure `/etc/sysctl.d/` appropriately.

**Caution:** Do not apply broad forwarding or firewall-allow rules in a production environment. Design and test the required routes and policies first. Avoid creating routing loops or exposing management services.

---

## 13. Troubleshooting checklist

| Symptom | What to check |
|---|---|
| Cannot attach second NIC | VM deallocated; VM size NIC limit; NIC unattached; same VNet and region |
| NIC does not appear in Ubuntu | Check VM NIC attachment in Portal; reboot if appropriate; inspect `ip link` |
| No connectivity to another subnet | NSGs, UDRs, effective routes, guest firewall, destination listener |
| SSH does not work | Public IP, NSG inbound TCP 22 from your IP, SSH service, correct key |
| Traffic exits unexpected NIC | `ip route`, `ip rule`, route metrics, default gateway configuration |
| NVA does not forward packets | Azure NIC IP forwarding, Linux forwarding, firewall rules, UDR next hop |
| Ping fails | ICMP may be blocked; use a permitted TCP test instead |

---

## 14. Cleanup – Avoid ongoing Azure charges

When the practical is complete:

1. Stop and deallocate the VM.
2. Delete the lab resource group `rg-two-nic-lab` if you no longer need its resources.
3. Confirm the deletion prompt.

Deleting the resource group removes the VM, NICs, disks, public IPs, VNet, and other resources contained in it. Verify that it contains only lab resources before deleting.

---

## 15. Student viva / interview questions

1. Can one NIC communicate with multiple subnets in the same VNet?
2. Does attaching two NICs automatically enable packet forwarding?
3. Can both NICs be in different VNets?
4. Why must the VM size support two NICs?
5. What is the difference between a primary and secondary NIC?
6. Does a second NIC automatically improve security?
7. What is the role of IP forwarding on an Azure NIC?
8. Why should you be careful when configuring multiple default gateways in Linux?
9. How do you prove both NICs are attached in the Azure Portal?
10. How do you prove the guest OS sees both NICs?

### Expected answers

- One NIC can communicate with multiple reachable subnets through Azure routing.
- No. Forwarding needs Azure NIC IP forwarding, guest OS forwarding/routing, and security configuration.
- NICs attached to the same VM must belong to the same VNet.
- The VM size has a maximum supported NIC count.
- The primary NIC is the VM's designated primary interface; additional NICs are secondary.
- No. Security depends on NSGs, routes, firewall policies, and workload configuration.
- Azure NIC IP forwarding permits the NIC to receive/send traffic with source/destination IPs other than those assigned to it, as needed for network appliances.
- Multiple default gateways can cause asymmetric or unexpected routing.
- Check the VM's Networking page in the Azure Portal.
- Run `ip -br address` or `ip address show` inside Linux.

---

## 16. Official Microsoft documentation

- [Create, change, or delete a network interface](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-network-interface)
- [Add or remove network interfaces from Azure virtual machines](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-network-interface-vm)
- [Azure virtual machine sizes](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/overview)
- [IP forwarding](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-network-network-interface#enable-or-disable-ip-forwarding)

---

## Final teaching takeaway

**One NIC is usually enough for a normal application VM. Two NICs are useful when the VM needs two distinct network attachments, such as a network appliance with trusted and untrusted interfaces or a server with separate management and data networks. Two NICs do not automatically create isolation, routing, or firewall behavior—those must be configured and tested.**
