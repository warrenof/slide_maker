setup:
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example — add your OPENROUTER_API_KEY")
	pip install -r requirements.txt

install:
	pip install -r requirements.txt

test:
	pytest -q

dev:
	marimo edit app.py

run:
	marimo run app.py --host 0.0.0.0 --port 8080

docker-build:
	docker build -t slide-maker .

docker-run:
	docker run -p 8080:8080 --env-file .env slide-maker
