#!/usr/bin/env python3
"""
Debug the simplified Azure MCP app
"""

try:
    print("🔍 Testing simplified Azure MCP app...")
    
    # Test imports
    print("1. Testing imports...")
    from test_azure_mcp_app import app, is_azure_query, process_azure_mcp_query
    print("✅ All imports successful")
    
    # Test query detection
    print("\n2. Testing query detection...")
    test_queries = [
        'list my resource groups',
        'show storage accounts', 
        'what cognitive services do I have?',
        'hello world'
    ]
    
    for query in test_queries:
        result = is_azure_query(query)
        print(f"   Query: '{query}' -> Tool: {result}")
    
    # Test Azure MCP manager
    print("\n3. Testing Azure MCP manager...")
    from test_azure_mcp_app import get_azure_mcp_manager
    manager = get_azure_mcp_manager()
    print(f"✅ Azure MCP manager created: {type(manager)}")
    
    # Test process function (without async)
    print("\n4. Testing response processing...")
    import asyncio
    
    async def test_process():
        try:
            response = await process_azure_mcp_query('list_resource_groups')
            print(f"✅ Response preview: {response[:100]}...")
            return True
        except Exception as e:
            print(f"❌ Process error: {e}")
            return False
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    success = loop.run_until_complete(test_process())
    loop.close()
    
    if success:
        print("\n🎯 All tests passed! The simplified app should work.")
    else:
        print("\n❌ Process function failed.")
        
except Exception as e:
    print(f"❌ Error during testing: {e}")
    import traceback
    traceback.print_exc()