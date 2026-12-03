# Demo 2 — Event-Driven Worker, KEDA and Scale to Zero

## What it demonstrates
A background worker consumes Azure Storage Queue messages. The Container Apps KEDA Azure Queue scaler observes queue depth, starts replicas when messages arrive, can add replicas as backlog grows, and scales back to zero when idle.

## Architecture
```text
Producer -> Azure Storage Queue (work-items)
                    |
              KEDA queue scaler
             target queueLength=5
                    |
                    v
        Container Apps worker app
        min replicas 0 / max replicas 10
```

## Deploy
```bash
chmod +x scripts/*.sh
./scripts/deploy.sh
```
Creates ACR, Storage Account and queue, Log Analytics, Container Apps environment, and a worker app with no public ingress. The teaching lab stores the Storage connection string as a Container Apps secret for the worker and scaler. For production, prefer managed identity where supported and avoid connection strings.

## Run the experiment
Confirm the scale settings:
```bash
source scripts/lab.env
az containerapp show -g "$RG" -n "$APP" --query properties.template.scale -o json
```
Enqueue 30 items:
```bash
./scripts/enqueue.sh 30
```
Observe replica count and logs:
```bash
./scripts/status.sh
```
Each item takes eight seconds to process so there is time to observe scaling. KEDA polling and replica startup take time; wait and run status again. After the queue drains and the scaler detects the empty queue, replicas should return to zero.

## Teaching points
Event-driven scaling vs CPU scaling, KEDA, scale-to-zero, parallel replicas, and max-replica guardrails. This is a continuously running event-driven Container App. For finite run-to-completion tasks, Azure Container Apps Jobs are a separate feature.

## Troubleshooting
- If `az containerapp` is unavailable: `az extension add --name containerapp --upgrade`.
- If messages are not processed, inspect console logs and verify queue/secret configuration.
- If scaling is delayed, allow for KEDA polling and replica startup.
- Check ACR name availability, quota, and permissions if image build fails.

## Cleanup
```bash
./scripts/cleanup.sh
```
