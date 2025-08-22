# UPI Screenshot Detector

An AI-powered tool to detect fake or tampered UPI payment screenshots using computer vision and machine learning techniques.

## Features

- **OCR Text Extraction**: Extracts transaction details from screenshots
- **Pixel-level Analysis**: Detects image tampering using computer vision
- **Metadata Analysis**: Checks EXIF data for signs of editing
- **Transaction Validation**: Validates UPI data format and consistency
- **Modern UI**: Clean, responsive interface built with Next.js

## Tech Stack

### Backend (Python)
- FastAPI - Web framework
- EasyOCR - Text extraction
- OpenCV - Image processing
- PIL - Image metadata analysis
- scikit-image - Advanced image analysis

### Frontend (TypeScript/React)
- Next.js 15 - React framework
- Tailwind CSS - Styling
- React Dropzone - File upload
- Lucide React - Icons
- Axios - HTTP client

## Quick Start

### 1. Backend Setup

```bash
cd server
pip install -r requirements.txt
python main.py
```

The API will be available at `http://localhost:8000`

### 2. Frontend Setup

```bash
cd client
npm install
npm run dev
```

The web app will be available at `http://localhost:3000`

## Project Structure

```
UPI/
├── client/                 # Next.js frontend
│   ├── src/
│   │   └── app/
│   │       └── page.tsx   # Main UI component
│   ├── package.json
│   └── ...
├── server/                 # Python FastAPI backend
│   ├── main.py            # Main API server
│   ├── requirements.txt   # Python dependencies
│   └── start_server.bat   # Windows startup script
└── README.md
```

## API Endpoints

### POST /detect
Upload a UPI screenshot for analysis.

**Request:**
- Content-Type: multipart/form-data
- Body: image file

**Response:**
```json
{
  "status": "genuine" | "tampered" | "error",
  "confidence": 0.0-1.0,
  "extracted": {
    "upi_id": "user@paytm",
    "transaction_id": "ABC123456789",
    "amount": "₹ 500",
    "timestamp": "12/08/2024 3:45 PM",
    "merchant_name": "Shop Name",
    "payment_app": "paytm"
  },
  "anomalies": ["list of detected issues"],
  "metadata_analysis": { "exif and metadata info" }
}
```

### GET /health
Health check endpoint.

## Detection Features

### 1. OCR Text Extraction
- Extracts UPI ID, transaction ID, amount, timestamp
- Identifies payment app and merchant name
- Uses EasyOCR for accurate text recognition

### 2. Image Analysis
- **Edge density analysis** - Detects unusual edge patterns
- **Noise analysis** - Identifies artificial smoothing
- **Texture analysis** - Uses Local Binary Patterns for texture consistency
- **Color analysis** - Checks for unnatural color distributions
- **JPEG quality estimation** - Detects low-quality compression

### 3. Metadata Analysis
- **EXIF data extraction** - Checks camera/device information
- **Software detection** - Identifies editing software traces
- **File format validation** - Ensures proper image format

### 4. Transaction Validation
- **UPI ID format** - Validates proper UPI ID structure
- **Transaction ID length** - Checks standard transaction ID format
- **Amount limits** - Validates against UPI transaction limits
- **Timestamp consistency** - Checks for logical timestamp values

## Development

### Adding New Detection Methods

1. **Image Analysis**: Add new methods to `detect_pixel_anomalies()` in `main.py`
2. **Metadata Checks**: Extend `analyze_image_metadata()` function
3. **Validation Rules**: Add rules to `validate_transaction_data()`

### Frontend Customization

1. **UI Components**: Modify `page.tsx` for interface changes
2. **Styling**: Update Tailwind classes
3. **API Integration**: Modify axios calls in the upload handler

## Limitations & Future Improvements

### Current Limitations
- OCR accuracy depends on image quality
- Limited to common UPI app formats
- Basic pixel analysis (could be enhanced with deep learning)
- No real-time UPI verification against actual records

### Future Enhancements
- **Deep Learning Models**: Train CNN models for advanced tampering detection
- **UPI API Integration**: Real-time transaction verification
- **Database Logging**: Store analysis results for pattern recognition
- **Mobile App**: React Native mobile application
- **Blockchain Verification**: Immutable transaction logging

## Security Considerations

- Images are processed in memory and not stored permanently
- No sensitive data is logged
- CORS is configured for localhost development only
- Input validation for all file uploads

## Performance

- **Backend**: Processes images in ~2-5 seconds depending on size
- **Frontend**: Real-time upload progress and results display
- **Scalability**: Can be deployed with Docker for production use

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add your improvements
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational and demonstration purposes.
