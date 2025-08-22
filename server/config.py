from typing import Dict, List, Any
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class Config:
    """Configuration settings for the UPI Detector"""
    
    # Server settings
    HOST = "0.0.0.0"
    PORT = 8000
    
    # CORS settings
    ALLOWED_ORIGINS = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # OCR settings
    OCR_LANGUAGES = ['en']
    OCR_CONFIDENCE_THRESHOLD = 0.5
    
    # Image analysis settings
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
    ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png']
    
    # Detection thresholds
    CONFIDENCE_THRESHOLD_GENUINE = 0.6
    MAX_ANOMALIES_GENUINE = 3
    
    # UPI validation patterns
    UPI_PATTERNS = {
        'upi_id': r'[a-zA-Z0-9._-]+@[a-zA-Z]{2,}',
        'transaction_id': r'[A-Z0-9]{12,20}',
        'amount': r'₹\s*[\d,]+\.?\d*',
        'timestamp': r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?',
    }
    
    # Known UPI apps
    UPI_APPS = [
        'paytm', 'phonepe', 'googlepay', 'gpay', 'bhim', 
        'amazon pay', 'mobikwik', 'freecharge', 'airtel money'
    ]
    
    # Suspicious software keywords
    SUSPICIOUS_SOFTWARE = [
        'photoshop', 'gimp', 'canva', 'editor', 'paint.net',
        'pixlr', 'snapseed', 'lightroom', 'illustrator'
    ]
    
    # Image analysis parameters
    EDGE_DENSITY_THRESHOLD = 0.15
    NOISE_THRESHOLD = 50
    LBP_UNIFORMITY_THRESHOLD = 0.7
    COLOR_STD_THRESHOLD = 10
    JPEG_QUALITY_THRESHOLD = 70
    
    # UPI transaction limits (in INR)
    UPI_MIN_AMOUNT = 1
    UPI_MAX_AMOUNT = 200000  # Standard UPI limit
    
    @classmethod
    def get_config_dict(cls) -> Dict[str, Any]:
        """Return configuration as dictionary"""
        return {
            'host': cls.HOST,
            'port': cls.PORT,
            'allowed_origins': cls.ALLOWED_ORIGINS,
            'max_image_size': cls.MAX_IMAGE_SIZE,
            'confidence_threshold': cls.CONFIDENCE_THRESHOLD_GENUINE,
            'upi_max_amount': cls.UPI_MAX_AMOUNT
        }
