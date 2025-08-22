@echo off
REM UPI Screenshot Detector - Enhanced Setup Script for Windows
echo 🚀 Setting up Enhanced UPI Screenshot Detector...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo ⬆️ Upgrading pip...
python -m pip install --upgrade pip

REM Install core dependencies first
echo 📚 Installing core dependencies...
pip install fastapi uvicorn python-multipart

REM Install computer vision dependencies
echo 🖼️ Installing computer vision dependencies...
pip install opencv-python pillow easyocr

REM Install ML dependencies
echo 🤖 Installing machine learning dependencies...
pip install scikit-learn numpy pandas scipy joblib

REM Install image processing dependencies
echo 🎨 Installing advanced image processing...
pip install scikit-image matplotlib imageio imagehash

REM Install remaining dependencies
echo 📋 Installing remaining dependencies...
pip install -r server/requirements.txt

REM Create necessary directories
echo 📁 Creating directories...
mkdir models 2>nul
mkdir temp 2>nul
mkdir logs 2>nul
mkdir server\models 2>nul

REM Test installation
echo 🧪 Testing installation...
python -c "try: import fastapi, cv2, numpy, easyocr, sklearn; print('✅ All core dependencies installed successfully!'); except ImportError as e: print(f'❌ Missing dependency: {e}')"

echo.
echo 🎉 Setup complete! 
echo.
echo To start the backend server:
echo   cd server
echo   python main.py
echo.
echo To start the frontend:
echo   cd client
echo   npm install
echo   npm run dev
echo.
pause
