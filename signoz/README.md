# SigNoz in this lab — traces, logs and metrics in one backend

The main lab answers *"is the SLO burning?"* with Prometheus recording rules
and burn-rate alerts. SigNoz answers the next question — *"show me the exact
requests that burned it"* — with trace waterfalls, exception tracking and a
log explorer, all on OpenTelemetry data stored in ClickHouse.

I run both because they are good at different things, and because
instrumenting once with OpenTelemetry and fanning out is the pattern that
scales: no vendor SDK lock-in, and each backend gets the signal shape it
handles best.

## Architecture

```
demo API ──OTLP──▶ OTel Collector ──▶ ClickHouse ──▶ SigNoz UI (:3301)
                        │
                        └──spanmetrics──▶ Prometheus exporter (:8889)
                                              │
                        Prometheus (main lab) ┘  → SLI rules → burn-rate alerts
```

The `spanmetrics` connector derives RED metrics (rate, errors, duration
histograms) from spans, so the lab's existing SLO recording rules and
multi-window burn-rate alerts keep working — now fed by traces as well as
the app's native Prometheus metrics. Exemplars link a burn-rate alert
straight to example traces in SigNoz.

## Run it

```bash
# from the repo root — main lab + SigNoz stack together
docker compose -f docker-compose.yml -f signoz/docker-compose.signoz.yml up -d

# SigNoz UI:  http://localhost:3301
# Grafana:    http://localhost:3000
# Demo API:   http://localhost:8080
```

Send OTLP from any instrumented service to `localhost:4317` (gRPC) or
`localhost:4318` (HTTP). For the demo API, auto-instrument without code
changes:

```bash
pip install opentelemetry-distro opentelemetry-exporter-otlp
opentelemetry-bootstrap -a install
OTEL_SERVICE_NAME=demo-api \
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 \
opentelemetry-instrument python app/app.py
```

## What to look at

1. **Traces** — hit `/slow`, then open the trace waterfall in SigNoz: the
   0.4–1.2 s sleep shows up as span duration, and the latency histogram in
   the spanmetrics output matches the Prometheus latency SLI.
2. **Exceptions** — hit `/error` a few times; SigNoz groups the 500s under
   Exceptions with counts per service — the same errors the availability
   SLI counts, but with the failing traces attached.
3. **Logs** — structured logs land in ClickHouse next to the traces, so a
   trace ID pivots to its logs without a second system.
4. **Alerts** — burn-rate alerts still fire from Prometheus/Alertmanager
   (the SLO layer), while SigNoz handles investigation. Alert on symptoms,
   investigate with traces.

## Prometheus/Grafana vs SigNoz — when I reach for which

| Question | Tool | Why |
|---|---|---|
| Is the error budget burning? | Prometheus + Alertmanager | Recording rules + multi-window burn alerts are purpose-built for SLO paging |
| Which requests failed, and where? | SigNoz traces | Waterfalls + exception grouping beat label cardinality gymnastics |
| What did the service log at 03:12? | SigNoz logs | ClickHouse columnar queries over logs+traces in one place |
| Golden Signals dashboard for the team | Grafana | Provisioned dashboards, mature alerting UX |
| Cost at high cardinality | SigNoz/ClickHouse | Columnar storage handles high-cardinality trace data cheaper than TSDB labels |

## On Kubernetes (EKS)

In production I deploy SigNoz with its Helm chart (`signoz/signoz`) on EKS,
ClickHouse on gp3-backed StatefulSets, and the OTel Collector as a DaemonSet
+ gateway deployment: agents batch and tail-sample, the gateway fans out to
ClickHouse and Prometheus remote-write. The collector config in this folder
is the same shape, minus the k8s processors (`k8sattributes`,
`resourcedetection`).

## Files

- `docker-compose.signoz.yml` — SigNoz stack (ClickHouse, ZooKeeper, SigNoz, collector)
- `otel-collector-config.yaml` — OTLP in → ClickHouse + spanmetrics → Prometheus out

— Purushottam Borase · Senior DevOps / Platform Engineer · github.com/purushottam-borase
