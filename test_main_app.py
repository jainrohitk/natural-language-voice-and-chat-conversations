import requests

print('🔍 Testing Azure MCP chat integration in main app...')

try:
    response = requests.post('http://127.0.0.1:5000/chat', 
        json={'message': 'list my resource groups'},
        headers={'Content-Type': 'application/json'},
        timeout=10
    )
    
    print(f'Status: {response.status_code}')
    if response.status_code == 200:
        result = response.json()
        print(f'✅ Success: {result.get("success")}')
        print(f'📍 Source: {result.get("source", "unknown")}')
        response_text = result.get('response', '')
        if len(response_text) > 200:
            print(f'📝 Response: {response_text[:200]}...')
        else:
            print(f'📝 Response: {response_text}')
    else:
        print(f'❌ Error: {response.text}')
        
except Exception as e:
    print(f'❌ Exception: {e}')

print('\n🔍 Testing non-Azure query...')

try:
    response = requests.post('http://127.0.0.1:5000/chat', 
        json={'message': 'hello, how are you?'},
        headers={'Content-Type': 'application/json'},
        timeout=10
    )
    
    print(f'Status: {response.status_code}')
    if response.status_code == 200:
        result = response.json()
        print(f'✅ Success: {result.get("success")}')
        print(f'📍 Source: {result.get("source", "unknown")}')
    else:
        print(f'❌ Error: {response.text}')
        
except Exception as e:
    print(f'❌ Exception: {e}')