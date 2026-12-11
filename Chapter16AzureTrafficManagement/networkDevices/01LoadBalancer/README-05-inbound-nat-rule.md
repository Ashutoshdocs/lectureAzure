# Azure Load Balancer Inbound NAT Rules – End-to-End Demo

Use **inbound NAT rules** on a Standard public Load Balancer to reach **individual** backend VMs by SSH through one shared public IP, with no public IPs on the VMs. The demo covers both styles:

- **V1 (single-VM):** one rule maps one frontend port to one NIC, for example `:50001 → vm1:22`.
- **V2 (backend pool):** one rule maps a **frontend port range** across a whole backend pool, and Azure assigns ports to each instance. This is the recommended style. V1 is planned for retirement, so check the Azure docs for the date.

```
                       Internet (your IP only)
                               │
                ┌──────────────▼──────────────┐
                │ pip-nat  ·  lb-nat (Std)    │
                │ V1: :50001→vm1:22           │
                │     :50002→vm2:22           │
                │ V2: :60000-60099→pool:22    │
                └───────┬─────────────┬───────┘
                   ┌────▼───┐     ┌───▼────┐
                   │  vm1   │     │  vm2   │   no public IPs
                   └────────┘     └────────┘
```

---

## Prerequisites

- Azure subscription and Azure CLI 2.60+ (or Cloud Shell Bash), with `az login` done
- An SSH client. `--generate-ssh-keys` creates or uses `~/.ssh/id_rsa`.

## 1. Variables

```bash
RG=rg-lb-nat-demo
LOC=eastus
VNET=vnet-nat
SUBNET=snet-backend
NSG=nsg-backend
LB=lb-nat
FE=fe-nat
ADMIN=azureuser
MYIP=$(curl -s https://ifconfig.me)   # lock SSH to your client IP
echo "My IP: $MYIP"
```

## 2. Resource group, network and NSG

```bash
az group create -n $RG -l $LOC

az network vnet create -g $RG -n $VNET \
  --address-prefixes 10.3.0.0/16 \
  --subnet-name $SUBNET --subnet-prefixes 10.3.1.0/24

az network nsg create -g $RG -n $NSG

# NSG sees the *backend* port (22) after NAT, not the frontend port
az network nsg rule create -g $RG --nsg-name $NSG -n Allow-SSH-MyIP \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes $MYIP --destination-port-ranges 22

az network vnet subnet update -g $RG --vnet-name $VNET -n $SUBNET \
  --network-security-group $NSG
```

## 3. Public IP and load balancer

```bash
az network public-ip create -g $RG -n pip-nat --sku Standard --allocation-method Static

az network lb create -g $RG -n $LB --sku Standard \
  --public-ip-address pip-nat \
  --frontend-ip-name $FE \
  --backend-pool-name bepool-nat
```

## 4. Backend VMs (no public IPs)

```bash
for i in 1 2; do
  az network nic create -g $RG -n nic-vm$i \
    --vnet-name $VNET --subnet $SUBNET
  az vm create -g $RG -n vm$i \
    --image Ubuntu2204 --size Standard_B2s --nics nic-vm$i \
    --admin-username $ADMIN --generate-ssh-keys --no-wait
done
az vm wait -g $RG -n vm1 --created
az vm wait -g $RG -n vm2 --created
```

> `az network nic create` names the IP configuration `ipconfig1`. Check with
> `az network nic ip-config list -g $RG --nic-name nic-vm1 -o table`.

---

## Part A – V1: one NAT rule per VM

### A1. Create the rules

```bash
az network lb inbound-nat-rule create -g $RG --lb-name $LB -n nat-ssh-vm1 \
  --protocol Tcp --frontend-ip-name $FE --frontend-port 50001 --backend-port 22 \
  --idle-timeout 15 --enable-tcp-reset true

az network lb inbound-nat-rule create -g $RG --lb-name $LB -n nat-ssh-vm2 \
  --protocol Tcp --frontend-ip-name $FE --frontend-port 50002 --backend-port 22 \
  --idle-timeout 15 --enable-tcp-reset true
```

### A2. Attach each rule to a NIC IP configuration

