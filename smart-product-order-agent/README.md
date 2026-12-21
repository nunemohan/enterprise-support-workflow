# Smart Product Order Agent

A small production-style learning project demonstrating LangChain tools, LangGraph orchestration, PostgreSQL persistence, and eight reliability patterns.

## Prerequisites
- Python 3.11+
- Docker Desktop with Docker Compose
- Git
- VS Code

## 1. Open the project
Extract this ZIP, then open the `smart-product-order-agent` folder in VS Code.

## 2. Create and activate a virtual environment (Windows PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Configure environment
```powershell
Copy-Item .env.example .env
```
Edit `.env` and add your OpenAI API key when we reach the LLM integration. Do not commit `.env`.

## 4. Start PostgreSQL and Redis
```powershell
docker compose up -d
docker compose ps
```

PostgreSQL: `localhost:5432`, database `smart_order_db`.
Redis: `localhost:6379`.

## 5. Run the starter API
```powershell
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000/docs` and test `GET /health`.

## 6. Initialize Git locally
```powershell
git init
git add .
git commit -m "Initial project scaffold"
```

## 7. Publish to GitHub
Create an **empty** repository on GitHub named `smart-product-order-agent` (do not initialize it with a README or .gitignore). Then run:
```powershell
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/smart-product-order-agent.git
git push -u origin main
```
Replace `YOUR_GITHUB_USERNAME` with your GitHub username. GitHub may open a browser to authenticate.

## Project scope
We will implement in stages:
1. Multiple tool calls (sequential and parallel)
2. Timeouts
3. Retry and exponential backoff with jitter
4. PostgreSQL-backed idempotency
5. Circuit breaker
6. Rate limiting
7. Fallbacks and tests

This is a learning MVP scaffold, not a fully production-hardened payment system.
