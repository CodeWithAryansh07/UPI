#!/bin/bash

# UPI Screenshot Detector - Enhanced Setup Script
echo "🚀 Setting up Enhanced UPI Screenshot Detector..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
python -m pip install --upgrade pip

# Install core dependencies first
echo "📚 Installing core dependencies..."
pip install fastapi uvicorn python-multipart

# Install computer vision dependencies
echo "🖼️ Installing computer vision dependencies..."
pip install opencv-python pillow easyocr

# Install ML dependencies
echo "🤖 Installing machine learning dependencies..."
pip install scikit-learn numpy pandas scipy joblib

# Install deep learning dependencies (optional - may take time)
echo "🧠 Installing deep learning dependencies..."
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Install image processing dependencies
echo "🎨 Installing advanced image processing..."
pip install scikit-image matplotlib imageio imagehash

# Install remaining dependencies
echo "📋 Installing remaining dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p models
mkdir -p temp
mkdir -p logs

# Test installation
echo "🧪 Testing installation..."
python -c "
try:
    import fastapi
    import cv2
    import numpy
    import easyocr
    import sklearn
    print('✅ All core dependencies installed successfully!')
except ImportError as e:
    print(f'❌ Missing dependency: {e}')
"

# Optional: Test PyTorch installation
python -c "
try:
    import torch
    print(f'✅ PyTorch installed: {torch.__version__}')
except ImportError:
    print('⚠️ PyTorch not available (optional for enhanced features)')
"

echo "🎉 Setup complete! Run the following to start the server:"
echo "   cd server"
echo "   python main.py"
