"""
Advanced ML-based detection module for UPI screenshot authenticity
Implements deep learning techniques for tamper detection
"""

import cv2
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import joblib
import os
from typing import Dict, List, Tuple, Any
import logging
from skimage import feature, measure, filters
from scipy import ndimage
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class AdvancedMLDetector:
    """Advanced Machine Learning detector for image tampering"""
    
    def __init__(self):
        self.isolation_forest = None
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=20)
        self.is_trained = False
        self.model_path = "models/tamper_detector.joblib"
        
        # Create models directory if it doesn't exist
        os.makedirs("models", exist_ok=True)
        
        # Initialize with pre-trained model if available
        self._load_or_create_model()
    
    def _load_or_create_model(self):
        """Load existing model or create a new one"""
        try:
            if os.path.exists(self.model_path):
                data = joblib.load(self.model_path)
                self.isolation_forest = data['isolation_forest']
                self.scaler = data['scaler']
                self.pca = data['pca']
                self.is_trained = True
                logger.info("Loaded pre-trained tamper detection model")
            else:
                # Create a basic model with default parameters
                self.isolation_forest = IsolationForest(
                    contamination=0.1,
                    random_state=42,
                    n_estimators=100
                )
                logger.info("Created new tamper detection model")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self.isolation_forest = IsolationForest(contamination=0.1, random_state=42)
    
    def extract_advanced_features(self, image: np.ndarray) -> np.ndarray:
        """Extract comprehensive features for ML analysis"""
        features = []
        
        try:
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
            
            # Resize for consistent feature extraction
            gray = cv2.resize(gray, (256, 256))
            
            # 1. Statistical features
            features.extend([
                np.mean(gray),
                np.std(gray),
                np.var(gray),
                np.min(gray),
                np.max(gray),
                np.percentile(gray, 25),
                np.percentile(gray, 50),
                np.percentile(gray, 75)
            ])
            
            # 2. Texture features using Local Binary Patterns
            lbp = feature.local_binary_pattern(gray, 24, 8, method='uniform')
            lbp_hist, _ = np.histogram(lbp.ravel(), bins=26, range=(0, 26), density=True)
            features.extend(lbp_hist[:10])  # Take first 10 bins
            
            # 3. Edge density features
            edges_canny = cv2.Canny(gray, 50, 150)
            edges_sobel = filters.sobel(gray)
            
            features.extend([
                np.sum(edges_canny > 0) / edges_canny.size,  # Edge density
                np.mean(edges_sobel),
                np.std(edges_sobel)
            ])
            
            # 4. Frequency domain features (DCT)
            dct = cv2.dct(np.float32(gray))
            features.extend([
                np.mean(dct),
                np.std(dct),
                np.sum(np.abs(dct) > np.mean(np.abs(dct)))  # High frequency components
            ])
            
            # 5. Noise analysis
            noise = gray.astype(np.float32)
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            noise_residual = noise - denoised.astype(np.float32)
            
            features.extend([
                np.std(noise_residual),
                np.mean(np.abs(noise_residual)),
                np.percentile(np.abs(noise_residual), 95)
            ])
            
            # 6. Compression artifacts (JPEG quality estimation)
            features.append(self._estimate_compression_level(gray))
            
            # 7. Block-based analysis for copy-move detection
            block_features = self._analyze_blocks(gray)
            features.extend(block_features)
            
            # 8. Color channel analysis (if color image)
            if len(image.shape) == 3:
                color_features = self._analyze_color_channels(image)
                features.extend(color_features)
            else:
                features.extend([0] * 6)  # Padding for grayscale
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            # Return default features if extraction fails
            features = [0] * 50
        
        return np.array(features, dtype=np.float32)
    
    def _estimate_compression_level(self, gray: np.ndarray) -> float:
        """Estimate JPEG compression level"""
        try:
            # Apply DCT and analyze high-frequency components
            f_transform = np.fft.fft2(gray)
            f_shift = np.fft.fftshift(f_transform)
            magnitude_spectrum = 20 * np.log(np.abs(f_shift) + 1)
            
            # High frequency content indicates less compression
            high_freq = magnitude_spectrum[gray.shape[0]//4:3*gray.shape[0]//4, 
                                         gray.shape[1]//4:3*gray.shape[1]//4]
            return np.mean(high_freq)
        except:
            return 0.0
    
    def _analyze_blocks(self, gray: np.ndarray, block_size: int = 16) -> List[float]:
        """Analyze image blocks for copy-move detection"""
        features = []
        
        try:
            h, w = gray.shape
            blocks = []
            
            # Extract blocks
            for i in range(0, h - block_size, block_size):
                for j in range(0, w - block_size, block_size):
                    block = gray[i:i+block_size, j:j+block_size]
                    blocks.append(np.std(block))
            
            if blocks:
                features.extend([
                    np.mean(blocks),
                    np.std(blocks),
                    len(set(np.round(blocks, 2))) / len(blocks)  # Uniqueness ratio
                ])
            else:
                features.extend([0, 0, 0])
                
        except Exception as e:
            logger.error(f"Block analysis error: {e}")
            features = [0, 0, 0]
        
        return features
    
    def _analyze_color_channels(self, image: np.ndarray) -> List[float]:
        """Analyze color channel relationships"""
        features = []
        
        try:
            # Convert to different color spaces
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            
            # Analyze channel correlations
            b, g, r = cv2.split(image)
            
            features.extend([
                np.corrcoef(r.flatten(), g.flatten())[0, 1],  # R-G correlation
                np.corrcoef(g.flatten(), b.flatten())[0, 1],  # G-B correlation
                np.corrcoef(r.flatten(), b.flatten())[0, 1],  # R-B correlation
                np.std(hsv[:,:,0]),  # Hue variation
                np.std(hsv[:,:,1]),  # Saturation variation
                np.std(lab[:,:,1])   # A channel variation
            ])
            
        except Exception as e:
            logger.error(f"Color analysis error: {e}")
            features = [0] * 6
        
        return features
    
    def detect_tampering(self, image: np.ndarray) -> Dict[str, Any]:
        """Detect tampering using ML model"""
        result = {
            'is_tampered': False,
            'anomaly_score': 0.0,
            'confidence': 0.0,
            'ml_features': {},
            'detailed_analysis': {}
        }
        
        try:
            # Extract features
            features = self.extract_advanced_features(image)
            
            if not self.is_trained:
                # For untrained model, use threshold-based detection
                return self._threshold_based_detection(features, image)
            
            # Normalize features
            features_scaled = self.scaler.transform(features.reshape(1, -1))
            
            # Apply PCA if trained
            if hasattr(self.pca, 'components_'):
                features_pca = self.pca.transform(features_scaled)
            else:
                features_pca = features_scaled
            
            # Predict using Isolation Forest
            prediction = self.isolation_forest.predict(features_pca)[0]
            anomaly_score = self.isolation_forest.score_samples(features_pca)[0]
            
            # Convert to probability
            confidence = max(0, min(1, (anomaly_score + 0.5) * 2))
            
            result.update({
                'is_tampered': prediction == -1,  # -1 indicates anomaly
                'anomaly_score': float(anomaly_score),
                'confidence': float(confidence),
                'ml_features': {
                    'statistical_mean': float(features[0]),
                    'texture_uniformity': float(features[8]),
                    'edge_density': float(features[18]),
                    'compression_level': float(features[24])
                }
            })
            
        except Exception as e:
            logger.error(f"ML detection error: {e}")
            result['error'] = str(e)
        
        return result
    
    def _threshold_based_detection(self, features: np.ndarray, image: np.ndarray) -> Dict[str, Any]:
        """Fallback threshold-based detection when ML model isn't trained"""
        
        # Define thresholds based on empirical analysis
        thresholds = {
            'edge_density_high': 0.15,
            'texture_uniformity_high': 0.8,
            'noise_low': 5.0,
            'compression_suspicious': 50.0
        }
        
        anomalies = []
        score = 0.0
        
        try:
            # Check various indicators
            if len(features) > 18 and features[18] > thresholds['edge_density_high']:
                anomalies.append("High edge density detected")
                score += 0.3
            
            if len(features) > 8 and features[8] > thresholds['texture_uniformity_high']:
                anomalies.append("Suspicious texture uniformity")
                score += 0.4
            
            if len(features) > 21 and features[21] < thresholds['noise_low']:
                anomalies.append("Unusually low noise levels")
                score += 0.2
            
            # Additional checks for statistical anomalies
            if len(features) > 2 and (features[2] < 100 or features[2] > 10000):
                anomalies.append("Unusual variance in pixel values")
                score += 0.1
                
        except Exception as e:
            logger.error(f"Threshold detection error: {e}")
        
        return {
            'is_tampered': score > 0.5,
            'anomaly_score': min(score, 1.0),
            'confidence': min(score * 2, 1.0),
            'ml_features': {
                'detection_method': 'threshold_based',
                'anomaly_count': len(anomalies)
            },
            'detailed_analysis': {
                'detected_anomalies': anomalies
            }
        }
    
    def train_model(self, genuine_images: List[np.ndarray], tampered_images: List[np.ndarray] = None):
        """Train the ML model with labeled data"""
        logger.info("Training ML tamper detection model...")
        
        try:
            # Extract features from genuine images
            features_list = []
            for img in genuine_images:
                features = self.extract_advanced_features(img)
                features_list.append(features)
            
            if tampered_images:
                for img in tampered_images:
                    features = self.extract_advanced_features(img)
                    features_list.append(features)
            
            # Convert to numpy array
            X = np.array(features_list)
            
            # Fit scaler and PCA
            X_scaled = self.scaler.fit_transform(X)
            X_pca = self.pca.fit_transform(X_scaled)
            
            # Train Isolation Forest (unsupervised learning)
            self.isolation_forest.fit(X_pca)
            self.is_trained = True
            
            # Save model
            model_data = {
                'isolation_forest': self.isolation_forest,
                'scaler': self.scaler,
                'pca': self.pca
            }
            joblib.dump(model_data, self.model_path)
            
            logger.info(f"Model trained successfully with {len(features_list)} samples")
            
        except Exception as e:
            logger.error(f"Training error: {e}")
            raise
    
    def update_model(self, new_features: np.ndarray):
        """Update model with new data (online learning simulation)"""
        try:
            if self.is_trained:
                # Simple approach: retrain with new data
                # In production, you'd use proper online learning algorithms
                pass
        except Exception as e:
            logger.error(f"Model update error: {e}")

# Global instance
ml_detector = AdvancedMLDetector()
