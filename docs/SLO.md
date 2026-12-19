# SLO definitions (demo API)

| SLI | Definition | SLO (30d) | Error budget |
|---|---|---|---|
| Availability | non-5xx / total requests | 99.9% | 0.1% ≈ 43.2 min downtime |
| Latency | requests < 300ms / total | 95% | 5% slow requests |

Policy: when the 30-day budget is exhausted, feature releases pause and reliability work takes
priority until the budget recovers. Alerts fire on burn rate (user impact), not on CPU/memory.
