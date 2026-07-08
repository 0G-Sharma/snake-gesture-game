@echo off
cd /d "%~dp0"
call .\.venv\Scripts\activate
python gesture_snake_game.py
pause
