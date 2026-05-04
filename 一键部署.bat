@echo off
echo ================================================
echo  智能点餐系统 - 一键部署脚本
echo ================================================
echo.
echo 正在启动后端服务...
start cmd /k "cd /d %~dp0 && pip install -r requirements.txt && python server.py"

echo.
echo 正在启动管理后台...
timeout /t 3 /nobreak >nul
start cmd /k "cd /d %~dp0 && streamlit run streamlit_app.py"

echo.
echo 服务已启动！
echo.
echo 访问地址：
echo   首页:        http://localhost:8000/home.html
echo   顾客点餐:    http://localhost:8000/index.html
echo   厨师接单:    http://localhost:8000/kitchen.html
echo   管理后台:    http://localhost:8501
echo.
echo 按任意键打开浏览器...
pause >nul
start http://localhost:8000/home.html