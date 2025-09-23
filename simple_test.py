#!/usr/bin/env python3
"""Simple test for debugging."""

import requests
import json

def simple_test():
    """Simple test with one message."""
    
    base_url = "http://localhost:5000"
    chat_url = f"{base_url}/chat"
    
    message = "What is 2+2?"
    print(f"Testing: '{message}'")
    
    try:
        response = requests.post(
            chat_url,
            json={"message": message},
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    simple_test()