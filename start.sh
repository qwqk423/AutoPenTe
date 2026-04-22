#!/bin/bash
# AutoPenTe Linux Startup Script

echo "Starting AutoPenTe on Linux..."

# 激活 Conda 环境
echo "Activating conda environment..."
source ~/anaconda3/bin/activate AutoPenTe 2>/dev/null || source /opt/anaconda3/bin/activate AutoPenTe 2>/dev/null || conda activate AutoPenTe

# 启动后端
echo "Starting backend server..."
cd backend
python -m uvicorn app:app --host 0.0.0.0 --port 8002 --reload &
BACKEND_PID=$!
cd ..

# 启动前端
echo "Starting frontend dev server..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo "AutoPenTe started!"
echo "Backend: http://localhost:8002"
echo "Frontend: http://localhost:3000"
echo "Press Ctrl+C to stop all services"

# 等待中断信号
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
