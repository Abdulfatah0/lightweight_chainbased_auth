@echo off
setlocal
cd /d %~dp0
echo Installing required Python packages...
python -m pip install -r requirements.txt
echo Initializing SQLite database...
python database\init_db.py
echo Starting Gateway Validator on http://0.0.0.0:5000
python app.py

