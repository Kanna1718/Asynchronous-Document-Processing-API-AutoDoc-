import requests
import os

# Configuration
BASE_URL = "http://127.0.0.1:8000/api/v1"
USERNAME = "testuser"
PASSWORD = "testpassword123"
EMAIL = "testuser@example.com"
FILE_PATH = "sample - sample.pdf"

def run_test():
    session = requests.Session()

    # 1. Signup
    print(f"Step 1: Signing up user '{USERNAME}'...")
    signup_data = {
        "username": USERNAME,
        "password": PASSWORD,
        "email": EMAIL
    }
    try:
        res = session.post(f"{BASE_URL}/auth/signup/", json=signup_data)
        if res.status_code == 200:
            print("✅ Signup successful.")
        elif res.status_code == 400 and "already exists" in res.text:
            print("ℹ️ User already exists (skipping signup).")
        else:
            print(f"❌ Signup failed: {res.status_code} - {res.text}")
            return
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return

    # 2. Login
    print(f"\nStep 2: Logging in...")
    login_data = {
        "username": USERNAME,
        "password": PASSWORD
    }
    res = session.post(f"{BASE_URL}/auth/login/", json=login_data)
    
    if res.status_code == 200:
        print("✅ Login successful.")
        token = res.json().get("token")
        # Ensure token is set in cookies or headers (depending on backend logic)
        # Based on routes_auth.py, it sets a cookie but also returns a token. 
        # Requests session handles cookies automatically.
    else:
        print(f"❌ Login failed: {res.status_code} - {res.text}")
        return

    # 3. Upload File
    print(f"\nStep 3: Uploading '{FILE_PATH}'...")
    if not os.path.exists(FILE_PATH):
        print(f"❌ File '{FILE_PATH}' not found!")
        return

    with open(FILE_PATH, 'rb') as f:
        files = {'file': (FILE_PATH, f, 'application/pdf')}
        # Using upload-sync for immediate feedback test, though typically async is better
        res = session.post(f"{BASE_URL}/documents/upload-sync/", files=files)
        
    if res.status_code == 200:
        print("✅ Upload successful!")
        print("Response:", res.json())
    else:
        print(f"❌ Upload failed: {res.status_code} - {res.text}")

if __name__ == "__main__":
    run_test()