```bash
az network nic ip-config inbound-nat-rule add -g $RG \
  --nic-name nic-vm1 --ip-config-name ipconfig1 \
  --lb-name $LB --inbound-nat-rule nat-ssh-vm1

az network nic ip-config inbound-nat-rule add -g $RG \
  --nic-name nic-vm2 --ip-config-name ipconfig1 \
  --lb-name $LB --inbound-nat-rule nat-ssh-vm2
```

### A3. Test

```bash
LBIP=$(az network public-ip show -g $RG -n pip-nat --query ipAddress -o tsv)

ssh -o StrictHostKeyChecking=no -p 50001 $ADMIN@$LBIP hostname   # → vm1
ssh -o StrictHostKeyChecking=no -p 50002 $ADMIN@$LBIP hostname   # → vm2
```

Same public IP, different port, different VM. ✅

---

## Part B – V2: one NAT rule for the whole backend pool

### B1. Add the VMs to a backend pool

```bash
for i in 1 2; do
  az network nic ip-config address-pool add -g $RG \
    --nic-name nic-vm$i --ip-config-name ipconfig1 \
    --lb-name $LB --address-pool bepool-nat
done
```

### B2. Create the pool-based NAT rule

```bash
az network lb inbound-nat-rule create -g $RG --lb-name $LB -n nat-ssh-pool \
  --protocol Tcp --frontend-ip-name $FE \
  --backend-pool-name bepool-nat \
  --frontend-port-range-start 60000 \
  --frontend-port-range-end 60099 \
  --backend-port 22 \
  --idle-timeout 15 --enable-tcp-reset true
```

Azure assigns each pool member its own port from the 60000–60099 range. New VMs added to the pool, including VM Scale Set instances, get ports automatically.

### B3. Find which frontend port maps to which VM

```bash
SUB=$(az account show --query id -o tsv)
for i in 1 2; do
  PRIV=$(az network nic show -g $RG -n nic-vm$i --query "ipConfigurations[0].privateIPAddress" -o tsv)
  echo "vm$i ($PRIV):"
  az rest --method post \
    --url "https://management.azure.com/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.Network/loadBalancers/$LB/backendAddressPools/bepool-nat/queryInboundNatRulePortMapping?api-version=2023-09-01" \
    --body "{\"ipAddress\":\"$PRIV\"}" \
    --query "inboundNatRulePortMappings[].{rule:inboundNatRuleName, frontendPort:frontendPort, backendPort:backendPort}" -o table
done
```

You can also open the portal: **lb-nat → Inbound NAT rules → nat-ssh-pool → port mapping**.

### B4. Test

```bash
ssh -o StrictHostKeyChecking=no -p <frontendPort-for-vm1> $ADMIN@$LBIP hostname
ssh -o StrictHostKeyChecking=no -p <frontendPort-for-vm2> $ADMIN@$LBIP hostname
```

---

## Port forwarding for other services (example: RDP / HTTP)

The same pattern works for any TCP/UDP port. For example, to expose port 8080 on vm1 as frontend port 8081:

```bash
az network lb inbound-nat-rule create -g $RG --lb-name $LB -n nat-web-vm1 \
  --protocol Tcp --frontend-ip-name $FE --frontend-port 8081 --backend-port 8080
az network nic ip-config inbound-nat-rule add -g $RG --nic-name nic-vm1 \
  --ip-config-name ipconfig1 --lb-name $LB --inbound-nat-rule nat-web-vm1
```

You also need an NSG rule that allows destination port **8080**.

## Clean up

```bash
az group delete -n $RG --yes --no-wait
```

---

## Key takeaways

| Concept | Notes |
|---|---|
| What it does | Port forwarding (DNAT) from LB frontend IP:port to **one specific** backend instance:port. It does no load balancing. |
| V1 vs V2 | V1 has one rule per NIC. V2 has one rule per backend pool with a port range, scales with VMSS, and is recommended. |
| NSG | Allow the **backend** port (for example 22), ideally only from known source IPs. |
| Health probes | NAT rules don't use probes. Traffic goes to the mapped VM even if it's unhealthy. |
| Security | For production admin access, prefer **Azure Bastion** or **JIT VM access** to exposing SSH or RDP via NAT. |
