"""
Test Azure MCP Client with Direct Authentication
This test uses the current subscription ID directly.
"""

import asyncio
import json
from azure_mcp_client import AzureMCPManager

async def test_azure_with_known_subscription():
    """Test Azure MCP with the known subscription ID"""
    
    # Use the subscription ID from your az account show output
    subscription_id = "95ed7532-532b-45ba-89b7-18ac7040fa65"
    
    print(f"🔑 Testing with subscription: {subscription_id}")
    
    try:
        # Create and initialize the manager
        manager = AzureMCPManager(subscription_id)
        await manager.initialize()
        print("✅ Azure MCP Manager initialized successfully")
        
        # Test listing resource groups
        print("\n📁 Testing resource groups...")
        try:
            rg_result = await manager.list_resource_groups()
            if 'error' in rg_result:
                print(f"❌ Error listing resource groups: {rg_result['error']}")
            else:
                print(f"✅ Found {rg_result.get('count', 0)} resource groups")
                if rg_result.get('resource_groups'):
                    for rg in rg_result['resource_groups'][:3]:  # Show first 3
                        print(f"  - {rg['name']} ({rg['location']})")
        except Exception as e:
            print(f"❌ Exception listing resource groups: {e}")
        
        # Test listing storage accounts
        print("\n💾 Testing storage accounts...")
        try:
            storage_result = await manager.list_storage_accounts()
            if 'error' in storage_result:
                print(f"❌ Error listing storage accounts: {storage_result['error']}")
            else:
                print(f"✅ Found {storage_result.get('count', 0)} storage accounts")
                if storage_result.get('storage_accounts'):
                    for sa in storage_result['storage_accounts'][:3]:  # Show first 3
                        print(f"  - {sa['name']} ({sa['location']}) - {sa['kind']}")
        except Exception as e:
            print(f"❌ Exception listing storage accounts: {e}")
        
        # Test listing cognitive services
        print("\n🧠 Testing cognitive services...")
        try:
            cognitive_result = await manager.list_cognitive_services()
            if 'error' in cognitive_result:
                print(f"❌ Error listing cognitive services: {cognitive_result['error']}")
            else:
                print(f"✅ Found {cognitive_result.get('count', 0)} cognitive services")
                if cognitive_result.get('cognitive_services'):
                    for cs in cognitive_result['cognitive_services'][:3]:  # Show first 3
                        print(f"  - {cs['name']} ({cs['location']}) - {cs['kind']}")
        except Exception as e:
            print(f"❌ Exception listing cognitive services: {e}")
        
        print("\n✅ All tests completed!")
        
    except Exception as e:
        print(f"❌ Critical error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_azure_with_known_subscription())