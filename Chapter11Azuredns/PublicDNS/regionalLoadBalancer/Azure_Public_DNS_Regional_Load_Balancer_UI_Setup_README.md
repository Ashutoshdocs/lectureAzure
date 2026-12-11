# Azure Public DNS + Regional Public Load Balancer (2 Backend VMs) + Standalone VM

## UI-Based Setup Guide --- Azure Portal

This practical demonstrates two public DNS names resolving to two
different public endpoints:

1.  `www.<your-domain>` resolves to the **public frontend IP of an Azure
    Standard Public Load Balancer**, which distributes HTTP traffic to
    two backend VMs.
2.  `vm3.<your-domain>` resolves directly to the **public IP of a third
    standalone VM**, which is not part of the Load Balancer backend
    pool.

> **Important:** `demoazure.com` and the IP addresses in this guide are
> examples only. You must own or control a registered domain, use the
> actual public IP addresses allocated in your subscription, and
> configure DNS delegation at your domain registrar. Do not copy the
> example IP addresses into your deployment.

------------------------------------------------------------------------

## 1. Learning objectives

By completing this practical, you will learn how to:

-   Create a VNet and separate application and management subnets.
-   Deploy two backend Linux VMs for a public Load Balancer.
-   Deploy a third independent Linux VM that is not part of the Load
    Balancer.
-   Install Nginx on all three VMs using cloud-init Custom Data.
-   Create an Azure Standard Public Load Balancer in a regional
    deployment.
-   Configure a public frontend IP, backend pool, health probe, and
    load-balancing rule.
-   Create an Azure DNS public zone.
-   Delegate a registered domain to Azure DNS using the Azure-assigned
    name servers.
-   Create public A records for the Load Balancer and standalone VM.
-   Test both DNS names from an internet-connected browser or terminal.

## 2. Final architecture

### Resource inventory

  Component                      Example name             Configuration
  ------------------------------ ------------------------ ----------------------------------
  Resource group                 `rg-publicdns-demo`      Central India
  VNet                           `vnet-demo`              `10.0.0.0/16`
  Application subnet             `snet-app`               `10.0.1.0/24`
  Management/standalone subnet   `snet-mgmt`              `10.0.2.0/24`
  Backend VM 1                   `vm-web-1`               `10.0.1.4`, Nginx
  Backend VM 2                   `vm-web-2`               `10.0.1.5`, Nginx
  Standalone VM                  `vm3`                    `10.0.2.4`, Nginx, own public IP
  Public Load Balancer           `lb-web`                 Standard SKU, regional
  LB frontend                    `fe-public`              Public IP allocated by Azure
  Backend pool                   `bp-web`                 `vm-web-1` and `vm-web-2` NICs
  Health probe                   `probe-http`             HTTP, port 80, path `/`
  Load-balancing rule            `rule-http`              TCP 80 to backend TCP 80
  Azure DNS zone                 Your registered domain   Example: `demoazure.com`
  A record                       `www`                    Load Balancer public IP
  A record                       `vm3`                    Standalone VM public IP

The private IPs shown for the VMs are illustrative. Azure may allocate
different addresses unless you explicitly configure static private IPs
in the NIC IP configuration.

### Architecture overview

``` text
                         INTERNET / USERS
                                |
                 +--------------+--------------+
                 |                             |
        www.your-domain.com           vm3.your-domain.com
                 |                             |
           Azure Public DNS               Azure Public DNS
                 |                             |
        A record -> LB public IP       A record -> VM3 public IP
                 |                             |
      +----------v-----------+           +-----v----------------+
      | Standard Public LB   |           | Standalone Linux VM  |
      | Regional             |           | vm3                  |
      | Frontend: Public IP  |           | Own Public IP        |
      | TCP 80 -> TCP 80     |           | Nginx                |
      +----------+-----------+           | NOT in LB pool       |
                 |                       +----------------------+
          Backend pool
          /          \
         v            v
  +-------------+  +-------------+
  | vm-web-1    |  | vm-web-2    |
  | Nginx       |  | Nginx       |
  | 10.0.1.4    |  | 10.0.1.5    |
  +-------------+  +-------------+

       Azure VNet: vnet-demo (10.0.0.0/16)
       snet-app:   10.0.1.0/24
       snet-mgmt:  10.0.2.0/24
```

