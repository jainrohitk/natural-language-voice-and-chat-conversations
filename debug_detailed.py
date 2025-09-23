#!/usr/bin/env python3
"""Debug chat with detailed logging."""

import requests
import json
import time

def debug_chat_detailed():
    """Debug the Flask chat endpoint with detailed output."""
    
    base_url = "http://localhost:5000"
    chat_url = f"{base_url}/chat"
    
    test_messages = [
        "What is 2 + 2?",
        "What is the capital of France?",
        "Tell me about Python programming"
    ]
    
    print("🔍 Detailed Chat Debug")
    print("=" * 50)
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{i}. Testing: '{message}'")
        print("   Sending request...")
        
        try:
            # Send with thread_id: null to force new conversation
            request_data = {
                "message": message,
                "thread_id": None  # Force new conversation
            }
            print(f"   Request data: {json.dumps(request_data, indent=2)}")
            
            response = requests.post(
                chat_url,
                json=request_data,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"   Status: {response.status_code}")
            print(f"   Headers: {dict(response.headers)}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   Full Response: {json.dumps(data, indent=2)}")
                
                reply = data.get('response', data.get('reply', 'No reply received'))
                thread_id = data.get('thread_id', 'No thread ID')
                success = data.get('success', False)
                
                print(f"   Success: {success}")
                print(f"   Thread: {thread_id}")
                print(f"   Reply Preview: {reply[:200]}{'...' if len(reply) > 200 else ''}")
            else:
                print(f"   Error Response: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"   Request Error: {e}")
        except Exception as e:
            print(f"   Unexpected Error: {e}")
        
        print("   " + "-" * 40)
        time.sleep(2)
    
    print("\n✅ Detailed debug completed!")

if __name__ == "__main__":
    debug_chat_detailed()