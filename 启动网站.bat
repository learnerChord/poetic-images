@echo off
chcp 65001 >nul
title 图诗 - 一键启动
cd /d "%~dp0"

set LOG=%TEMP%\tushi-startup.log
>"%LOG%" echo [图诗启动日志] %date% %time%

echo ============================================
echo           图 诗 —— 给图片写诗
echo ============================================
echo.

:: 1. 检查 Python
echo [1/5] 检查 Python...
python --version >>"%LOG%" 2>&1
if %errorlevel% neq 0 (
    echo [错误] 你的电脑没有安装 Python！
    echo 请先安装 Python（勾选 Add to PATH）：
    echo https://www.python.org/downloads/
    echo.
    echo 详细错误请查看：%LOG%
    pause
    exit /b 1
)
python --version
echo [OK] Python 已安装

:: 2. 检查 pip
echo [2/5] 检查 pip...
pip --version >>"%LOG%" 2>&1
if %errorlevel% neq 0 (
    echo [错误] pip 不可用，请重新安装 Python 并勾选 "Add Python to PATH"
    pause
    exit /b 1
)
echo [OK] pip 正常

:: 3. 检查 API Key 配置
echo [3/5] 检查 API Key...
if not exist ".streamlit\secrets.toml" (
    echo [提示] 未找到 .streamlit\secrets.toml
    echo        请新建该文件，写入一行：
    echo        QWEN_API_KEY = "你的千问API Key"
    echo        Key 获取地址：https://bailian.console.aliyun.com/
    echo.
    pause
    exit /b 1
)
echo [OK] API Key 配置存在

:: 4. 安装依赖
echo [4/5] 安装依赖（首次较慢，请等待）...
pip install -r requirements.txt >>"%LOG%" 2>&1
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败，常见原因：
    echo   - 网络不好（尝试更换 WiFi 或开热点）
    echo   - pip 需要升级：python -m pip install --upgrade pip
    echo.
    echo 详细错误请查看：%LOG%
    pause
    exit /b 1
)
echo [OK] 依赖安装完成

:: 5. 检查 streamlit
echo [5/5] 检查 Streamlit...
python -c "import streamlit; print(streamlit.__version__)" >>"%LOG%" 2>&1
if %errorlevel% neq 0 (
    echo [错误] Streamlit 未安装成功，请重试
    pause
    exit /b 1
)
echo [OK] Streamlit 正常

echo.
echo ============================================
echo  所有检查通过，正在启动网站...
echo ============================================
echo.

:: 找一个可用端口
set PORT=8501
python -c "import socket; s=socket.socket(); s.connect(('localhost',%PORT%)); s.close();" >nul 2>&1
if %errorlevel% equ 0 (
    echo [提示] 端口 %PORT% 被占用，尝试使用 8502...
    set PORT=8502
)

:: 在后台启动 Streamlit（避免阻塞，失败时窗口保留）
echo 正在启动 Streamlit... 请勿关闭此窗口！
start "图诗 Streamlit 服务端" cmd /k "cd /d "%~dp0" && streamlit run app.py --server.port=%PORT% --server.address=127.0.0.1"

:: 等 5 秒让 Streamlit 起来
echo 等待 Streamlit 启动...
timeout /t 5 /nobreak >nul

:: 测试端口是否通了
python -c "import socket; s=socket.socket(); s.settimeout(2); s.connect(('127.0.0.1',%PORT%)); s.close()" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [警告] Streamlit 似乎没启动成功...
    echo 可能原因：
    echo   1. Python 版本过低（需要 3.10+）
    echo   2. 网络代理/VPN 冲突
    echo   3. 杀毒软件拦截了 Python
    echo.
    echo 详细日志：%LOG%
    echo 如果解决不了，请截图「图诗 Streamlit 服务端」黑窗口的内容给我
    pause
    exit /b 1
)

echo.
echo [OK] Streamlit 已启动！
echo.
echo 正在打开浏览器...
echo 如果浏览器没自动打开，请手动访问：
echo.
echo     http://127.0.0.1:%PORT%
echo.
echo ============================================
echo  网站运行中，请勿关闭此窗口！
echo ============================================
start "" "http://127.0.0.1:%PORT%"

:: 保持窗口不关闭
pause
