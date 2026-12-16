@echo off
REM 윈도우 작업 스케줄러에 등록해서 PC에서 주기적으로 돌릴 때 사용
chcp 65001 > nul
cd /d "%~dp0"
python monitor.py >> monitor.log 2>&1
