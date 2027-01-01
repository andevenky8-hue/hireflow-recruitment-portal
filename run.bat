@echo off
if not exist venv\Scripts\python.exe (
  echo Creating Python virtual environment...
  python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
python app.py
pause
