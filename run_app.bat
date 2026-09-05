@echo off
echo ========================================================
echo   Legal Operations Lease Agreement Review Assistant
echo   Track ID: PS05 - Grounded Evidence AI
echo ========================================================
start "Backend (FastAPI)" cmd /k "cd backend && python main.py"
start "Frontend (Vite)" cmd /k "cd frontend && npm run dev"
echo Both servers are starting!
echo Backend: http://127.0.0.1:8000 (Swagger: http://127.0.0.1:8000/docs)
echo Frontend: http://localhost:5173
