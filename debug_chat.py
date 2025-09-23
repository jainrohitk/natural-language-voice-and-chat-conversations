#!/usr/bin/env python3
"""Debug chat response format."""

import requests
import json

def debug_chat_response():
    """Debug the Flask chat endpoint response format."""
    
    base_url = "http://localhost:5000"
    chat_url = f"{base_url}/chat"
    
    print("🔍 Debugging Chat Response Format")
    print("=" * 40)
    
    message = "Hello, how are you?"
    
    try:
        response = requests.post(
            chat_url,
            json={"message": message},
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        print(f"Raw Content: {response.text}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"JSON Data: {json.dumps(data, indent=2)}")
            except json.JSONDecodeError as e:
                print(f"JSON Decode Error: {e}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_chat_response()