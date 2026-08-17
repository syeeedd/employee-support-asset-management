# Employee Support & Asset Management System

A portfolio-ready full-stack IT support project demonstrating React, REST APIs, SQLite, authentication, CRUD operations, ticket management, asset tracking, and dashboard reporting.

## Stack
- Frontend: React + Vite
- Backend: Python + FastAPI
- Database: SQLite (easy to run locally)
- API: REST
- Authentication: JWT
- Deployment-ready structure

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

API: http://localhost:8000
Swagger docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Demo login
Email: admin@example.com
Password: admin123

This is a portfolio/demo project. Change the demo credentials before production use.
