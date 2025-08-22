"""
Quick comparison of both test images
"""
import requests
import json

def quick_compare():
    base_url = "http://127.0.0.1:8000"
    
    results = {}
    
    for image_name in ["Test1.jpg", "Test2.jpg"]:
        try:
            image_path = f"server/testimages/{image_name}"
            with open(image_path, 'rb') as f:
                files = {"file": (image_name, f, "image/jpeg")}
                response = requests.post(f"{base_url}/detect", files=files, timeout=30)
            
            if response.status_code == 200:
                results[image_name] = response.json()
            
        except Exception as e:
            print(f"Error with {image_name}: {e}")
    
    print("🔄 COMPARISON RESULTS")
    print("="*50)
    
    for img, result in results.items():
        extracted = result['extracted']
        successful_fields = sum([1 for field in extracted.values() if field and field.strip()])
        
        print(f"\n📸 {img}:")
        print(f"   Status: {result['status']}")
        print(f"   Confidence: {result['confidence']:.3f}")
        print(f"   Data Extracted: {successful_fields}/6 fields")
        print(f"   Anomalies: {len(result['anomalies'])}")
        print(f"   UPI ID: {'✅' if extracted.get('upi_id') else '❌'}")
        print(f"   Amount: {'✅' if extracted.get('amount') else '❌'}")
        print(f"   Transaction ID: {'✅' if extracted.get('transaction_id') else '❌'}")
        print(f"   Merchant: {'✅' if extracted.get('merchant_name') else '❌'}")
    
    print(f"\n🎯 WINNER:")
    if results.get("Test2.jpg", {}).get('confidence', 0) > results.get("Test1.jpg", {}).get('confidence', 0):
        print("   Test2.jpg shows better confidence and data extraction!")
    else:
        print("   Test1.jpg shows better confidence")

if __name__ == "__main__":
    quick_compare()
