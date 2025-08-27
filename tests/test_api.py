import requests
import time
import json

BASE_URL = "http://localhost:8000/api"

def test_report_generation():
    """Test the complete report generation flow"""
    
    print("=" * 50)
    print("Testing Report Generation API")
    print("=" * 50)
    
    # Step 1: Trigger report generation
    print("\n1. Triggering report generation...")
    response = requests.post(f"{BASE_URL}/trigger_report")
    
    if response.status_code != 200:
        print(f"Error: {response.status_code} - {response.text}")
        return
    
    data = response.json()
    report_id = data.get("report_id")
    print(f"   ✓ Report triggered successfully")
    print(f"   Report ID: {report_id}")
    
    # Step 2: Poll for report status
    print("\n2. Checking report status...")
    max_attempts = 30  # Wait max 30 seconds
    attempt = 0
    
    while attempt < max_attempts:
        response = requests.get(f"{BASE_URL}/get_report/{report_id}")
        
        if response.status_code != 200:
            print(f"Error: {response.status_code} - {response.text}")
            return
        
        data = response.json()
        status = data.get("status")
        
        if status == "Complete":
            print(f"   ✓ Report completed successfully!")
            
            # Show CSV preview
            csv_data = data.get("data", "")
            lines = csv_data.split('\n')[:5]  # Show first 5 lines
            print("\n3. CSV Preview:")
            for line in lines:
                print(f"   {line}")
            
            # Test CSV download endpoint
            print("\n4. Testing CSV download endpoint...")
            response = requests.get(f"{BASE_URL}/get_report_csv/{report_id}")
            if response.status_code == 200:
                print(f"   ✓ CSV download successful")
                print(f"   File size: {len(response.content)} bytes")
            
            break
            
        elif status == "Failed":
            print(f"   ✗ Report generation failed")
            print(f"   Error: {data.get('error', 'Unknown error')}")
            break
            
        else:
            print(f"   Status: {status} (attempt {attempt + 1}/{max_attempts})")
            time.sleep(1)
            attempt += 1
    
    if attempt >= max_attempts:
        print("   ⚠ Timeout: Report generation took too long")
    
    print("\n" + "=" * 50)
    print("Test completed")
    print("=" * 50)

if __name__ == "__main__":
    # Check if API is running
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            test_report_generation()
        else:
            print("API is not healthy")
    except requests.exceptions.ConnectionError:
        print("Error: Cannot connect to API. Make sure the server is running on http://localhost:8000")