### Request flow

**Flow A --- Load-balanced application**

1.  A user opens `http://www.your-domain.com`.
2.  Public DNS resolves the name to the Load Balancer frontend public
    IP.
3.  The Standard Public Load Balancer receives the TCP connection on
    port 80.
4.  The health probe determines which backend instances are healthy.
5.  The Load Balancer distributes new flows to a healthy backend VM.
6.  Nginx responds with the hostname of the VM.

**Flow B --- Direct standalone VM**

1.  A user opens `http://vm3.your-domain.com`.
2.  Public DNS resolves the name to VM3's own public IP.
3.  The connection goes directly to VM3.
4.  VM3's Nginx responds.
5.  The Load Balancer is not involved in this request.

------------------------------------------------------------------------

## 3. Prerequisites

-   An Azure subscription with permissions to create VMs, networking,
    Load Balancer, public IPs, and DNS zones.
-   Access to [Azure Portal](https://portal.azure.com).
-   A domain name that you own or control, purchased from a domain
    registrar.
-   Permission to change the domain's authoritative name-server records
    at the registrar.
-   An SSH client for VM administration.
-   A browser or terminal with internet connectivity for testing.

### Domain requirement

Azure DNS hosts DNS records; it does not register a domain for you. You
need to purchase or already own a domain through a registrar. In this
guide, `demoazure.com` is a placeholder. Replace it with your actual
domain.

------------------------------------------------------------------------

## 4. Step 1 --- Create a Resource Group

1.  Sign in to [Azure Portal](https://portal.azure.com).
2.  Search for **Resource groups**.
3.  Select **Create**.
4.  Enter:
    -   Subscription: your subscription.
    -   Resource group: `rg-publicdns-demo`.
    -   Region: `Central India` (or your selected region).
5.  Select **Review + Create**.
6.  Select **Create**.

Keep the demo resources in this resource group so they are easy to
review and delete after the practical.

------------------------------------------------------------------------

## 5. Step 2 --- Create the Virtual Network and Subnets

1.  Search for **Virtual networks**.
2.  Select **Create**.
3.  On the **Basics** tab:
    -   Resource group: `rg-publicdns-demo`.
    -   Name: `vnet-demo`.
    -   Region: `Central India`.
4.  On the **IP Addresses** tab, set the address space to `10.0.0.0/16`.
5.  Create the first subnet:
    -   Name: `snet-app`.
    -   Address range: `10.0.1.0/24`.
6.  Create the second subnet:
    -   Name: `snet-mgmt`.
    -   Address range: `10.0.2.0/24`.
7.  Select **Review + Create**, then **Create**.

The two Load Balancer backend VMs will use `snet-app`. The standalone VM
will use `snet-mgmt`. The subnet names are for organization; the
standalone VM's separation from the Load Balancer is determined by not
adding its NIC to the Load Balancer backend pool.

------------------------------------------------------------------------

## 6. Step 3 --- Create the Two Backend VMs

Create `vm-web-1` and `vm-web-2` in `snet-app`.

### Create vm-web-1

1.  Search for **Virtual machines**.
2.  Select **Create** → **Azure virtual machine**.
3.  On **Basics**, configure:
    -   Resource group: `rg-publicdns-demo`.
    -   VM name: `vm-web-1`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS (or a supported Ubuntu LTS
        image).
    -   Size: choose a suitable test size available in your region.
    -   Authentication: SSH public key.
    -   Username: `azureuser`.
4.  On **Networking**:
    -   VNet: `vnet-demo`.
    -   Subnet: `snet-app`.
    -   Public IP: **None**.
    -   Configure an NSG that permits the required HTTP and Load
        Balancer probe traffic; do not expose SSH publicly on the
        backend VMs.
5.  On **Advanced**, locate **Custom data** or **cloud-init** and enter:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello from vm-web-1" > /var/www/html/index.html
  - systemctl enable --now nginx
```

6.  Select **Review + Create**, then **Create**.

### Create vm-web-2

Repeat the process with:

-   VM name: `vm-web-2`.
-   Same resource group, region, VNet, and `snet-app`.
-   Public IP: **None**.
-   Same SSH authentication approach.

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

Wait for both VMs to finish provisioning and for cloud-init to complete.

------------------------------------------------------------------------

## 7. Step 4 --- Create the Standalone Third VM

This VM is intentionally **not** part of the Load Balancer backend pool.

1.  Search for **Virtual machines** → **Create**.
2.  On **Basics**, configure:
    -   Resource group: `rg-publicdns-demo`.
    -   VM name: `vm3`.
    -   Region: `Central India`.
    -   Image: Ubuntu Server 22.04 LTS.
    -   Size: choose a suitable test size.
    -   Authentication: SSH public key.
    -   Username: `azureuser`.
3.  On **Networking**:
    -   VNet: `vnet-demo`.
    -   Subnet: `snet-mgmt`.
    -   Public IP: create a new Standard public IP.
    -   Configure an NSG to allow TCP port 80 from the internet for this
        demonstration.
    -   Allow SSH (TCP 22) only from your trusted public IP, or use
        Azure Bastion/private administration instead.
4.  On **Advanced**, enter this Custom Data:

``` yaml
#cloud-config
package_update: true
packages:
  - nginx
runcmd:
  - echo "Hello directly from standalone vm3" > /var/www/html/index.html
  - systemctl enable --now nginx
```

5.  Select **Review + Create**, then **Create**.

After deployment, open `vm3` → **Networking** or its **Overview** page
and note its public IP address.

> **Critical:** Do not add the `vm3` network interface to the Load
> Balancer backend pool. Its DNS record will point directly to its own
> public IP.

------------------------------------------------------------------------

## 8. Step 5 --- Create the Standard Public Load Balancer

1.  Search for **Load balancers**.
2.  Select **Create**.
3.  On **Basics**, configure:
    -   Resource group: `rg-publicdns-demo`.
    -   Name: `lb-web`.
    -   Region: `Central India`.
    -   SKU: `Standard`.
    -   Type: `Public`.
    -   Tier: `Regional`, where the portal presents this option.
4.  Create a public frontend IP configuration:
    -   Name: `fe-public`.
    -   Public IP: create a new Standard public IP, for example
        `pip-lb-web`.
    -   Assignment: Static, if offered for the selected public IP
        configuration.
5.  Select **Review + Create**, then **Create**.

After deployment, open the Load Balancer and record the public IP
associated with `fe-public`. This is the IP that the `www` DNS record
will use.

### Add the backend pool

1.  Open `lb-web`.
2.  Select **Backend pools**.
3.  Select **Add**.
4.  Name: `bp-web`.
5.  Select the VNet `vnet-demo`.
6.  Choose NIC-based backend pool membership.
7.  Add the NICs for:
    -   `vm-web-1`.
    -   `vm-web-2`.
8.  Save.

Do not add `vm3`.

### Add the health probe

1.  Open **Health probes**.
2.  Select **Add**.
3.  Configure:
    -   Name: `probe-http`.
    -   Protocol: `HTTP`.
    -   Port: `80`.
    -   Path: `/`.
    -   Use a suitable interval and unhealthy threshold offered by the
        portal.
4.  Save.

### Add the load-balancing rule

1.  Open **Load balancing rules**.
2.  Select **Add**.
3.  Configure:
    -   Name: `rule-http`.
    -   Frontend IP: `fe-public`.
    -   Backend pool: `bp-web`.
    -   Protocol: `TCP`.
    -   Frontend port: `80`.
    -   Backend port: `80`.
    -   Health probe: `probe-http`.
    -   Session persistence: `None`.
    -   Floating IP: `Disabled`.
4.  Save.

The rule forwards HTTP connections arriving at the public frontend on
TCP port 80 to healthy backend instances on TCP port 80.

### Understand the Load Balancer

-   The frontend public IP is the internet-facing address.
-   The backend pool contains only `vm-web-1` and `vm-web-2`.
-   The health probe checks whether the backend service is healthy.
-   The rule defines how traffic is distributed.
-   Load Balancer flow distribution is hash-based; it does not guarantee
    strict round-robin alternation for every request.

------------------------------------------------------------------------

## 9. Step 6 --- Configure Network Security Groups

Review the NSG associated with the backend subnet or VM NICs.

For the backend VMs, ensure the rules permit:

  Source                                              Protocol     Destination port Action
  --------------------------------------------------- ---------- ------------------ --------
  `AzureLoadBalancer` service tag                     TCP                        80 Allow
  `Internet` or a suitably restricted client source   TCP                        80 Allow

The `AzureLoadBalancer` rule permits health probes. The HTTP rule
permits the intended public application traffic to reach the backend VMs
through the Load Balancer. Check rule priorities and remove or adjust
conflicting deny rules.

For `vm3`, its own NSG must allow inbound TCP 80 from the intended
internet clients. Restrict TCP 22 to your trusted public IP or use
private administration access.

> **Security note:** A public IP does not mean every port should be
> exposed. Open only the ports required for the practical. For
> production, use HTTPS, appropriate access controls, patching,
> monitoring, and a hardened network design.

------------------------------------------------------------------------

## 10. Step 7 --- Verify the Load Balancer Before DNS

Before creating DNS records, test the Load Balancer using its public IP.

1.  Open `lb-web`.
2.  Find the frontend public IP address under **Frontend IP
    configuration** or the associated Public IP resource.
3.  Confirm the backend pool contains both backend VM NICs.
4.  Confirm the health probe and rule are configured.
5.  Check backend health in the Load Balancer monitoring/health view,
    where available.
6.  From an internet-connected browser, open:

``` text
http://<LOAD_BALANCER_PUBLIC_IP>
```

You should receive a response from one of the two Nginx backend VMs.

If the service does not respond, troubleshoot backend health, Nginx,
NSGs, and the Load Balancer rule before proceeding to DNS.

------------------------------------------------------------------------

## 11. Step 8 --- Create an Azure DNS Public Zone

Azure DNS hosts the public DNS records for your domain.

1.  Search for **DNS zones** in Azure Portal.
2.  Select **Create**.
3.  Configure:
    -   Resource group: `rg-publicdns-demo`.
    -   Name: your registered domain, for example `demoazure.com`.
    -   Region: DNS zone is a global service; use the portal's available
        selection if requested.
4.  Select **Review + Create**, then **Create**.
5.  Open the DNS zone.

### Record the Azure name servers

On the DNS zone **Overview**, locate the assigned **Name servers**.

Azure assigns authoritative name servers similar in format to:

``` text
ns1-xx.azure-dns.com
ns2-xx.azure-dns.net
ns3-xx.azure-dns.org
ns4-xx.azure-dns.info
```

The actual names are unique to the zone. Copy the exact values shown in
your Azure Portal. Do not use the example names above.

------------------------------------------------------------------------

## 12. Step 9 --- Delegate Your Domain to Azure DNS

This step is essential. Creating a public DNS zone in Azure does not, by
itself, make the domain publicly resolvable.

1.  Sign in to the website of your domain registrar.
2.  Open the domain management page for your domain.
3.  Find the **Nameservers** or **DNS delegation** setting.
4.  Select the option to use custom name servers.
5.  Replace the registrar's existing authoritative name servers with the
    exact four Azure DNS name servers shown on your Azure DNS zone.
6.  Save the change.
7.  Allow time for DNS delegation and caching to update.

Do not change nameservers until you have reviewed any existing DNS
records that must be retained. Moving DNS hosting can affect existing
website, email, verification, and other records. Recreate required
records in Azure DNS before switching delegation where appropriate.

You can verify delegation using:

``` bash
nslookup -type=NS your-domain.com
```

The response should show the Azure DNS name servers after delegation has
propagated.

------------------------------------------------------------------------

## 13. Step 10 --- Create the Public A Records

Open your Azure DNS public zone.

### Record 1: www → Load Balancer public IP

1.  Select **Recordsets**.
2.  Select **Add**.
3.  Configure:
    -   Name: `www`.
    -   Type: `A`.
    -   TTL: `3600` (or an appropriate value).
    -   IP address: the actual public IP of `fe-public`.
4.  Save.

This creates:

``` text
www.your-domain.com -> <LOAD_BALANCER_PUBLIC_IP>
```

### Record 2: vm3 → standalone VM public IP

1.  Select **Add** again.
2.  Configure:
    -   Name: `vm3`.
    -   Type: `A`.
    -   TTL: `3600`.
    -   IP address: the actual public IP assigned to `vm3`.
3.  Save.

This creates:

``` text
vm3.your-domain.com -> <VM3_PUBLIC_IP>
```

### Expected DNS records

  Record name   Type   Value                     Destination
  ------------- ------ ------------------------- ----------------------------
  `www`         A      Load Balancer public IP   `lb-web` → two backend VMs
  `vm3`         A      VM3 public IP             Standalone `vm3`

Use the actual allocated IP addresses. If a public IP resource is
deleted and recreated, its address may change; update the DNS record
accordingly. A static Standard public IP resource helps keep the address
stable while that resource is retained.

------------------------------------------------------------------------

## 14. Step 11 --- Test Both DNS Names

Wait for DNS delegation and record updates to propagate. Test from a
machine outside the Azure VNet.

### Test DNS resolution

``` bash
nslookup www.your-domain.com
nslookup vm3.your-domain.com
```

Expected:

-   `www.your-domain.com` returns the Load Balancer frontend public IP.
-   `vm3.your-domain.com` returns the standalone VM's public IP.

You can also use:

``` bash
nslookup -type=A www.your-domain.com
nslookup -type=A vm3.your-domain.com
```

### Test the Load Balancer DNS name

Open in a browser:

``` text
http://www.your-domain.com
```

Or run:

``` bash
curl http://www.your-domain.com
```

Expected response:

``` text
Hello from vm-web-1
```

or:

``` text
Hello from vm-web-2
```

To send multiple new requests:

``` bash
for i in $(seq 1 10); do
  curl -s http://www.your-domain.com
  echo
done
```

You may see responses from both VMs. Because Load Balancer distribution
is based on a flow hash, repeated requests from the same client can
continue to reach the same backend. Do not expect strict alternation.

### Test the standalone VM DNS name

Open:

``` text
http://vm3.your-domain.com
```

Or run:

``` bash
curl http://vm3.your-domain.com
```

Expected:

``` text
Hello directly from standalone vm3
```

This request goes directly to VM3's public IP. It does not pass through
`lb-web`.

------------------------------------------------------------------------

## 15. Troubleshooting

  -----------------------------------------------------------------------
  Symptom                             What to check
  ----------------------------------- -----------------------------------
  Domain does not resolve             Confirm the domain is registered
                                      and delegated to the exact Azure
                                      DNS name servers.

  `www` resolves to the wrong IP      Check the `www` A record in the
                                      Azure DNS zone and compare it with
                                      the Load Balancer frontend IP.

  `vm3` resolves to the wrong IP      Check the `vm3` A record and the
                                      standalone VM's current public IP.

  DNS resolves but website times out  Check the public IP, NSG inbound
                                      rules, Nginx service, and routing.

  Load Balancer backend is unhealthy  Check the HTTP probe, Nginx on both
                                      VMs, backend pool membership, and
                                      NSG permission for the
                                      `AzureLoadBalancer` service tag.

  Only one backend response is seen   Confirm both VMs are healthy; flow
                                      hashing does not promise
                                      round-robin alternation.

  VM3 website does not open           Confirm VM3 has its own public IP,
                                      its NSG permits TCP 80, and Nginx
                                      is running.

  DNS changes are not visible         Check TTL, local DNS cache, and
  immediately                         delegation/record propagation.
  -----------------------------------------------------------------------

Useful commands:

``` bash
# Check the public DNS A record
nslookup -type=A www.your-domain.com
nslookup -type=A vm3.your-domain.com

# Check authoritative name servers
nslookup -type=NS your-domain.com

# Test the Load Balancer application
curl -v http://www.your-domain.com

# Test the standalone VM
curl -v http://vm3.your-domain.com
```

On a Linux VM, verify Nginx:

``` bash
sudo systemctl status nginx
curl http://localhost
sudo cat /var/log/cloud-init-output.log
```

------------------------------------------------------------------------

## 16. Cleanup

To avoid ongoing charges:

1.  Open **Resource groups** in Azure Portal.
2.  Select `rg-publicdns-demo`.
3.  Review the resources in the group.
4.  Select **Delete resource group**.
5.  Enter the resource group name to confirm.
6.  Select **Delete**.

The Azure DNS zone and public IP resources created in this resource
group will also be deleted. If your domain's registrar is still
delegated to the Azure DNS name servers, update the delegation or
restore a working DNS hosting configuration before deleting the zone.
Otherwise, the domain's DNS records may stop resolving.

------------------------------------------------------------------------

## 17. Teaching recap --- Important differences

  Feature                   `www.your-domain.com`        `vm3.your-domain.com`
  ------------------------- ---------------------------- ------------------------
  DNS record                A record                     A record
  DNS target                Load Balancer public IP      VM3 public IP
  Entry point               Public Load Balancer         VM3 NIC's public IP
  Backend pool              Two backend VMs              None
  Health probe              Load Balancer HTTP probe     No Load Balancer probe
  Traffic distribution      Across healthy backend VMs   Direct to VM3
  Load Balancer involved?   Yes                          No

### Concepts to emphasize

**1. Azure Public DNS**

Azure DNS is a DNS hosting service. It answers public DNS queries for a
domain after that domain has been delegated to the Azure DNS name
servers.

**2. Public Load Balancer**

A Standard Public Load Balancer provides a public frontend IP and
distributes incoming flows to healthy backend instances according to its
rules and distribution behavior.

**3. DNS does not perform load balancing**

The `www` A record points to one public IP: the Load Balancer frontend.
The Load Balancer---not the DNS A record---distributes traffic between
the two backend VMs.

**4. Direct VM DNS access**

The `vm3` A record points directly to VM3's public IP. Because VM3 is
not in the backend pool, its traffic bypasses the Load Balancer.

**5. Regional versus global**

This practical uses a **Regional Standard Public Load Balancer**. It is
not Azure Traffic Manager or Azure Front Door; those are different
services with different traffic-routing roles.

------------------------------------------------------------------------

## 18. Practical completion checklist

-   [ ] Create `rg-publicdns-demo`.
-   [ ] Create `vnet-demo`.
-   [ ] Create `snet-app` and `snet-mgmt`.
-   [ ] Create `vm-web-1` without a public IP.
-   [ ] Create `vm-web-2` without a public IP.
-   [ ] Install Nginx on both backend VMs.
-   [ ] Create standalone `vm3` with its own public IP.
-   [ ] Install Nginx on VM3.
-   [ ] Create Standard Public Regional Load Balancer.
-   [ ] Create and record the public frontend IP.
-   [ ] Add only `vm-web-1` and `vm-web-2` to the backend pool.
-   [ ] Configure HTTP health probe on port 80.
-   [ ] Configure TCP 80-to-80 load-balancing rule.
-   [ ] Configure and verify NSG rules.
-   [ ] Test the Load Balancer using its public IP.
-   [ ] Create Azure DNS public zone for your registered domain.
-   [ ] Copy the Azure-assigned name servers.
-   [ ] Delegate the domain at the registrar to Azure DNS.
-   [ ] Create `www` A record pointing to the Load Balancer public IP.
-   [ ] Create `vm3` A record pointing to VM3's public IP.
-   [ ] Test both DNS names from the internet.
-   [ ] Confirm `www` reaches the two-VM Load Balancer.
-   [ ] Confirm `vm3` reaches the standalone VM directly.
-   [ ] Restore DNS delegation if needed before deleting the Azure DNS
    zone.
-   [ ] Delete demo resources when finished.
