# Azure Load Balancer Outbound Rules – End-to-End Demo

Show how a **Standard public Load Balancer outbound rule** gives explicit, predictable **SNAT** (internet egress) to private VMs. The demo has three steps:

1. Backend VMs without public IPs **cannot** reach the internet.
2. After you add an outbound rule, they egress through a **dedicated outbound public IP** with a **fixed number of SNAT ports per VM**.
3. Optionally, you add inbound load balancing on a *different* frontend IP, with implicit SNAT disabled.

```
                  Internet
              ▲              │
   egress via │              │ inbound (optional, step 7)
   pip-out    │              ▼
       ┌──────┴──────┐ ┌─────────────┐
       │ fe-outbound │ │ fe-inbound  │   lb-outbound (Standard)
       └──────┬──────┘ └──────┬──────┘
         outbound rule    LB rule (disable-outbound-snat)
              └──────┬───────┘
               ┌─────▼─────┐
               │  bepool   │  vm1, vm2 (no public IPs)
               └───────────┘  subnet: default outbound access OFF
```

---

## Concepts

- **SNAT ports**: each frontend public IP provides about **64,000** ports. An outbound rule shares them out with `--outbound-ports` per backend instance.
  - Example: 1 IP × 64,000 ports ÷ 10,000 ports per VM = up to **6 VMs** in the pool.
- **Implicit SNAT** from an LB rule is not recommended. Set `--disable-outbound-snat true` on LB rules and use an outbound rule instead.
- **Default outbound access** (the old implicit internet access for VMs) is being retired, and new subnets should be *private*. This demo turns it off so that egress is clearly coming from the outbound rule.
- **NAT Gateway** is Microsoft's recommended option for outbound at scale. If a subnet has a NAT Gateway, it takes precedence over LB outbound rules.

## Prerequisites

- Azure subscription and Azure CLI 2.60+ (or Cloud Shell Bash), with `az login` done

## 1. Variables

```bash
RG=rg-lb-outbound-demo
LOC=eastus
VNET=vnet-outbound
SUBNET=snet-backend
LB=lb-outbound
POOL=bepool
ADMIN=azureuser
```

## 2. Resource group and private subnet

```bash
az group create -n $RG -l $LOC

az network vnet create -g $RG -n $VNET \
  --address-prefixes 10.2.0.0/16 \
  --subnet-name $SUBNET --subnet-prefixes 10.2.1.0/24

# Turn off default outbound access so the subnet has no implicit internet egress
az network vnet subnet update -g $RG --vnet-name $VNET -n $SUBNET \
  --set defaultOutboundAccess=false

az network nsg create -g $RG -n nsg-backend
az network vnet subnet update -g $RG --vnet-name $VNET -n $SUBNET \
  --network-security-group nsg-backend
```

## 3. Outbound public IP and load balancer (outbound-only to start)

```bash
az network public-ip create -g $RG -n pip-out --sku Standard --allocation-method Static

az network lb create -g $RG -n $LB --sku Standard \
  --public-ip-address pip-out \
  --frontend-ip-name fe-outbound \
  --backend-pool-name $POOL
```

## 4. Backend VMs (no public IPs, in the pool)

```bash
for i in 1 2; do
  az network nic create -g $RG -n nic-vm$i \
    --vnet-name $VNET --subnet $SUBNET \
    --lb-name $LB --lb-address-pools $POOL

  az vm create -g $RG -n vm$i \
    --image Ubuntu2204 --size Standard_B2s --nics nic-vm$i \
    --admin-username $ADMIN --generate-ssh-keys --no-wait
done
az vm wait -g $RG -n vm1 --created
az vm wait -g $RG -n vm2 --created
```

## 5. BEFORE: egress fails

Run Command uses the Azure VM agent channel, so it works even without internet:

```bash
az vm run-command invoke -g $RG -n vm1 --command-id RunShellScript \
  --scripts "curl -s -m 10 https://ifconfig.me || echo 'NO OUTBOUND CONNECTIVITY'" \
  --query "value[0].message" -o tsv
```

