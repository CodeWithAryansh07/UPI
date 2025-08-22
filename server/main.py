from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import cv2
import numpy as np
from PIL import Image, ExifTags
import easyocr
import re
import io
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
import json
from dataclasses import dataclass
import magic
from skimage import feature, measure
import matplotlib.pyplot as plt
import logging
from config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import enhanced detectors
try:
    from ml_detector import ml_detector
    ML_AVAILABLE = True
except ImportError as e:
    logger.warning(f"ML detector not available: {e}")
    ML_AVAILABLE = False

try:
    from deep_learning_detector import dl_detector, hash_detector
    DL_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Deep learning detector not available: {e}")
    DL_AVAILABLE = False

app = FastAPI(title="UPI Screenshot Detector API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@dataclass
class ExtractedData:
    upi_id: str = ""
    transaction_id: str = ""
    amount: str = ""
    timestamp: str = ""
    merchant_name: str = ""
    payment_app: str = ""

@dataclass
class DetectionResult:
    status: str  # "genuine" or "tampered"
    confidence: float
    extracted: ExtractedData
    anomalies: List[str]
    metadata_analysis: Dict[str, Any]
    # Enhanced analysis results
    ml_analysis: Optional[Dict[str, Any]] = None
    deep_learning_analysis: Optional[Dict[str, Any]] = None
    hash_analysis: Optional[Dict[str, Any]] = None
    advanced_metrics: Optional[Dict[str, Any]] = None

class UPIDetector:
    def __init__(self):
        # Initialize EasyOCR reader
        self.reader = easyocr.Reader(Config.OCR_LANGUAGES)
        
        # UPI patterns from config
        self.upi_patterns = Config.UPI_PATTERNS
        
        # Known UPI apps from config
        self.upi_apps = Config.UPI_APPS
        
    def extract_text_ocr(self, image: np.ndarray) -> List[Tuple[str, float]]:
        """Extract text using EasyOCR"""
        try:
            results = self.reader.readtext(image)
            return [(text, confidence) for (_, text, confidence) in results]
        except Exception as e:
            print(f"OCR Error: {e}")
            return []
    
    def extract_upi_data(self, text_results: List[Tuple[str, float]]) -> ExtractedData:
        """Extract UPI transaction data from OCR results"""
        extracted = ExtractedData()
        combined_text = " ".join([text for text, _ in text_results])
        
        # Extract UPI ID
        upi_matches = re.findall(self.upi_patterns['upi_id'], combined_text, re.IGNORECASE)
        if upi_matches:
            extracted.upi_id = upi_matches[0]
        
        # Extract Transaction ID
        txn_matches = re.findall(self.upi_patterns['transaction_id'], combined_text)
        if txn_matches:
            extracted.transaction_id = txn_matches[0]
        
        # Extract Amount
        amount_matches = re.findall(self.upi_patterns['amount'], combined_text)
        if amount_matches:
            extracted.amount = amount_matches[0]
        
        # Extract Timestamp
        time_matches = re.findall(self.upi_patterns['timestamp'], combined_text)
        if time_matches:
            extracted.timestamp = time_matches[0]
        
        # Detect UPI app
        for app in self.upi_apps:
            if app.lower() in combined_text.lower():
                extracted.payment_app = app
                break
        
        # Extract merchant name (basic heuristic)
        lines = combined_text.split('\n')
        for line in lines:
            if any(word in line.lower() for word in ['to', 'paid to', 'sent to']):
                # Try to extract the next meaningful text as merchant name
                words = line.split()
                for i, word in enumerate(words):
                    if word.lower() in ['to', 'paid', 'sent'] and i + 1 < len(words):
                        extracted.merchant_name = ' '.join(words[i+1:i+3])  # Take next 1-2 words
                        break
        
        return extracted
    
    def analyze_image_metadata(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze image metadata for tampering indicators"""
        analysis = {
            'has_exif': False,
            'creation_time': None,
            'device_info': None,
            'software_used': None,
            'suspicious_software': False,
            'file_format_anomalies': []
        }
        
        try:
            # Check file format
            file_type = magic.from_buffer(image_bytes, mime=True)
            
            # Load image with PIL for EXIF
            image = Image.open(io.BytesIO(image_bytes))
            
            if hasattr(image, '_getexif') and image._getexif():
                analysis['has_exif'] = True
                exif_dict = image._getexif()
                
                for tag_id, value in exif_dict.items():
                    tag = ExifTags.TAGS.get(tag_id, tag_id)
                    
                    if tag == 'DateTime':
                        analysis['creation_time'] = str(value)
                    elif tag == 'Make':
                        analysis['device_info'] = str(value)
                    elif tag == 'Software':
                        analysis['software_used'] = str(value)
                # Check for image editing software
                suspicious_software = Config.SUSPICIOUS_SOFTWARE
                if any(soft in str(value).lower() for soft in suspicious_software):
                    analysis['suspicious_software'] = True            # Check for format anomalies
            if file_type not in ['image/jpeg', 'image/png', 'image/jpg']:
                analysis['file_format_anomalies'].append(f"Unusual format: {file_type}")
                
        except Exception as e:
            analysis['error'] = str(e)
        
        return analysis
    
    def detect_pixel_anomalies(self, image: np.ndarray) -> List[str]:
        """Detect pixel-level anomalies that might indicate tampering"""
        anomalies = []
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            # 1. Edge density analysis
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            if edge_density > Config.EDGE_DENSITY_THRESHOLD:  # High edge density might indicate manipulation
                anomalies.append("High edge density detected")
            
            # 2. Noise analysis
            noise = cv2.Laplacian(gray, cv2.CV_64F).var()
            if noise < Config.NOISE_THRESHOLD:  # Very low noise might indicate heavy processing
                anomalies.append("Unusually low noise levels")
            
            # 3. Local Binary Pattern analysis for texture anomalies
            lbp = feature.local_binary_pattern(gray, 24, 8, method='uniform')
            lbp_hist, _ = np.histogram(lbp.ravel(), bins=26, range=(0, 26))
            lbp_uniformity = np.max(lbp_hist) / np.sum(lbp_hist)
            
            if lbp_uniformity > Config.LBP_UNIFORMITY_THRESHOLD:  # Very uniform texture might indicate artificial generation
                anomalies.append("Suspicious texture uniformity")
            
            # 4. Color histogram analysis
            if len(image.shape) == 3:
                color_std = np.std([np.std(image[:,:,i]) for i in range(3)])
                if color_std < Config.COLOR_STD_THRESHOLD:  # Very low color variation
                    anomalies.append("Unusually low color variation")
            
            # 5. JPEG compression artifacts (if applicable)
            # This is a simplified check - in production, you'd use more sophisticated methods
            jpeg_quality = self.estimate_jpeg_quality(image)
            if jpeg_quality < Config.JPEG_QUALITY_THRESHOLD:
                anomalies.append("Low JPEG quality detected")
                
        except Exception as e:
            anomalies.append(f"Error in pixel analysis: {str(e)}")
        
        return anomalies
    
    def estimate_jpeg_quality(self, image: np.ndarray) -> int:
        """Estimate JPEG quality (simplified implementation)"""
        try:
            # Convert to grayscale and apply DCT-like analysis
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            # Simple quality estimation based on high-frequency content
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Map variance to quality (this is a rough approximation)
            if laplacian_var > 500:
                return 95
            elif laplacian_var > 200:
                return 85
            elif laplacian_var > 100:
                return 75
            else:
                return 65
                
        except:
            return 75  # Default quality
    
    def validate_transaction_data(self, extracted: ExtractedData) -> List[str]:
        """Validate extracted transaction data for logical consistency"""
        issues = []
        
        # Validate UPI ID format
        if extracted.upi_id:
            if not re.match(r'^[a-zA-Z0-9._-]+@[a-zA-Z]{2,}$', extracted.upi_id):
                issues.append("Invalid UPI ID format")
        else:
            issues.append("No UPI ID found")
        
        # Validate transaction ID
        if extracted.transaction_id:
            if len(extracted.transaction_id) < 12:
                issues.append("Transaction ID too short")
        else:
            issues.append("No transaction ID found")
        
        # Validate amount
        if extracted.amount:
            amount_num = re.findall(r'[\d,]+\.?\d*', extracted.amount)
            if amount_num:
                try:
                    amount_val = float(amount_num[0].replace(',', ''))
                    if amount_val <= Config.UPI_MIN_AMOUNT:
                        issues.append("Invalid amount")
                    elif amount_val > Config.UPI_MAX_AMOUNT:  # UPI limit check
                        issues.append("Amount exceeds UPI limits")
                except:
                    issues.append("Cannot parse amount")
        else:
            issues.append("No amount found")
        
        # Validate timestamp
        if extracted.timestamp:
            # Try to parse and validate timestamp
            try:
                # This is a simplified validation - you'd want more robust date parsing
                current_time = datetime.now()
                # Check if timestamp is too far in the future
                pass  # Add timestamp validation logic
            except:
                issues.append("Invalid timestamp format")
        else:
            issues.append("No timestamp found")
        
        return issues
    
    def calculate_enhanced_confidence(self, extracted: ExtractedData, anomalies: List[str], 
                           validation_issues: List[str], metadata_analysis: Dict,
                           ml_analysis: Dict = None, dl_analysis: Dict = None,
                           advanced_metrics: Dict = None) -> float:
        """Enhanced confidence calculation incorporating ML and DL results"""
        confidence = 1.0
        
        # Traditional factors
        if not extracted.upi_id:
            confidence -= 0.3
        if not extracted.transaction_id:
            confidence -= 0.2
        if not extracted.amount:
            confidence -= 0.2
        if not extracted.timestamp:
            confidence -= 0.1
        
        # Deduct for anomalies
        confidence -= len(anomalies) * 0.05
        
        # Deduct for validation issues
        confidence -= len(validation_issues) * 0.05
        
        # Metadata factors
        if metadata_analysis.get('suspicious_software', False):
            confidence -= 0.2
        if not metadata_analysis.get('has_exif', False):
            confidence -= 0.1
        
        # ML factors
        if ml_analysis and not ml_analysis.get('error'):
            ml_confidence = ml_analysis.get('ml_confidence', 0.5)
            if ml_analysis.get('tampered', False):
                confidence -= 0.3 * (1 - ml_confidence)
            else:
                confidence += 0.1 * ml_confidence
        
        # Deep Learning factors
        if dl_analysis and not dl_analysis.get('error'):
            dl_tamper_prob = dl_analysis.get('tamper_probability', 0.5)
            confidence -= dl_tamper_prob * 0.4
            
            # Boost confidence for high authenticity scores
            auth_score = dl_analysis.get('authenticity_score', 0.5)
            if auth_score > 0.8:
                confidence += 0.2
        
        # Advanced metrics factors
        if advanced_metrics:
            consistency_score = advanced_metrics.get('consistency_score', 0.5)
            confidence += (consistency_score - 0.5) * 0.2
        
        return max(0.0, min(1.0, confidence))
    
    def determine_enhanced_status(self, confidence: float, anomalies: List[str],
                                ml_analysis: Dict = None, dl_analysis: Dict = None) -> str:
        """Enhanced status determination using multiple analysis methods"""
        
        # Start with confidence-based decision
        if confidence > Config.CONFIDENCE_THRESHOLD_GENUINE and len(anomalies) < Config.MAX_ANOMALIES_GENUINE:
            base_status = "genuine"
        else:
            base_status = "tampered"
        
        # Override based on ML/DL strong signals
        strong_tamper_indicators = 0
        strong_genuine_indicators = 0
        
        # ML indicators
        if ml_analysis and not ml_analysis.get('error'):
            if ml_analysis.get('tampered', False) and ml_analysis.get('ml_confidence', 0) > 0.8:
                strong_tamper_indicators += 1
            elif not ml_analysis.get('tampered', True) and ml_analysis.get('ml_confidence', 0) > 0.8:
                strong_genuine_indicators += 1
        
        # DL indicators
        if dl_analysis and not dl_analysis.get('error'):
            tamper_prob = dl_analysis.get('tamper_probability', 0.5)
            if tamper_prob > 0.8:
                strong_tamper_indicators += 1
            elif tamper_prob < 0.2:
                strong_genuine_indicators += 1
        
        # Final decision with overrides
        if strong_tamper_indicators >= 2:
            return "tampered"
        elif strong_genuine_indicators >= 2 and confidence > 0.3:
            return "genuine"
        else:
            return base_status
    
    def _calculate_advanced_metrics(self, image: np.ndarray, extracted: ExtractedData,
                                  anomalies: List[str], ml_analysis: Dict = None,
                                  dl_analysis: Dict = None) -> Dict[str, Any]:
        """Calculate advanced metrics for comprehensive analysis"""
        metrics = {}
        
        try:
            # Image quality metrics
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            metrics['image_quality'] = {
                'resolution': f"{image.shape[1]}x{image.shape[0]}",
                'aspect_ratio': round(image.shape[1] / image.shape[0], 2),
                'mean_brightness': float(np.mean(gray)),
                'contrast': float(np.std(gray)),
                'sharpness': float(cv2.Laplacian(gray, cv2.CV_64F).var())
            }
            
            # Data completeness score
            data_fields = [extracted.upi_id, extracted.transaction_id, extracted.amount, 
                          extracted.timestamp, extracted.merchant_name, extracted.payment_app]
            completeness = sum(1 for field in data_fields if field) / len(data_fields)
            metrics['data_completeness'] = round(completeness, 3)
            
            # Consistency score (based on various factors)
            consistency_factors = []
            
            # UPI ID and app consistency
            if extracted.upi_id and extracted.payment_app:
                app_domains = {
                    'paytm': ['paytm'],
                    'phonepe': ['ybl', 'ibl'],
                    'googlepay': ['okaxis', 'okicici'],
                }
                domain = extracted.upi_id.split('@')[-1] if '@' in extracted.upi_id else ''
                app_consistent = any(domain in domains for domains in app_domains.get(extracted.payment_app.lower(), []))
                consistency_factors.append(app_consistent)
            
            # Transaction ID format consistency
            if extracted.transaction_id:
                tid_length_ok = 12 <= len(extracted.transaction_id) <= 20
                consistency_factors.append(tid_length_ok)
            
            # Amount format consistency
            if extracted.amount:
                amount_format_ok = bool(re.search(r'₹\s*[\d,]+', extracted.amount))
                consistency_factors.append(amount_format_ok)
            
            consistency_score = sum(consistency_factors) / len(consistency_factors) if consistency_factors else 0.5
            metrics['consistency_score'] = round(consistency_score, 3)
            
            # Anomaly severity
            critical_anomalies = [a for a in anomalies if any(keyword in a.lower() 
                                 for keyword in ['tamper', 'edit', 'fake', 'invalid'])]
            metrics['anomaly_analysis'] = {
                'total_anomalies': len(anomalies),
                'critical_anomalies': len(critical_anomalies),
                'severity_score': min(len(critical_anomalies) * 0.3 + len(anomalies) * 0.1, 1.0)
            }
            
            # Analysis method coverage
            methods_used = ['traditional_cv']
            if ml_analysis and not ml_analysis.get('error'):
                methods_used.append('machine_learning')
            if dl_analysis and not dl_analysis.get('error'):
                methods_used.append('deep_learning')
            
            metrics['analysis_coverage'] = {
                'methods_used': methods_used,
                'coverage_score': len(methods_used) / 3.0
            }
            
        except Exception as e:
            logger.error(f"Advanced metrics calculation error: {e}")
            metrics = {'error': str(e)}
        
        return metrics
    
    def detect(self, image_bytes: bytes) -> DetectionResult:
        """Enhanced detection pipeline with ML and DL capabilities"""
        try:
            # Load image
            image_array = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
            
            if image is None:
                raise ValueError("Could not decode image")
            
            # Extract text using OCR
            text_results = self.extract_text_ocr(image)
            
            # Extract UPI data
            extracted = self.extract_upi_data(text_results)
            
            # Analyze metadata
            metadata_analysis = self.analyze_image_metadata(image_bytes)
            
            # Detect pixel anomalies
            pixel_anomalies = self.detect_pixel_anomalies(image)
            
            # Validate transaction data
            validation_issues = self.validate_transaction_data(extracted)
            
            # Initialize enhanced analysis results
            ml_analysis = None
            dl_analysis = None
            hash_analysis = None
            advanced_metrics = {}
            
            # Enhanced ML Analysis
            if ML_AVAILABLE:
                try:
                    ml_result = ml_detector.detect_tampering(image)
                    ml_analysis = {
                        'tampered': ml_result.get('is_tampered', False),
                        'anomaly_score': ml_result.get('anomaly_score', 0.0),
                        'ml_confidence': ml_result.get('confidence', 0.0),
                        'features': ml_result.get('ml_features', {}),
                        'method': 'machine_learning'
                    }
                    
                    # Add ML anomalies to main list
                    if ml_result.get('is_tampered', False):
                        pixel_anomalies.append(f"ML Model detected tampering (score: {ml_result.get('anomaly_score', 0):.3f})")
                        
                except Exception as e:
                    logger.error(f"ML analysis error: {e}")
                    ml_analysis = {'error': str(e), 'method': 'machine_learning'}
            
            # Enhanced Deep Learning Analysis
            if DL_AVAILABLE:
                try:
                    dl_result = dl_detector.detect_authenticity(image)
                    dl_analysis = {
                        'authenticity_score': dl_result.authenticity_score,
                        'tamper_probability': dl_result.tamper_probability,
                        'confidence_level': dl_result.confidence_level,
                        'feature_analysis': dl_result.feature_analysis,
                        'attention_available': dl_result.attention_map is not None,
                        'method': 'deep_learning'
                    }
                    
                    # Add DL insights to anomalies
                    if dl_result.tamper_probability > 0.7:
                        pixel_anomalies.append(f"Deep Learning model detected high tamper probability ({dl_result.tamper_probability:.3f})")
                    
                    # Hash-based similarity check
                    hash_result = hash_detector.check_similarity(image)
                    hash_analysis = {
                        'similar_found': hash_result.get('similar_found', False),
                        'min_distance': hash_result.get('min_distance', float('inf')),
                        'hashes': hash_result.get('current_hashes', {}),
                        'method': 'perceptual_hashing'
                    }
                    
                    if hash_result.get('similar_found', False):
                        pixel_anomalies.append("Similar image found in database (possible reuse)")
                        
                except Exception as e:
                    logger.error(f"Deep learning analysis error: {e}")
                    dl_analysis = {'error': str(e), 'method': 'deep_learning'}
                    hash_analysis = {'error': str(e), 'method': 'perceptual_hashing'}
            
            # Calculate advanced metrics
            advanced_metrics = self._calculate_advanced_metrics(
                image, extracted, pixel_anomalies, ml_analysis, dl_analysis
            )
            
            # Combine all anomalies
            all_anomalies = pixel_anomalies + validation_issues
            
            # Enhanced confidence calculation
            confidence = self.calculate_enhanced_confidence(
                extracted, all_anomalies, validation_issues, metadata_analysis,
                ml_analysis, dl_analysis, advanced_metrics
            )
            
            # Enhanced status determination
            status = self.determine_enhanced_status(
                confidence, all_anomalies, ml_analysis, dl_analysis
            )
            
            return DetectionResult(
                status=status,
                confidence=confidence,
                extracted=extracted,
                anomalies=all_anomalies,
                metadata_analysis=metadata_analysis,
                ml_analysis=ml_analysis,
                deep_learning_analysis=dl_analysis,
                hash_analysis=hash_analysis,
                advanced_metrics=advanced_metrics
            )
            
        except Exception as e:
            # Return error result
            return DetectionResult(
                status="error",
                confidence=0.0,
                extracted=ExtractedData(),
                anomalies=[f"Processing error: {str(e)}"],
                metadata_analysis={},
                ml_analysis={'error': str(e)},
                deep_learning_analysis={'error': str(e)},
                hash_analysis={'error': str(e)},
                advanced_metrics={'error': str(e)}
            )

# Initialize detector
detector = UPIDetector()

@app.get("/")
async def root():
    return {"message": "UPI Screenshot Detector API", "version": "1.0.0"}

@app.post("/detect")
async def detect_screenshot(file: UploadFile = File(...)):
    """
    Upload a UPI screenshot and get detection results
    """
    try:
        # Validate file type
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        if file.content_type not in Config.ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=400, detail=f"Unsupported image type. Allowed: {Config.ALLOWED_IMAGE_TYPES}")
        
        # Read file content
        image_bytes = await file.read()
        
        # Check file size
        if len(image_bytes) > Config.MAX_IMAGE_SIZE:
            raise HTTPException(status_code=400, detail=f"File too large. Maximum size: {Config.MAX_IMAGE_SIZE} bytes")
        
        logger.info(f"Processing image: {file.filename}, size: {len(image_bytes)} bytes")
        
        # Run detection
        result = detector.detect(image_bytes)
        
        # Helper function to clean data for JSON serialization
        def clean_for_json(obj):
            """Recursively clean data to make it JSON serializable"""
            import math
            if isinstance(obj, dict):
                return {k: clean_for_json(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [clean_for_json(item) for item in obj]
            elif isinstance(obj, float):
                if math.isnan(obj) or math.isinf(obj):
                    return 0.0
                return round(obj, 6)
            elif obj is None:
                return None
            else:
                return obj

        # Convert to JSON serializable format
        response = {
            "status": result.status,
            "confidence": round(result.confidence, 3),
            "extracted": {
                "upi_id": result.extracted.upi_id,
                "transaction_id": result.extracted.transaction_id,
                "amount": result.extracted.amount,
                "timestamp": result.extracted.timestamp,
                "merchant_name": result.extracted.merchant_name,
                "payment_app": result.extracted.payment_app
            },
            "anomalies": result.anomalies,
            "metadata_analysis": clean_for_json(result.metadata_analysis),
            # Enhanced analysis results
            "advanced_analysis": {
                "ml_analysis": clean_for_json(result.ml_analysis),
                "deep_learning_analysis": clean_for_json(result.deep_learning_analysis),
                "hash_analysis": clean_for_json(result.hash_analysis),
                "advanced_metrics": clean_for_json(result.advanced_metrics)
            },
            # Analysis summary
            "analysis_summary": {
                "total_methods_used": len([a for a in [result.ml_analysis, result.deep_learning_analysis] if a and not a.get('error')]) + 1,
                "high_confidence": result.confidence > 0.8,
                "critical_anomalies_found": len([a for a in result.anomalies if any(keyword in a.lower() for keyword in ['tamper', 'edit', 'fake'])]),
                "data_completeness": clean_for_json(result.advanced_metrics.get('data_completeness', 0) if result.advanced_metrics else 0)
            }
        }
        
        logger.info(f"Detection result: {result.status}, confidence: {result.confidence}")
        return JSONResponse(content=response)
        
    except Exception as e:
        logger.error(f"Processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.get("/config")
async def get_config():
    """Get API configuration"""
    return Config.get_config_dict()

@app.post("/batch-detect")
async def batch_detect_screenshots(files: List[UploadFile] = File(...)):
    """
    Batch process multiple UPI screenshots
    """
    if len(files) > 5:  # Limit batch size
        raise HTTPException(status_code=400, detail="Maximum 5 files allowed per batch")
    
    results = []
    
    for file in files:
        try:
            # Validate file type
            if not file.content_type.startswith('image/'):
                results.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": "File must be an image"
                })
                continue
            
            # Read and process file
            image_bytes = await file.read()
            
            if len(image_bytes) > Config.MAX_IMAGE_SIZE:
                results.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": "File too large"
                })
                continue
            
            # Run detection
            result = detector.detect(image_bytes)
            
            # Add to results
            results.append({
                "filename": file.filename,
                "status": result.status,
                "confidence": round(result.confidence, 3),
                "anomaly_count": len(result.anomalies),
                "data_completeness": result.advanced_metrics.get('data_completeness', 0) if result.advanced_metrics else 0
            })
            
        except Exception as e:
            results.append({
                "filename": file.filename,
                "status": "error",
                "error": str(e)
            })
    
    return JSONResponse(content={
        "batch_results": results,
        "summary": {
            "total_processed": len(results),
            "genuine_count": len([r for r in results if r.get('status') == 'genuine']),
            "tampered_count": len([r for r in results if r.get('status') == 'tampered']),
            "error_count": len([r for r in results if r.get('status') == 'error'])
        }
    })

@app.post("/analyze-detailed")
async def analyze_detailed(file: UploadFile = File(...)):
    """
    Detailed analysis with step-by-step breakdown
    """
    try:
        # Validate and process file
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        image_bytes = await file.read()
        result = detector.detect(image_bytes)
        
        # Create detailed breakdown
        detailed_analysis = {
            "overall_result": {
                "status": result.status,
                "confidence": round(result.confidence, 3)
            },
            "ocr_analysis": {
                "extracted_text_confidence": "high" if result.extracted.upi_id and result.extracted.transaction_id else "low",
                "key_fields_found": {
                    "upi_id": bool(result.extracted.upi_id),
                    "transaction_id": bool(result.extracted.transaction_id),
                    "amount": bool(result.extracted.amount),
                    "timestamp": bool(result.extracted.timestamp)
                }
            },
            "image_forensics": {
                "metadata_suspicious": result.metadata_analysis.get('suspicious_software', False),
                "pixel_anomalies_count": len([a for a in result.anomalies if 'pixel' in a.lower() or 'edge' in a.lower()]),
                "format_issues": len(result.metadata_analysis.get('file_format_anomalies', []))
            },
            "ml_deep_analysis": result.deep_learning_analysis if result.deep_learning_analysis else {},
            "consistency_checks": result.advanced_metrics if result.advanced_metrics else {}
        }
        
        return JSONResponse(content=detailed_analysis)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")

@app.get("/statistics")
async def get_detection_statistics():
    """
    Get detection statistics and system info
    """
    return JSONResponse(content={
        "system_info": {
            "ml_detector_available": ML_AVAILABLE,
            "deep_learning_available": DL_AVAILABLE,
            "ocr_languages": Config.OCR_LANGUAGES,
            "max_image_size_mb": Config.MAX_IMAGE_SIZE / (1024 * 1024)
        },
        "detection_capabilities": {
            "supported_formats": Config.ALLOWED_IMAGE_TYPES,
            "upi_apps_supported": Config.UPI_APPS,
            "analysis_methods": [
                "ocr_text_extraction",
                "pixel_anomaly_detection", 
                "metadata_analysis",
                "transaction_validation"
            ] + (["machine_learning"] if ML_AVAILABLE else []) + (["deep_learning", "perceptual_hashing"] if DL_AVAILABLE else [])
        }
    })

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting UPI Detection API on {Config.HOST}:{Config.PORT}")
    uvicorn.run(app, host=Config.HOST, port=Config.PORT)
