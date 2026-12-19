@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

set "APP_PORT=8000"
set "PYTHON_CMD=python"

rem ---- 1. 准备 .env ----
if not exist ".env" (
  if exist ".env.example" (
    copy /y ".env.example" ".env" >nul
    echo [提示] 未找到 .env，已从 .env.example 复制一份。
    echo        请编辑 .env 填写 AI_API_KEY（或在网页“设置”页填写 API Key）后重新启动。
  ) else (
    echo [警告] 未找到 .env 与 .env.example，将使用默认配置（未配置 AI Key 时判分不可用）。
  )
)

rem ---- 2. 读取 .env 中的 APP_PORT（如配置且为纯数字）----
if exist ".env" (
  for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
    if /i "%%A"=="APP_PORT" set "APP_PORT=%%B"
  )
)
set "APP_PORT=%APP_PORT: =%"
if "%APP_PORT%"=="" set "APP_PORT=8000"

rem ---- 3. 检查 Python ----
where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未检测到 python。请先安装 Python 3.10+ 并勾选 "Add python.exe to PATH"。
  pause
  exit /b 1
)

rem ---- 4. 检查依赖（缺则自动 pip install）----
python -c "import fastapi, uvicorn, httpx, dotenv, pydantic, multipart, openpyxl" >nul 2>nul
if errorlevel 1 (
  echo [提示] 缺少后端依赖，正在执行：python -m pip install -r backend\requirements.txt
  python -m pip install -r "backend\requirements.txt"
  if errorlevel 1 (
    echo [错误] 依赖安装失败。请检查网络或手动执行：python -m pip install -r backend\requirements.txt
    pause
    exit /b 1
  )
)

echo.
echo ============================================================
echo   高中数学压轴题 · 限时思路训练
echo   访问地址: http://127.0.0.1:%APP_PORT%
echo   （请用 Chrome / Edge 打开；localhost 下麦克风可用）
echo   按 Ctrl+C 停止服务
echo ============================================================
echo.

start "" "http://127.0.0.1:%APP_PORT%"
python -m uvicorn backend.app:app --host 127.0.0.1 --port %APP_PORT%

echo.
echo 服务已停止。
pause
endlocal