Expected: `NO OUTBOUND CONNECTIVITY`

## 6. Create the outbound rule

```bash
az network lb outbound-rule create -g $RG --lb-name $LB -n outbound-all \
  --frontend-ip-configs fe-outbound \
  --address-pool $POOL \
  --protocol All \
  --outbound-ports 10000 \
  --idle-timeout 15 \
  --enable-tcp-reset true
```

| Parameter | Meaning |
|---|---|
| `--frontend-ip-configs` | The public IP(s) or IP prefix used for SNAT. Add more IPs to get more ports. |
| `--outbound-ports` | SNAT ports pre-allocated **per backend instance** (multiples of 8). `0` means the default allocation. |
| `--idle-timeout` | 4–100 minutes for idle outbound flows. |
| `--enable-tcp-reset` | Sends a TCP RST on idle timeout so apps fail fast. |
| `--protocol` | `All`, `Tcp`, or `Udp`. |

### AFTER: egress works through pip-out

```bash
OUTIP=$(az network public-ip show -g $RG -n pip-out --query ipAddress -o tsv)
echo "Expected egress IP: $OUTIP"

for vm in vm1 vm2; do
  az vm run-command invoke -g $RG -n $vm --command-id RunShellScript \
    --scripts "echo \$(hostname): \$(curl -s -m 10 https://ifconfig.me)" \
    --query "value[0].message" -o tsv
done
```

Expected: both VMs report `$OUTIP` as their public address.

## 7. (Optional) Add inbound load balancing on a separate IP

Install NGINX (now possible thanks to outbound), then add an inbound frontend and rule **with implicit SNAT disabled**:

```bash
for vm in vm1 vm2; do
  az vm run-command invoke -g $RG -n $vm --command-id RunShellScript \
    --scripts "sudo apt-get update -y && sudo apt-get install -y nginx && echo Hello from \$(hostname) | sudo tee /var/www/html/index.html"
done

az network nsg rule create -g $RG --nsg-name nsg-backend -n Allow-HTTP \
  --priority 100 --access Allow --direction Inbound --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 80

az network public-ip create -g $RG -n pip-in --sku Standard --allocation-method Static
az network lb frontend-ip create -g $RG --lb-name $LB -n fe-inbound --public-ip-address pip-in

az network lb probe create -g $RG --lb-name $LB -n probe-http --protocol Http --port 80 --path /

az network lb rule create -g $RG --lb-name $LB -n rule-http \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name fe-inbound --backend-pool-name $POOL \
  --probe-name probe-http --disable-outbound-snat true

INIP=$(az network public-ip show -g $RG -n pip-in --query ipAddress -o tsv)
curl -s http://$INIP
```

Inbound arrives on **pip-in**, and outbound still leaves through **pip-out**, because the traffic paths are kept separate.

## 8. Monitor SNAT

Portal → `lb-outbound` → **Metrics**:

- **SNAT Connection Count** (filter *Connection State = Failed* to spot exhaustion)
- **Allocated SNAT Ports** / **Used SNAT Ports**

To scale: add more frontend IPs (or a **public IP prefix**) to `--frontend-ip-configs`, then increase `--outbound-ports`.

```bash
az network lb outbound-rule update -g $RG --lb-name $LB -n outbound-all --outbound-ports 20000
```

## 9. Clean up

```bash
az group delete -n $RG --yes --no-wait
```

---

## Key takeaways

| Concept | Notes |
|---|---|
| Purpose | Explicit, controlled SNAT for backend pool members of a public Standard LB. |
| Port math | Ports per VM × number of VMs must be ≤ 64,000 × number of frontend IPs. |
| Best practice | Use `--disable-outbound-snat true` on LB rules and an explicit outbound rule. |
| Alternative | A NAT Gateway on the subnet. It is simpler, has dynamic port allocation, and takes precedence when present. |
