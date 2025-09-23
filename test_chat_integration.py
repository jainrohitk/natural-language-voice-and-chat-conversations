#!/usr/bin/env python3
"""
Test script for Azure MCP chat integration
"""

import requests
import json

def test_azure_mcp_chat():
    """Test Azure MCP queries through the chat endpoint"""
    
    base_url = "http://127.0.0.1:5000"
    
    # Test queries
    test_queries = [
        "list my resource groups",
        "show me storage accounts", 
        "what cognitive services do I have?",
        "hello, how are you?",  # Non-Azure query
        "tell me about Azure",  # General Azure query
    ]
    
    print("🔍 Testing Azure MCP Chat Integration")
    print("=" * 50)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Testing query: '{query}'")
        print("-" * 30)
        
        try:
            response = requests.post(
                f"{base_url}/chat",
                json={"message": query},
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('success'):
                    print(f"✅ Success!")
                    print(f"Source: {result.get('source', 'unknown')}")
                    print(f"Response: {result['response'][:200]}...")
                    if len(result['response']) > 200:
                        print("   [truncated]")
                else:
                    print(f"❌ Failed: {result.get('message', 'Unknown error')}")
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                print(f"Response: {response.text}")
                
        except Exception as e:
            print(f"❌ Exception: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Test completed!")

if __name__ == "__main__":
    test_azure_mcp_chat()