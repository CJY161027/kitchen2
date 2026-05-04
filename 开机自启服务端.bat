@echo off
echo 正在启动智能点餐系统服务端...
cd /d "c:\Users\Administrator\Desktop\jjjj"
start "" uvicorn server:app --host 0.0.0.0 --port 8000
echo 服务端已启动，请在浏览器访问 http://localhost:8000
pause