import requests
import json
import os
from PIL import Image, ImageDraw, ImageFont
import io

def create_test_upi_image():
    """Create a simple test UPI payment screenshot"""
    # Create a simple test image
    img = Image.new('RGB', (400, 600), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use default font
    try:
        font = ImageFont.truetype("arial.ttf", 20)
        small_font = ImageFont.truetype("arial.ttf", 16)
    except:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    # Draw UPI payment details
    draw.text((50, 50), "Payment Successful", fill='green', font=font)
    draw.text((50, 100), "Amount: ₹ 500", fill='black', font=font)
    draw.text((50, 150), "To: john@paytm", fill='black', font=font)
    draw.text((50, 200), "Transaction ID: ABC123456789XYZ", fill='black', font=small_font)
    draw.text((50, 250), "Date: 20/08/2024 3:45 PM", fill='black', font=small_font)
    draw.text((50, 300), "Merchant: Test Store", fill='black', font=small_font)
    draw.text((50, 350), "Via Paytm", fill='blue', font=small_font)
    
    # Save the image
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return img_buffer

def test_api():
    """Test the UPI detection API"""
    base_url = "http://localhost:8000"
    
    print("Testing UPI Detection API...")
    print("=" * 50)
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"   Response: {response.json()}")
        else:
            print("❌ Health check failed")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server")
        print("   Make sure the server is running on http://localhost:8000")
        return False
    
    # Test config endpoint
    try:
        response = requests.get(f"{base_url}/config")
        if response.status_code == 200:
            print("✅ Config endpoint works")
            config = response.json()
            print(f"   Max image size: {config.get('max_image_size')} bytes")
            print(f"   Confidence threshold: {config.get('confidence_threshold')}")
        else:
            print("❌ Config endpoint failed")
    except Exception as e:
        print(f"⚠️  Config endpoint error: {e}")
    
    # Test detection with sample image
    print("\nTesting detection with sample image...")
    
    try:
        # Create test image
        test_image = create_test_upi_image()
        
        # Send to API
        files = {'file': ('test_upi.png', test_image, 'image/png')}
        response = requests.post(f"{base_url}/detect", files=files)
        
        if response.status_code == 200:
            print("✅ Detection API works")
            result = response.json()
            
            print(f"   Status: {result['status']}")
            print(f"   Confidence: {result['confidence']}")
            print(f"   Extracted UPI ID: {result['extracted']['upi_id']}")
            print(f"   Extracted Amount: {result['extracted']['amount']}")
            print(f"   Extracted Transaction ID: {result['extracted']['transaction_id']}")
            
            if result['anomalies']:
                print(f"   Anomalies detected: {len(result['anomalies'])}")
                for anomaly in result['anomalies'][:3]:  # Show first 3
                    print(f"     - {anomaly}")
            else:
                print("   No anomalies detected")
                
        else:
            print(f"❌ Detection API failed with status {response.status_code}")
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Detection test failed: {e}")
    
    print("\n" + "=" * 50)
    print("API testing completed!")

if __name__ == "__main__":
    test_api()
