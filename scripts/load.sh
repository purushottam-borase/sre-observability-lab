
#!/usr/bin/env bash
# Drive a realistic mix so every Golden Signal moves: mostly OK traffic,
# some slow requests (latency), some errors (error budget).
# Usage: ./scripts/load.sh [seconds]   (default 120)
set -euo pipefail
DUR="${1:-120}"
END=$((SECONDS + DUR))
echo "Loading http://localhost:8080 for ${DUR}s (mix: 70% /, 15% /slow, 15% /error)"
while [ $SECONDS -lt $END ]; do
  r=$((RANDOM % 100))
  if [ $r -lt 70 ]; then curl -s -o /dev/null http://localhost:8080/ &
  elif [ $r -lt 85 ]; then curl -s -o /dev/null http://localhost:8080/slow &
  else curl -s -o /dev/null http://localhost:8080/error & fi
  sleep 0.2
done
wait
echo "Done. Open Grafana (localhost:3000) and Alertmanager (localhost:9093)."
