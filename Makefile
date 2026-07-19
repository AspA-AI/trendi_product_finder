.PHONY: backend frontend dev backend-test frontend-build clean-backend restart-backend stop-all stop-ports

BACKEND_PORT ?= 8001
BACKEND_URL ?= http://127.0.0.1:$(BACKEND_PORT)
PORTS ?= 3000 8000 8001

backend:
	@python3 -c "import socket, sys; s=socket.socket(); s.settimeout(0.5); rc=s.connect_ex(('127.0.0.1', int('$(BACKEND_PORT)'))); s.close(); sys.exit(0 if rc == 0 else 1)" && \
		echo "Backend already running on $(BACKEND_PORT)" || \
		exec python3 -m trendi_product_finder.webapp --no-browser --port $(BACKEND_PORT)

frontend:
	cd frontend && BACKEND_URL=$(BACKEND_URL) npm run dev

dev:
	@bash -lc 'set -euo pipefail; \
	if python3 -c "import socket, sys; s=socket.socket(); s.settimeout(0.5); rc=s.connect_ex((\"127.0.0.1\", int(\"$(BACKEND_PORT)\"))); s.close(); sys.exit(0 if rc == 0 else 1)"; then \
		echo "Backend already running on $(BACKEND_PORT)"; \
		cd frontend && BACKEND_URL=$(BACKEND_URL) npm run dev; \
	else \
		python3 -m trendi_product_finder.webapp --no-browser --port $(BACKEND_PORT) >/tmp/trendi-product-finder-backend.log 2>&1 & \
		backend_pid=$$!; \
		trap "kill $$backend_pid >/dev/null 2>&1 || true" EXIT INT TERM; \
		cd frontend && BACKEND_URL=$(BACKEND_URL) npm run dev; \
	fi'

backend-test:
	python3 -m unittest tests.test_demand_capture tests.test_ranker tests.test_service tests.test_webapp_summary

frontend-build:
	cd frontend && npm run build

clean-backend:
	@pkill -f "python3 -m trendi_product_finder.webapp" || true
	@pkill -f "trendi_product_finder.webapp" || true

restart-backend: clean-backend backend

stop-all:
	@for port in $(PORTS); do \
		lsof -tiTCP:$$port -sTCP:LISTEN | xargs -r kill -9 >/dev/null 2>&1 || true; \
	done
	@pkill -f "python3 -m trendi_product_finder.webapp" || true
	@pkill -f "trendi_product_finder.webapp" || true
	@pkill -f "next dev" || true
	@pkill -f "next start" || true
	@pkill -f "npm run dev" || true

stop-ports: stop-all
