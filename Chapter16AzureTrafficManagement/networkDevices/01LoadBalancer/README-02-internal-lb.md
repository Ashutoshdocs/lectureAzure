# Azure Internal (Private) Standard Load Balancer – End-to-End Demo

Set up an **internal Load Balancer (ILB)** with a private frontend IP. It balances HTTP across two backend VMs. A separate client VM in another subnet calls the ILB. A NAT Gateway gives the backend VMs outbound internet access so they can install packages, because an ILB provides **no** outbound connectivity.

```
   vnet-ilb 10.1.0.0/16
   ┌──────────────────────────────────────────────────────────┐
   │ snet-client 10.1.2.0/24        snet-backend 10.1.1.0/24  │
   │ ┌──────────┐   HTTP :80    ┌──────────────┐             │
   │ │ vm-client│ ────────────► │ ilb-demo     │ 10.1.1.100  │
   │ └──────────┘               │ probe + rule │             │
   │                            └──┬────────┬──┘             │
   │                          ┌────▼──┐ ┌───▼───┐            │
   │                          │  vm1  │ │  vm2  │  NGINX     │
   │                          └───┬───┘ └───┬───┘            │
   │                              └──NAT GW─┘ (outbound only)│
   └──────────────────────────────────────────────────────────┘
```

---

## Prerequisites

- Azure subscription and Azure CLI 2.60+ (or Cloud Shell Bash), with `az login` done

## 1. Variables

```bash
RG=rg-lb-internal-demo
LOC=eastus
VNET=vnet-ilb
SNET_BE=snet-backend
SNET_CL=snet-client
NSG=nsg-backend
LB=ilb-demo
FE=fe-private
FE_IP=10.1.1.100
POOL=bepool
PROBE=probe-http
RULE=rule-http
NATGW=natgw-backend
ADMIN=azureuser
```

## 2. Resource group and network

```bash
az group create -n $RG -l $LOC

az network vnet create -g $RG -n $VNET \
  --address-prefixes 10.1.0.0/16 \
  --subnet-name $SNET_BE --subnet-prefixes 10.1.1.0/24

az network vnet subnet create -g $RG --vnet-name $VNET \
  -n $SNET_CL --address-prefixes 10.1.2.0/24
```

## 3. NSG for the backend subnet

```bash
az network nsg create -g $RG -n $NSG

az network nsg rule create -g $RG --nsg-name $NSG -n Allow-HTTP-from-VNet \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes VirtualNetwork --destination-port-ranges 80

az network vnet subnet update -g $RG --vnet-name $VNET -n $SNET_BE \
  --network-security-group $NSG
```

## 4. NAT Gateway (outbound access for backend VMs)

```bash
az network public-ip create -g $RG -n pip-natgw --sku Standard --allocation-method Static

az network nat gateway create -g $RG -n $NATGW \
  --public-ip-addresses pip-natgw --idle-timeout 4

az network vnet subnet update -g $RG --vnet-name $VNET -n $SNET_BE \
  --nat-gateway $NATGW
```

## 5. Internal load balancer

```bash
az network lb create -g $RG -n $LB --sku Standard \
  --vnet-name $VNET --subnet $SNET_BE \
  --private-ip-address $FE_IP \
  --frontend-ip-name $FE \
  --backend-pool-name $POOL

az network lb probe create -g $RG --lb-name $LB -n $PROBE \
  --protocol Http --port 80 --path / --interval 5 --probe-threshold 2

az network lb rule create -g $RG --lb-name $LB -n $RULE \
  --protocol Tcp --frontend-port 80 --backend-port 80 \
  --frontend-ip-name $FE --backend-pool-name $POOL \
  --probe-name $PROBE --idle-timeout 4 --enable-tcp-reset true
```

> You can omit `--private-ip-address` to get a dynamic IP from the subnet. Add `--zone 1 2 3` (zone-redundant is the default in zonal regions) as needed.

## 6. Backend VMs

```bash
cat > cloud-init.txt <<'EOF'
#cloud-config
packages:
  - nginx
runcmd:
  - echo "Hello from $(hostname) via ILB" > /var/www/html/index.html
  - systemctl restart nginx
EOF

for i in 1 2; do
  az network nic create -g $RG -n nic-vm$i \
    --vnet-name $VNET --subnet $SNET_BE \
    --lb-name $LB --lb-address-pools $POOL

  az vm create -g $RG -n vm$i \
    --image Ubuntu2204 --size Standard_B2s \
    --nics nic-vm$i --zone $i \
    --admin-username $ADMIN --generate-ssh-keys \
    --custom-data cloud-init.txt --no-wait
done
```

## 7. Client VM (not in the backend pool)

```bash
az vm create -g $RG -n vm-client \
  --image Ubuntu2204 --size Standard_B2s \
  --vnet-name $VNET --subnet $SNET_CL \
  --public-ip-address "" --nsg "" \
  --admin-username $ADMIN --generate-ssh-keys

az vm wait -g $RG -n vm1 --created
az vm wait -g $RG -n vm2 --created
```

> **Why a separate client?** A backend VM that calls the ILB frontend may be sent back to *itself* ("hairpin"), and that flow fails. Always test from a VM outside the backend pool.

## 8. Test (no SSH needed, uses Run Command)

```bash
az vm run-command invoke -g $RG -n vm-client --command-id RunShellScript \
  --scripts "for i in \$(seq 1 10); do curl -s --no-keepalive http://$FE_IP; done" \
  --query "value[0].message" -o tsv
```

Expected: responses from both `vm1` and `vm2`.

### Failover test

```bash
az vm run-command invoke -g $RG -n vm2 --command-id RunShellScript \
  --scripts "sudo systemctl stop nginx"
sleep 15
az vm run-command invoke -g $RG -n vm-client --command-id RunShellScript \
  --scripts "for i in \$(seq 1 5); do curl -s http://$FE_IP; done" \
  --query "value[0].message" -o tsv      # only vm1
az vm run-command invoke -g $RG -n vm2 --command-id RunShellScript \
  --scripts "sudo systemctl start nginx"
```

### Extra: HA Ports (for NVAs/firewalls)

ILB only: one rule balances **all ports and protocols**:

```bash
az network lb rule create -g $RG --lb-name $LB -n rule-haports \
  --protocol All --frontend-port 0 --backend-port 0 \
  --frontend-ip-name $FE --backend-pool-name $POOL --probe-name $PROBE
```

(Remove `rule-http` first if you test this, because they would overlap on the same frontend.)

## 9. Clean up

```bash
az group delete -n $RG --yes --no-wait
```

---

## Key takeaways

| Concept | Notes |
|---|---|
| Frontend | A private IP from a subnet, reachable from the VNet, peered VNets, VPN or ExpressRoute. |
| Outbound | An ILB gives **no** internet egress. Use a NAT Gateway, Azure Firewall, or a public LB outbound rule. |
| Hairpin | A backend VM can't reliably reach its own ILB frontend. |
| HA Ports | `--protocol All --frontend-port 0 --backend-port 0`, the usual pattern for NVA high availability. |
