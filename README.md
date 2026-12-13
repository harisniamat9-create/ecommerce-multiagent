# AI E-Commerce Multi-Agent (LangGraph + Gemini + FastAPI)

backend/  -> FastAPI + aapka LangGraph agent (ecom_agent.py) + SQLite (database.py)
frontend/ -> index.html chat UI

## Configuration Steps
1. Python 3.10+ install karein (Add to PATH tick karein).
2. Project folder mein CMD kholein.
3. Backend:
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   notepad .env            <- GOOGLE_API_KEY (aur optional LangSmith keys) likhein
   uvicorn main:app --reload --port 8000
4. Frontend (naya CMD):
   cd frontend
   python -m http.server 3000
5. Browser: http://localhost:3000
   Frontend ready + Backend ready dono green -> chat chalegi.

## GitHub Push
git init
git config --global user.name "YOUR_GITHUB_USERNAME"
git config --global user.email "YOUR_GITHUB_EMAIL"
git add .
git status        (.env, .venv, *.db list mein NAHI hone chahiye)
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
