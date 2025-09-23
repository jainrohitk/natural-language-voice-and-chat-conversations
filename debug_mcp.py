#!/usr/bin/env python3
"""
Debug script for MCP integration issues
"""

import os
import sys
from dotenv import load_dotenv

# Add current directory to Python path to import mcp_client
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

def test_mcp_functions():
    """Test the MCP helper functions"""
    print("🔍 Debugging MCP Integration")
    print("=" * 40)
    
    # Test 1: Check environment variables
    print("\n1. Environment Variables:")
    print(f"   MCP_ENABLED: {os.getenv('MCP_ENABLED')}")
    print(f"   MCP_SERVER_URL: {os.getenv('MCP_SERVER_URL')}")
    print(f"   MCP_SERVER_ACCESS_KEY: {'***' if os.getenv('MCP_SERVER_ACCESS_KEY') else 'None'}")
    
    # Test 2: Import MCP client
    print("\n2. Importing MCP Client:")
    try:
        from mcp_client import MCPClientSync
        print("   ✅ MCP client imported successfully")
    except Exception as e:
        print(f"   ❌ Failed to import MCP client: {e}")
        return
    
    # Test 3: Test Azure query detection
    print("\n3. Testing Azure Query Detection:")
    
    # Import the helper functions from app.py
    try:
        # We need to import the functions from app.py
        import importlib.util
        spec = importlib.util.spec_from_file_location("app", "app.py")
        app_module = importlib.util.module_from_spec(spec)
        sys.modules["app"] = app_module
        spec.loader.exec_module(app_module)
        
        test_messages = [
            "What Azure resources do I have?",
            "Show me my virtual machines",
            "Hello, how are you?",
            "List my subscription details"
        ]
        
        for msg in test_messages:
            is_azure = app_module.is_azure_resource_query(msg)
            print(f"   '{msg}' -> Azure query: {is_azure}")
            
    except Exception as e:
        print(f"   ❌ Failed to test query detection: {e}")
        return
    
    # Test 4: Test MCP client creation
    print("\n4. Testing MCP Client Creation:")
    try:
        client = app_module.get_mcp_client()
        if client:
            print("   ✅ MCP client created successfully")
            
            # Test connection
            print("\n5. Testing MCP Connection:")
            success, result = client.test_connection()
            print(f"   Connection test: {'✅ Success' if success else '❌ Failed'}")
            if not success:
                print(f"   Error: {result}")
                
        else:
            print("   ❌ MCP client is None")
    except Exception as e:
        print(f"   ❌ Failed to create MCP client: {e}")

if __name__ == "__main__":
    test_mcp_functions()