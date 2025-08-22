# UPI Screenshot Detector - Setup & Testing Guide

## Prerequisites

### Python Requirements
- Python 3.8 or higher
- pip package manager

### Node.js Requirements  
- Node.js 18 or higher
- npm package manager

## Installation Steps

### 1. Backend Setup (Python FastAPI)

```bash
cd server
pip install -r requirements.txt
```

**Note**: Some packages like `easyocr` and `opencv-python` may take time to install.

### 2. Frontend Setup (Next.js)

```bash
cd client
npm install --legacy-peer-deps
```

## Running the Application

### Option 1: Automated Start (Windows)
Double-click `start_project.bat` in the root directory.

### Option 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd server
python main.py
```

**Terminal 2 - Frontend:**
```bash
cd client
npm run dev
```

## Testing the Setup

### Backend API Test
```bash
cd server
python test_api.py
```

### Manual Testing
1. Open browser: http://localhost:3000
2. Upload a UPI screenshot
3. Check the analysis results

## Expected Output

### Genuine Screenshot:
- Status: "genuine"
- Confidence: 0.7-1.0
- Extracted fields populated
- Few or no anomalies

### Tampered Screenshot:
- Status: "tampered"  
- Confidence: 0.0-0.6
- Multiple anomalies detected
- Metadata inconsistencies

## Troubleshooting

### Backend Issues

**ImportError for packages:**
```bash
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

**OCR not working:**
- EasyOCR downloads models on first run
- Ensure stable internet connection
- May take 2-3 minutes on first startup

**OpenCV issues:**
```bash
pip uninstall opencv-python
pip install opencv-python-headless
```

### Frontend Issues

**Module not found errors:**
```bash
npm install --legacy-peer-deps --force
```

**CORS errors:**
- Ensure backend is running on port 8000
- Check backend CORS configuration

**Build errors:**
```bash
npm run build
```

### Common Issues

1. **Port conflicts:**
   - Backend: Change port in `config.py`
   - Frontend: Use `npm run dev -- -p 3001`

2. **Firewall blocking:**
   - Allow Python and Node.js through Windows Firewall

3. **Antivirus interference:**
   - Add project folder to antivirus exclusions

## Performance Optimization

### For Better OCR Results:
- Use high-resolution images (300+ DPI)
- Ensure good contrast
- Avoid blurry or rotated images

### For Faster Processing:
- Resize large images before upload
- Use PNG or JPEG formats only
- Keep images under 10MB

## Production Deployment

### Docker Setup (Optional)

**Backend Dockerfile:**
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "main.py"]
```

**Frontend Dockerfile:**
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --legacy-peer-deps
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

### Environment Variables

Create `.env` files for production:

**Backend (.env):**
```
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=http://localhost:3000,https://yourdomain.com
```

**Frontend (.env.local):**
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API Endpoints Summary

- `GET /` - API info
- `GET /health` - Health check
- `GET /config` - Configuration
- `POST /detect` - Upload and analyze screenshot

## Security Considerations

- No image storage (processed in memory only)
- Input validation for file types and sizes
- CORS restrictions for allowed origins
- No sensitive data logging

## Next Steps for Enhancement

1. **Improve OCR accuracy** with preprocessing
2. **Add more UPI apps** support
3. **Implement real-time verification** with UPI APIs
4. **Add machine learning models** for better detection
5. **Create mobile app** version
6. **Add batch processing** capabilities
