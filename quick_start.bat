@echo off
echo 🚀 NIFTY AutoTrader - Quick Start
echo ================================
echo.
echo 1. Generating fresh access tokens...
python auth/generate_all_tokens.py
echo.
echo 2. Starting trading system...
python app.py
pause
