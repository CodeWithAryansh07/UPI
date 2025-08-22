"""
Deep Learning based UPI Screenshot Authenticity Detector
Implements CNN-based tamper detection and advanced image forensics
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.transforms as transforms
import cv2
import numpy as np
from PIL import Image
import logging
from typing import Dict, Any, Tuple, List
import os
import imagehash
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class DLDetectionResult:
    """Result structure for deep learning detection"""
    authenticity_score: float
    tamper_probability: float
    attention_map: np.ndarray
    feature_analysis: Dict[str, float]
    confidence_level: str

class TamperDetectionCNN(nn.Module):
    """Convolutional Neural Network for tamper detection"""
    
    def __init__(self, input_channels=3, num_classes=2):
        super(TamperDetectionCNN, self).__init__()
        
        # Feature extraction layers
        self.conv1 = nn.Conv2d(input_channels, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.conv4 = nn.Conv2d(128, 256, kernel_size=3, padding=1)
        
        # Attention mechanism
        self.attention = nn.Conv2d(256, 1, kernel_size=1)
        
        # Global average pooling
        self.global_pool = nn.AdaptiveAvgPool2d(1)
        
        # Classification layers
        self.fc1 = nn.Linear(256, 128)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, num_classes)
        
        self.dropout = nn.Dropout(0.5)
        self.batch_norm1 = nn.BatchNorm2d(32)
        self.batch_norm2 = nn.BatchNorm2d(64)
        self.batch_norm3 = nn.BatchNorm2d(128)
        self.batch_norm4 = nn.BatchNorm2d(256)
        
    def forward(self, x):
        # Feature extraction with residual connections
        x1 = F.relu(self.batch_norm1(self.conv1(x)))
        x1 = F.max_pool2d(x1, 2)
        
        x2 = F.relu(self.batch_norm2(self.conv2(x1)))
        x2 = F.max_pool2d(x2, 2)
        
        x3 = F.relu(self.batch_norm3(self.conv3(x2)))
        x3 = F.max_pool2d(x3, 2)
        
        x4 = F.relu(self.batch_norm4(self.conv4(x3)))
        
        # Attention mechanism
        attention_weights = torch.sigmoid(self.attention(x4))
        x4_attended = x4 * attention_weights
        
        # Global pooling
        features = self.global_pool(x4_attended)
        features = features.view(features.size(0), -1)
        
        # Classification
        x = F.relu(self.fc1(features))
        x = self.dropout(x)
        x = F.relu(self.fc2(x))
        x = self.dropout(x)
        output = self.fc3(x)
        
        return output, attention_weights, features

class DeepLearningDetector:
    """Advanced deep learning detector for UPI screenshot authenticity"""
    
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = TamperDetectionCNN()
        self.model.to(self.device)
        
        # Image preprocessing pipeline
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        self.model_path = "models/tamper_detection_cnn.pth"
        self.is_trained = False
        
        # Load pre-trained model if available
        self._load_model()
        
    def _load_model(self):
        """Load pre-trained model weights"""
        try:
            if os.path.exists(self.model_path):
                checkpoint = torch.load(self.model_path, map_location=self.device)
                self.model.load_state_dict(checkpoint['model_state_dict'])
                self.model.eval()
                self.is_trained = True
                logger.info("Loaded pre-trained deep learning model")
            else:
                logger.info("No pre-trained model found, using random initialization")
        except Exception as e:
            logger.error(f"Error loading deep learning model: {e}")
    
    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """Preprocess image for deep learning model"""
        try:
            # Convert BGR to RGB if needed
            if len(image.shape) == 3 and image.shape[2] == 3:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = image
            
            # Convert to PIL Image
            pil_image = Image.fromarray(image_rgb.astype(np.uint8))
            
            # Apply transforms
            tensor_image = self.transform(pil_image)
            
            # Add batch dimension
            return tensor_image.unsqueeze(0).to(self.device)
            
        except Exception as e:
            logger.error(f"Image preprocessing error: {e}")
            # Return a default tensor
            return torch.zeros(1, 3, 224, 224).to(self.device)
    
    def detect_authenticity(self, image: np.ndarray) -> DLDetectionResult:
        """Detect image authenticity using deep learning"""
        
        try:
            if not self.is_trained:
                return self._fallback_detection(image)
            
            # Preprocess image
            input_tensor = self.preprocess_image(image)
            
            # Forward pass
            with torch.no_grad():
                output, attention_map, features = self.model(input_tensor)
                probabilities = F.softmax(output, dim=1)
                
                # Extract results
                tamper_probability = float(probabilities[0][1])  # Class 1 = tampered
                authenticity_score = float(probabilities[0][0])  # Class 0 = authentic
                
                # Process attention map
                attention_np = attention_map.cpu().numpy()[0, 0]
                attention_resized = cv2.resize(attention_np, (image.shape[1], image.shape[0]))
                
                # Feature analysis
                feature_vector = features.cpu().numpy()[0]
                feature_analysis = {
                    'feature_mean': float(np.mean(feature_vector)),
                    'feature_std': float(np.std(feature_vector)),
                    'feature_max': float(np.max(feature_vector)),
                    'feature_entropy': float(self._calculate_entropy(feature_vector))
                }
                
                # Confidence level
                confidence_level = self._determine_confidence_level(max(authenticity_score, tamper_probability))
                
                return DLDetectionResult(
                    authenticity_score=authenticity_score,
                    tamper_probability=tamper_probability,
                    attention_map=attention_resized,
                    feature_analysis=feature_analysis,
                    confidence_level=confidence_level
                )
                
        except Exception as e:
            logger.error(f"Deep learning detection error: {e}")
            return self._fallback_detection(image)
    
    def _fallback_detection(self, image: np.ndarray) -> DLDetectionResult:
        """Fallback detection when deep learning model is not available"""
        
        # Use traditional computer vision techniques
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            # Basic tampering indicators
            edge_density = np.sum(cv2.Canny(gray, 50, 150) > 0) / gray.size
            noise_level = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            # Simple heuristic scoring
            tamper_score = 0.0
            if edge_density > 0.15:
                tamper_score += 0.4
            if noise_level < 50:
                tamper_score += 0.3
            
            authenticity_score = 1.0 - tamper_score
            
            # Create dummy attention map
            attention_map = np.ones((image.shape[0], image.shape[1])) * 0.5
            
            return DLDetectionResult(
                authenticity_score=authenticity_score,
                tamper_probability=tamper_score,
                attention_map=attention_map,
                feature_analysis={
                    'edge_density': edge_density,
                    'noise_level': noise_level,
                    'detection_method': 'fallback'
                },
                confidence_level='medium'
            )
            
        except Exception as e:
            logger.error(f"Fallback detection error: {e}")
            return DLDetectionResult(
                authenticity_score=0.5,
                tamper_probability=0.5,
                attention_map=np.zeros((100, 100)),
                feature_analysis={'error': str(e)},
                confidence_level='low'
            )
    
    def _calculate_entropy(self, data: np.ndarray) -> float:
        """Calculate entropy of data"""
        try:
            # Normalize and bin the data
            data_normalized = (data - np.min(data)) / (np.max(data) - np.min(data) + 1e-8)
            hist, _ = np.histogram(data_normalized, bins=50, density=True)
            
            # Calculate entropy
            entropy = -np.sum(hist * np.log2(hist + 1e-8))
            return entropy
        except:
            return 0.0
    
    def _determine_confidence_level(self, max_prob: float) -> str:
        """Determine confidence level based on maximum probability"""
        if max_prob >= 0.9:
            return 'very_high'
        elif max_prob >= 0.7:
            return 'high'
        elif max_prob >= 0.5:
            return 'medium'
        else:
            return 'low'

class PerceptualHashDetector:
    """Perceptual hash-based duplicate and tamper detection"""
    
    def __init__(self):
        self.known_hashes = set()
        self.hash_threshold = 5  # Hamming distance threshold
        
    def add_known_image(self, image: np.ndarray):
        """Add image hash to known database"""
        try:
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            ahash = imagehash.average_hash(pil_image)
            phash = imagehash.phash(pil_image)
            dhash = imagehash.dhash(pil_image)
            
            self.known_hashes.add((str(ahash), str(phash), str(dhash)))
        except Exception as e:
            logger.error(f"Hash calculation error: {e}")
    
    def check_similarity(self, image: np.ndarray) -> Dict[str, Any]:
        """Check if image is similar to known images"""
        try:
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            ahash = imagehash.average_hash(pil_image)
            phash = imagehash.phash(pil_image)
            dhash = imagehash.dhash(pil_image)
            
            min_distance = float('inf')
            similar_found = False
            
            for known_ahash, known_phash, known_dhash in self.known_hashes:
                # Calculate distances
                a_dist = ahash - imagehash.hex_to_hash(known_ahash)
                p_dist = phash - imagehash.hex_to_hash(known_phash)
                d_dist = dhash - imagehash.hex_to_hash(known_dhash)
                
                avg_distance = (a_dist + p_dist + d_dist) / 3
                min_distance = min(min_distance, avg_distance)
                
                if avg_distance < self.hash_threshold:
                    similar_found = True
                    break
            
            return {
                'similar_found': similar_found,
                'min_distance': float(min_distance) if min_distance != float('inf') else 999.0,
                'current_hashes': {
                    'ahash': str(ahash),
                    'phash': str(phash),
                    'dhash': str(dhash)
                }
            }
            
        except Exception as e:
            logger.error(f"Similarity check error: {e}")
            return {
                'similar_found': False,
                'min_distance': float('inf'),
                'error': str(e)
            }

# Global instances
dl_detector = DeepLearningDetector()
hash_detector = PerceptualHashDetector()
