# Azure Regional (Public) Standard Load Balancer – End-to-End Demo

Use a **Standard public Load Balancer** to spread internet HTTP traffic across two zone-redundant Ubuntu VMs running NGINX. You then test it and simulate a failure.

```
                Internet
                   │
          ┌────────▼────────┐
          │  pip-lb (Std)   │  Public IP (zone-redundant)
          │  lb-regional    │  Rule: TCP 80 → 80, Probe: HTTP /
          └───┬─────────┬───┘
              │         │      Backend pool: bepool
        ┌─────▼──┐  ┌───▼────┐
        │  vm1   │  │  vm2   │ NGINX (no public IPs)
        │ zone 1 │  │ zone 2 │
        └────────┘  └────────┘
        vnet-lb 10.0.0.0/16 · snet-backend 10.0.1.0/24 · nsg-backend
```

---

## Prerequisites

- An Azure subscription, with Contributor rights on a resource group
- Azure CLI 2.60+ (or **Azure Cloud Shell – Bash**)
- `az login` done, with the right subscription selected (`az account set -s <id>`)

---

## 1. Variables

```bash
RG=rg-lb-regional-demo
LOC=eastus
VNET=vnet-lb
SUBNET=snet-backend
NSG=nsg-backend
PIP=pip-lb
LB=lb-regional
FE=fe-public
POOL=bepool
PROBE=probe-http
RULE=rule-http
ADMIN=azureuser
```

## 2. Resource group and network

```bash
az group create -n $RG -l $LOC

az network vnet create -g $RG -n $VNET \
  --address-prefixes 10.0.0.0/16 \
  --subnet-name $SUBNET --subnet-prefixes 10.0.1.0/24
```

## 3. NSG (Standard LB is closed by default; you must allow traffic)

```bash
az network nsg create -g $RG -n $NSG

az network nsg rule create -g $RG --nsg-name $NSG -n Allow-HTTP \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --destination-port-ranges 80

az network vnet subnet update -g $RG --vnet-name $VNET -n $SUBNET \
  --network-security-group $NSG
```

> The `AzureLoadBalancer` service tag (used by health probes) is already allowed by the default NSG rule `AllowAzureLoadBalancerInBound`.

## 4. Public IP and load balancer

```bash
az network public-ip create -g $RG -n $PIP \
  --sku Standard --allocation-method Static --zone 1 2 3

az network lb create -g $RG -n $LB --sku Standard \
  --public-ip-address $PIP \
  --frontend-ip-name $FE \
  --backend-pool-name $POOL
```

## 5. Health probe and load-balancing rule

```bash
az network lb probe create -g $RG --lb-name $LB -n $PROBE \
  --protocol Http --port 80 --path / --interval 5 --probe-threshold 2

az network lb rule create -g $RG --lb-name $LB -n $RULE \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name $FE --backend-pool-name $POOL \
  --probe-name $PROBE --idle-timeout 4 --enable-tcp-reset true
```

> This rule also gives the backend VMs default outbound SNAT through `pip-lb`, so `apt` can install NGINX. In production, prefer to set `--disable-outbound-snat true` and use an explicit **outbound rule** or a **NAT Gateway** (see the Outbound Rule demo).

## 6. Backend VMs

Cloud-init installs NGINX and writes the hostname into the page:

```bash
cat > cloud-init.txt <<'EOF'
#cloud-config
packages:
  - nginx
runcmd:
  - echo "Hello from $(hostname)" > /var/www/html/index.html
  - systemctl restart nginx
EOF
```

Create NICs that are already in the backend pool, then create the VMs in different zones:

```bash
for i in 1 2; do
  az network nic create -g $RG -n nic-vm$i \
    --vnet-name $VNET --subnet $SUBNET \
    --lb-name $LB --lb-address-pools $POOL

  az vm create -g $RG -n vm$i \
    --image Ubuntu2204 --size Standard_B2s \
    --nics nic-vm$i --zone $i \
    --admin-username $ADMIN --generate-ssh-keys \
    --custom-data cloud-init.txt --no-wait
done

az vm wait -g $RG -n vm1 --created
az vm wait -g $RG -n vm2 --created
```

## 7. Test

```bash
LBIP=$(az network public-ip show -g $RG -n $PIP --query ipAddress -o tsv)
echo "LB public IP: $LBIP"

for i in {1..10}; do curl -s http://$LBIP; done
```

Expected: a mix of `Hello from vm1` and `Hello from vm2`. Standard LB uses a 5-tuple hash, so one client may stick to one VM. If that happens, retry from a few different shells or machines, or use `curl --no-keepalive`.

### Failover test

```bash
az vm run-command invoke -g $RG -n vm1 --command-id RunShellScript \
  --scripts "sudo systemctl stop nginx"

sleep 15
for i in {1..5}; do curl -s http://$LBIP; done   # only vm2 answers

az vm run-command invoke -g $RG -n vm1 --command-id RunShellScript \
  --scripts "sudo systemctl start nginx"
```

### Observe

- Portal → `lb-regional` → **Insights** / **Metrics**: *Health Probe Status*, *Data Path Availability*, *SNAT Connection Count*
- `az network lb show -g $RG -n $LB -o jsonc`

## 8. Clean up

```bash
az group delete -n $RG --yes --no-wait
```

---

## Key takeaways

| Concept | Notes |
|---|---|
| SKU | Always use **Standard** (Basic LB was retired on 30 Sep 2025). |
| Security | Standard LB is secure by default, so you need an NSG allow rule. |
| Zones | A zone-redundant frontend IP plus VMs in several zones lets the setup survive a zone failure. |
| Distribution | The default is a 5-tuple hash. `--load-distribution SourceIP` gives session affinity. |
| Outbound | Don't rely on implicit SNAT from the LB rule. Use outbound rules or a NAT Gateway. |
