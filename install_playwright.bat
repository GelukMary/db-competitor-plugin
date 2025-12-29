@echo off
echo ========================================
echo  安装 Playwright 实时爬虫支持
echo ========================================
echo.

echo [1/2] 安装 Playwright Python 包...
pip install playwright

if %errorlevel% neq 0 (
    echo.
    echo 错误: Playwright 安装失败
    pause
    exit /b 1
)

echo.
echo [2/2] 下载 Chromium 浏览器 (约150MB)...
playwright install chromium

if %errorlevel% neq 0 (
    echo.
    echo 错误: Chromium 下载失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo  安装完成!
echo ========================================
echo.
echo 现在可以使用实时爬取功能:
echo   POST /api/collect/live
echo.
echo 重启服务后生效:
echo   python server.py
echo.
pause
