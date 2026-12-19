# SRE Observability Lab — Golden Signals, SLOs & Error Budgets

A hands-on lab that implements the four **Golden Signals** (latency, traffic, errors, saturation),
**SLI/SLO definitions**, and **multi-window burn-rate alerting** with Prometheus, Grafana and Alertmanager —
plus a **SigNoz** stack (OpenTelemetry → ClickHouse) for trace/log investigation.
Built to practice production SRE patterns, not just dashboards.

## What this demonstrates
- Golden Signals dashboards per service (latency p50/p95/p99, request rate, error ratio, saturation)
- SLO recording rules: availability SLI, latency SLI, error-budget remaining
- Burn-rate alerts (fast burn 14.4x/1h, slow burn 6x/6h, ticket-level 3x/3d) — alert on user impact, not CPU
- A demo API with fault injection (`/slow`, `/error`) to watch budgets burn in real time
- SigNoz side-stack: OTLP traces/logs/metrics into ClickHouse, spanmetrics feeding the same SLO rules — alert on burn, investigate with traces (see `signoz/`)
- Postmortem template + incident runbook

## Quick start
```bash
docker compose up -d
# Grafana: http://localhost:3000  (admin/admin)
# Prometheus: http://localhost:9090
# Demo API: http://localhost:8080
curl localhost:8080/error   # inject errors, watch the error budget burn

# Optional: add the SigNoz stack (traces/logs UI on :3301)
docker compose -f docker-compose.yml -f signoz/docker-compose.signoz.yml up -d
```

## SLO math used here
- Availability SLO 99.9% over 30 days => error budget 0.1% ≈ **43.2 minutes** of downtime
- Burn rate = observed error ratio / budgeted error ratio
- Page when 2% of budget burns in 1 hour (14.4x) AND 5m window confirms

## Layout
```
app/            demo API (Python, prometheus_client) with fault injection
prometheus/     scrape config, recording rules, burn-rate alerts
grafana/        provisioned Golden Signals + SLO dashboards
signoz/         SigNoz stack: ClickHouse + OTel Collector (spanmetrics → Prometheus)
docs/           SLO definitions, postmortem template, runbook
```

## What I learned
Alerting on symptoms (SLO burn) instead of causes (CPU) cut noise dramatically in my production work;
this lab reproduces that pattern end-to-end so the mechanics are testable, not theoretical.

— Purushottam Borase · Senior DevOps / Platform Engineer · github.com/purushottam-borase

## Architecture
```mermaid
flowchart LR
  load[load.sh traffic mix] --> app[demo API :8080<br/>/ /slow /error /metrics]
  app -->|scrape 15s| prom[Prometheus :9090<br/>SLI recording rules]
  prom -->|burn-rate alerts| am[Alertmanager :9093]
  prom --> graf[Grafana :3000<br/>Golden Signals dashboard]
  app -->|OTLP traces/logs| otel[OTel Collector :4317<br/>spanmetrics connector]
  otel --> ch[ClickHouse] --> signoz[SigNoz :3301<br/>traces · logs · exceptions]
  otel -->|spanmetrics :8889| prom
```

## 15-minute exercise (do this once, then you can demo it live)
1. `make up` — wait ~20s for all four containers.
2. `make load` — two minutes of mixed traffic.
3. Grafana → "SRE Lab — Golden Signals & SLOs": watch traffic, error ratio,
   p95 latency and saturation move; note the burn-rate panel climbing.
4. Prometheus → Alerts: `SLOFastBurn` should be pending/firing (15% errors is
   ~150x budget). Alertmanager UI shows it grouped by severity.
5. Stop the load, wait 5 minutes: the 5m window recovers and the page alert
   resolves — that is why multi-window alerts reset fast without flapping.
6. Write the postmortem from `docs/postmortem-template.md` as if it were real.

## Design choices worth explaining
- **Alert on symptoms, not causes:** pages fire on user-visible error-budget
  burn, never on CPU. CPU is a dashboard, not a page.
- **Multi-window burn alerts:** long window = budget impact, short window =
  still happening. Fewer false pages, fast auto-resolve.
- **/metrics excluded from the SLI:** scrape traffic is not user traffic;
  counting it would dilute the error ratio and hide real incidents.
