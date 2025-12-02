import requests

proxy = {
    'http': 'http://RQQ6C0VF:MZH4VXZU@154.16.76.9:49080',
    'https': 'http://RQQ6C0VF:MZH4VXZU@154.16.76.9:49080'
}

try:
    print("Testing proxy...")
    response = requests.get('https://httpbin.org/ip', proxies=proxy, timeout=10)
    print(f"✅ Proxy works!")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"❌ Proxy failed: {e}")
