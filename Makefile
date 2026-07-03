setup:
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example — add your OPENROUTER_API_KEY")
	pip install -r requirements.txt

install:
	pip install -r requirements.txt

frontend-install:
	cd frontend && npm install

frontend-build:
	cd frontend && npm run build

test:
	pytest -q

# ── Dev: two processes (Vite hot-reload proxies /api → FastAPI) ──────────────
dev-api:
	uvicorn server.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	cd frontend && npm run dev

dev:
	@echo "Starting FastAPI (:8000) and Vite (:5173). Open http://localhost:5173"
	@$(MAKE) -j2 dev-api dev-web

# ── Prod / single-port local run: FastAPI serves the built SPA + /api ────────
run: frontend-build
	uvicorn server.main:app --host 0.0.0.0 --port 8080

# ── Legacy Marimo app (kept during the transition) ──────────────────────────
marimo:
	marimo edit app.py

docker-build:
	docker build -t slide-maker .

docker-run:
	docker run -p 8080:8080 --env-file .env slide-maker
