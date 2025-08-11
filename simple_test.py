import requests
import time

def test_simple():
    try:
        print("Testing server connection...")
        response = requests.get("http://127.0.0.1:8000/api/support/status/", timeout=5)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        return True
    except requests.exceptions.ConnectionError:
        print("❌ Connection refused - server may not be running")
        return False
    except requests.exceptions.Timeout:
        print("❌ Request timeout")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    test_simple()
