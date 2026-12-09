@echo off
REM One-time setup for Windows.  Usage: double-click or run  setup.bat
cd /d "%~dp0"

if "%LLM_MODEL%"=="" set LLM_MODEL=llama3.2:3b
if "%EMBED_MODEL%"=="" set EMBED_MODEL=nomic-embed-text

echo ==^> Checking Python
where python >nul 2>nul || (echo Python 3.10+ is required: https://www.python.org/downloads/ & pause & exit /b 1)

echo ==^> Creating virtual environment (.venv)
python -m venv .venv || (pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt || (pause & exit /b 1)

echo ==^> Checking Ollama
where ollama >nul 2>nul || (echo Ollama is not installed. Get it from https://ollama.com/download then re-run setup.bat & pause & exit /b 1)

echo ==^> Downloading models (one time; ~2.3 GB total)
ollama pull %EMBED_MODEL% || (echo Is the Ollama app running? Start it from the Start menu. & pause & exit /b 1)
ollama pull %LLM_MODEL%

if not exist documents mkdir documents
if not exist .env copy .env.example .env >nul

echo.
echo Setup complete. Next:
echo   .venv\Scripts\activate
echo   python ingest.py          (index files in .\documents)
echo   streamlit run app.py      (web UI, or: python chat.py)
pause
