# Azure Cross-Region (Global) Load Balancer – End-to-End Demo

Deploy **two regional public Standard Load Balancers**, one in **East US** and one in **West Europe**, each in front of an NGINX VM. Then put a **cross-region (Global tier) Load Balancer** in front of both. Clients connect to one global anycast IP, are routed to the nearest healthy region, and fail over automatically when a region goes down.

```
                         Clients (worldwide)
                                │
                ┌───────────────▼───────────────┐
                │  pip-global (Standard, Global) │  anycast IP
                │  glb-demo (home: East US 2)   │  rule TCP 80→80
                └──────────┬──────────┬──────────┘
                           │          │   backend pool = regional LB frontends
             ┌─────────────▼──┐   ┌───▼──────────────┐
             │ lb-eastus      │   │ lb-westeurope    │  regional Std public LBs
             │ probe + rule   │   │ probe + rule     │
             └──────┬─────────┘   └──────┬───────────┘
                    │                    │
               vm-eastus            vm-westeurope       NGINX
```

---

## Concepts

- The cross-region LB is a **Layer-4 pass-through** global LB with a static **anycast** IP.
- Its backend pool holds the **frontend IP configurations of regional public Standard LBs**, not VMs.
- It has **no health probe of its own**. It uses the health of each regional LB (that LB's probe and data-path status).
- It must be deployed in a **home region**: Central US, East Asia, East US 2, North Europe, Southeast Asia, UK South, West Europe, or West US. Check the docs for the current list.
- The regional LB rule's **frontend port** must match the cross-region rule's **backend port**.

## Prerequisites

- Azure subscription and Azure CLI 2.60+ (or Cloud Shell Bash), with `az login` done

## 1. Variables

```bash
RG=rg-lb-crossregion-demo
HOME_REGION=eastus2
R1=eastus
R2=westeurope
ADMIN=azureuser
```

```bash
az group create -n $RG -l $HOME_REGION
```

## 2. Cloud-init (shows which region answered)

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

## 3. Deploy a regional stack (function, run once per region)

```bash
deploy_region () {
  local LOC=$1
  local CIDR=$2        # e.g. 10.10
  echo ">>> Deploying regional stack in $LOC"

  az network vnet create -g $RG -n vnet-$LOC -l $LOC \
    --address-prefixes $CIDR.0.0/16 \
    --subnet-name snet-backend --subnet-prefixes $CIDR.1.0/24

  az network nsg create -g $RG -n nsg-$LOC -l $LOC
  az network nsg rule create -g $RG --nsg-name nsg-$LOC -n Allow-HTTP \
    --priority 100 --access Allow --direction Inbound --protocol Tcp \
    --source-address-prefixes Internet --destination-port-ranges 80
  az network vnet subnet update -g $RG --vnet-name vnet-$LOC -n snet-backend \
    --network-security-group nsg-$LOC

  az network public-ip create -g $RG -n pip-lb-$LOC -l $LOC \
    --sku Standard --tier Regional --allocation-method Static

  az network lb create -g $RG -n lb-$LOC -l $LOC --sku Standard \
    --public-ip-address pip-lb-$LOC \
    --frontend-ip-name fe-$LOC --backend-pool-name bepool-$LOC

  az network lb probe create -g $RG --lb-name lb-$LOC -n probe-http \
    --protocol Http --port 80 --path / --interval 5 --probe-threshold 2

  az network lb rule create -g $RG --lb-name lb-$LOC -n rule-http \
    --protocol Tcp --frontend-port 80 --backend-port 80 \
    --frontend-ip-name fe-$LOC --backend-pool-name bepool-$LOC \
    --probe-name probe-http --enable-tcp-reset true

  az network nic create -g $RG -n nic-vm-$LOC -l $LOC \
    --vnet-name vnet-$LOC --subnet snet-backend \
    --lb-name lb-$LOC --lb-address-pools bepool-$LOC

  az vm create -g $RG -n vm-$LOC -l $LOC \
    --image Ubuntu2204 --size Standard_B2s --nics nic-vm-$LOC \
    --admin-username $ADMIN --generate-ssh-keys \
    --custom-data cloud-init.txt
}

deploy_region $R1 10.10
deploy_region $R2 10.20
```

### Check each regional LB on its own

```bash
for R in $R1 $R2; do
  IP=$(az network public-ip show -g $RG -n pip-lb-$R --query ipAddress -o tsv)
  echo "$R ($IP): $(curl -s http://$IP)"
done
```

## 4. Global public IP and cross-region LB

```bash
az network public-ip create -g $RG -n pip-global -l $HOME_REGION \
  --sku Standard --tier Global --allocation-method Static

az network cross-region-lb create -g $RG -n glb-demo -l $HOME_REGION \
  --frontend-ip-name fe-global \
  --public-ip-address pip-global \
  --backend-pool-name bepool-global
```

## 5. Add the regional LB frontends to the global backend pool

```bash
FE1=$(az network lb frontend-ip show -g $RG --lb-name lb-$R1 -n fe-$R1 --query id -o tsv)
FE2=$(az network lb frontend-ip show -g $RG --lb-name lb-$R2 -n fe-$R2 --query id -o tsv)

az network cross-region-lb address-pool address add -g $RG \
  --lb-name glb-demo --pool-name bepool-global \
  --name be-$R1 --frontend-ip-address $FE1

az network cross-region-lb address-pool address add -g $RG \
  --lb-name glb-demo --pool-name bepool-global \
  --name be-$R2 --frontend-ip-address $FE2
```

## 6. Global load-balancing rule

```bash
az network cross-region-lb rule create -g $RG --lb-name glb-demo -n rule-global-http \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name fe-global --backend-pool-name bepool-global
```

## 7. Test

```bash
GIP=$(az network public-ip show -g $RG -n pip-global --query ipAddress -o tsv)
echo "Global IP: $GIP"
for i in {1..5}; do curl -s http://$GIP; done
```

You'll be served by the region **closest to you** by network latency. From India, that is usually `vm-westeurope`. To see the other region answer, test from a Cloud Shell or VM in the other geography.

### Regional failover test

Stop NGINX in the region that is currently answering, for example West Europe:

```bash
az vm run-command invoke -g $RG -n vm-$R2 --command-id RunShellScript \
  --scripts "sudo systemctl stop nginx"

# The regional probe marks the backend down; the global LB then routes away.
for i in {1..30}; do echo "$(date +%T) $(curl -s -m 2 http://$GIP)"; sleep 2; done
```

After a short delay, responses come from `vm-eastus`. Restore:

```bash
az vm run-command invoke -g $RG -n vm-$R2 --command-id RunShellScript \
  --scripts "sudo systemctl start nginx"
```

> To simulate a full region outage, you can also remove the backend with
> `az network cross-region-lb address-pool address remove -g $RG --lb-name glb-demo --pool-name bepool-global -n be-$R2`.

## 8. Clean up

```bash
az group delete -n $RG --yes --no-wait
```

---

## Key takeaways

| Concept | Notes |
|---|---|
| Frontend | A Standard public IP with `--tier Global`, giving a static anycast IP. |
| Backends | The frontend IP configs of **regional public Standard LBs** (IPv4/IPv6). |
| Health | Comes from the regional LBs. The global LB has no probe. |
| Routing | Nearest healthy participating region by latency, with automatic failover. |
| Client IP | Preserved end to end, because it's a pass-through LB with no proxy. |
| Limits | Layer 4 only, no TLS termination, no internal (private) frontend. For HTTP/WAF use Azure Front Door. |
