
.PHONY: up load down logs ps
up:
	docker compose up -d --build
	@echo "Grafana http://localhost:3000 (admin/admin) | Prometheus http://localhost:9090 | Alertmanager http://localhost:9093 | API http://localhost:8080"
load:
	./scripts/load.sh 120
down:
	docker compose down
logs:
	docker compose logs -f
ps:
	docker compose ps
