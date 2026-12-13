@echo off
cd backend
if not exist venv ( python -m venv venv )
call venv\Scripts\activate
pip install -r requirements.txt
if not exist .env (
  copy .env.example .env
  echo .env ban gayi - GOOGLE_API_KEY likh kar save karein, phir dobara run karein
  notepad .env
  exit /b
)
uvicorn main:app --reload --port 8000
