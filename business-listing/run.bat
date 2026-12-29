@echo off
rem Sets up whatever is missing, then starts the app. Safe to run every time.
cd /d "%~dp0"
if not exist venv\Scripts\python.exe echo Creating the Python environment...
if not exist venv\Scripts\python.exe python -m venv venv
if not exist venv\Scripts\python.exe echo Install Python 3.10 or newer from python.org, then run this again.
if not exist venv\Scripts\python.exe exit /b 1
rem An older copy of the app installed llama-cpp-python without support for graphics cards.
if exist venv\Lib\site-packages\llama_cpp if not exist venv\Lib\site-packages\llama_cpp\lib\ggml-vulkan.dll venv\Scripts\python.exe -m pip uninstall -y llama-cpp-python
venv\Scripts\python.exe -c "import flask, mysql.connector, numpy, sherpa_onnx, ctranslate2, sentencepiece, sys, platform; from importlib.util import find_spec; sys.exit(platform.machine() == 'AMD64' and not find_spec('llama_cpp'))" 2>nul || venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
venv\Scripts\python.exe -m app.models.database.setup || exit /b 1
venv\Scripts\python.exe -W ignore -m app.models.ai.download --if-missing
echo.
echo Open http://127.0.0.1:5000 and sign in with jonathan@bizznalatics.com / Demo@1234
echo Press Ctrl+C to stop.
venv\Scripts\python.exe run.py
