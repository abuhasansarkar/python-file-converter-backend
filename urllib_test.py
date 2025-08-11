import urllib.request
import json

try:
    print("Testing basic connection...")
    with urllib.request.urlopen("http://127.0.0.1:8000/api/support/status/") as response:
        data = response.read()
        print(f"Success! Response: {data.decode()}")
except Exception as e:
    print(f"Error: {e}")
    
try:
    print("Testing admin page...")
    with urllib.request.urlopen("http://127.0.0.1:8000/admin/") as response:
        print(f"Admin page status: {response.status}")
except Exception as e:
    print(f"Admin page error: {e}")
