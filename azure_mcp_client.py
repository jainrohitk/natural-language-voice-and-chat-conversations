"""
Azure MCP Client
A standalone Azure resource management client using MCP protocol.
This provides Azure resource management capabilities without VS Code dependencies.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Azure SDK imports
from azure.identity import DefaultAzureCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import AzureError

# MCP imports
from mcp.server import Server
from mcp.types import Tool, TextContent, Resource
from mcp.server.models import InitializationOptions

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AzureConfig:
    """Azure configuration settings"""
    subscription_id: str
    tenant_id: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None

class AzureMCPClient:
    """
    Azure MCP Client that provides Azure resource management capabilities
    """
    
    def __init__(self, config: AzureConfig):
        self.config = config
        self.credential = DefaultAzureCredential()
        self.resource_client = None
        self.storage_client = None
        self.cognitive_client = None
        self.server = Server("azure-mcp-client")
        self._setup_tools()
    
    def _setup_tools(self):
        """Setup MCP tools for Azure operations"""
        
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List available Azure tools"""
            return [
                Tool(
                    name="list_resource_groups",
                    description="List all resource groups in the subscription"
                ),
                Tool(
                    name="list_resources",
                    description="List resources in a specific resource group",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "resource_group_name": {
                                "type": "string",
                                "description": "Name of the resource group"
                            }
                        },
                        "required": ["resource_group_name"]
                    }
                ),
                Tool(
                    name="list_storage_accounts",
                    description="List storage accounts in the subscription"
                ),
                Tool(
                    name="list_cognitive_services",
                    description="List cognitive services accounts in the subscription"
                ),
                Tool(
                    name="get_storage_account_keys",
                    description="Get access keys for a storage account",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "resource_group_name": {
                                "type": "string",
                                "description": "Name of the resource group"
                            },
                            "account_name": {
                                "type": "string",
                                "description": "Name of the storage account"
                            }
                        },
                        "required": ["resource_group_name", "account_name"]
                    }
                ),
                Tool(
                    name="list_blob_containers",
                    description="List blob containers in a storage account",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "storage_account_url": {
                                "type": "string",
                                "description": "URL of the storage account"
                            }
                        },
                        "required": ["storage_account_url"]
                    }
                ),
                Tool(
                    name="upload_blob",
                    description="Upload a blob to a storage container",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "storage_account_url": {
                                "type": "string",
                                "description": "URL of the storage account"
                            },
                            "container_name": {
                                "type": "string",
                                "description": "Name of the container"
                            },
                            "blob_name": {
                                "type": "string",
                                "description": "Name of the blob"
                            },
                            "data": {
                                "type": "string",
                                "description": "Data to upload (base64 encoded for binary)"
                            }
                        },
                        "required": ["storage_account_url", "container_name", "blob_name", "data"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> List[TextContent]:
            """Handle tool calls"""
            try:
                if name == "list_resource_groups":
                    return await self._list_resource_groups()
                elif name == "list_resources":
                    return await self._list_resources(arguments["resource_group_name"])
                elif name == "list_storage_accounts":
                    return await self._list_storage_accounts()
                elif name == "list_cognitive_services":
                    return await self._list_cognitive_services()
                elif name == "get_storage_account_keys":
                    return await self._get_storage_account_keys(
                        arguments["resource_group_name"],
                        arguments["account_name"]
                    )
                elif name == "list_blob_containers":
                    return await self._list_blob_containers(arguments["storage_account_url"])
                elif name == "upload_blob":
                    return await self._upload_blob(
                        arguments["storage_account_url"],
                        arguments["container_name"],
                        arguments["blob_name"],
                        arguments["data"]
                    )
                else:
                    return [TextContent(type="text", text=f"Unknown tool: {name}")]
            except Exception as e:
                logger.error(f"Error calling tool {name}: {e}")
                return [TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def initialize(self):
        """Initialize Azure clients"""
        try:
            self.resource_client = ResourceManagementClient(
                self.credential, 
                self.config.subscription_id
            )
            self.storage_client = StorageManagementClient(
                self.credential, 
                self.config.subscription_id
            )
            self.cognitive_client = CognitiveServicesManagementClient(
                self.credential, 
                self.config.subscription_id
            )
            logger.info("Azure MCP Client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Azure clients: {e}")
            raise
    
    async def _list_resource_groups(self) -> List[TextContent]:
        """List all resource groups"""
        try:
            resource_groups = []
            for rg in self.resource_client.resource_groups.list():
                resource_groups.append({
                    "name": rg.name,
                    "location": rg.location,
                    "tags": rg.tags or {}
                })
            
            result = {
                "resource_groups": resource_groups,
                "count": len(resource_groups)
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _list_resources(self, resource_group_name: str) -> List[TextContent]:
        """List resources in a resource group"""
        try:
            resources = []
            for resource in self.resource_client.resources.list_by_resource_group(resource_group_name):
                resources.append({
                    "name": resource.name,
                    "type": resource.type,
                    "location": resource.location,
                    "tags": resource.tags or {}
                })
            
            result = {
                "resource_group": resource_group_name,
                "resources": resources,
                "count": len(resources)
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _list_storage_accounts(self) -> List[TextContent]:
        """List storage accounts in the subscription"""
        try:
            storage_accounts = []
            for account in self.storage_client.storage_accounts.list():
                storage_accounts.append({
                    "name": account.name,
                    "resource_group": account.id.split('/')[4],  # Extract RG from resource ID
                    "location": account.location,
                    "kind": account.kind,
                    "sku": account.sku.name if account.sku else None,
                    "primary_endpoints": {
                        "blob": account.primary_endpoints.blob if account.primary_endpoints else None,
                        "file": account.primary_endpoints.file if account.primary_endpoints else None,
                        "table": account.primary_endpoints.table if account.primary_endpoints else None,
                        "queue": account.primary_endpoints.queue if account.primary_endpoints else None
                    }
                })
            
            result = {
                "storage_accounts": storage_accounts,
                "count": len(storage_accounts)
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _list_cognitive_services(self) -> List[TextContent]:
        """List cognitive services accounts"""
        try:
            cognitive_accounts = []
            for account in self.cognitive_client.accounts.list():
                cognitive_accounts.append({
                    "name": account.name,
                    "resource_group": account.id.split('/')[4],  # Extract RG from resource ID
                    "location": account.location,
                    "kind": account.kind,
                    "sku": account.sku.name if account.sku else None,
                    "endpoint": account.properties.endpoint if account.properties else None
                })
            
            result = {
                "cognitive_services": cognitive_accounts,
                "count": len(cognitive_accounts)
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _get_storage_account_keys(self, resource_group_name: str, account_name: str) -> List[TextContent]:
        """Get storage account access keys"""
        try:
            keys = self.storage_client.storage_accounts.list_keys(
                resource_group_name, 
                account_name
            )
            
            key_info = []
            for key in keys.keys:
                key_info.append({
                    "key_name": key.key_name,
                    "permissions": key.permissions,
                    "key": key.value  # Be careful with this in production!
                })
            
            result = {
                "account_name": account_name,
                "resource_group": resource_group_name,
                "keys": key_info
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _list_blob_containers(self, storage_account_url: str) -> List[TextContent]:
        """List blob containers in a storage account"""
        try:
            blob_service_client = BlobServiceClient(
                account_url=storage_account_url,
                credential=self.credential
            )
            
            containers = []
            for container in blob_service_client.list_containers():
                containers.append({
                    "name": container.name,
                    "last_modified": container.last_modified.isoformat() if container.last_modified else None,
                    "metadata": container.metadata or {}
                })
            
            result = {
                "storage_account_url": storage_account_url,
                "containers": containers,
                "count": len(containers)
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]
    
    async def _upload_blob(self, storage_account_url: str, container_name: str, 
                          blob_name: str, data: str) -> List[TextContent]:
        """Upload a blob to storage"""
        try:
            blob_service_client = BlobServiceClient(
                account_url=storage_account_url,
                credential=self.credential
            )
            
            blob_client = blob_service_client.get_blob_client(
                container=container_name,
                blob=blob_name
            )
            
            # Upload the blob
            blob_client.upload_blob(data, overwrite=True)
            
            result = {
                "storage_account_url": storage_account_url,
                "container_name": container_name,
                "blob_name": blob_name,
                "status": "uploaded",
                "blob_url": blob_client.url
            }
            
            return [TextContent(
                type="text", 
                text=json.dumps(result, indent=2)
            )]
        except AzureError as e:
            return [TextContent(type="text", text=f"Azure Error: {str(e)}")]


class AzureMCPManager:
    """
    Manager class for Azure MCP operations
    Provides a simplified interface for Flask integration
    """
    
    def __init__(self, subscription_id: str):
        self.config = AzureConfig(subscription_id=subscription_id)
        self.client = AzureMCPClient(self.config)
        self.initialized = False
    
    async def initialize(self):
        """Initialize the Azure MCP client"""
        if not self.initialized:
            await self.client.initialize()
            self.initialized = True
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute an Azure tool and return the result"""
        if not self.initialized:
            await self.initialize()
        
        arguments = arguments or {}
        
        try:
            # Call the appropriate method directly with proper error checking
            if tool_name == "list_resource_groups":
                result = await self.client._list_resource_groups()
            elif tool_name == "list_resources":
                resource_group_name = arguments.get("resource_group_name")
                if not resource_group_name:
                    return {"error": "resource_group_name is required"}
                result = await self.client._list_resources(str(resource_group_name))
            elif tool_name == "list_storage_accounts":
                result = await self.client._list_storage_accounts()
            elif tool_name == "list_cognitive_services":
                result = await self.client._list_cognitive_services()
            elif tool_name == "get_storage_account_keys":
                resource_group_name = arguments.get("resource_group_name")
                account_name = arguments.get("account_name")
                if not resource_group_name or not account_name:
                    return {"error": "resource_group_name and account_name are required"}
                result = await self.client._get_storage_account_keys(
                    str(resource_group_name),
                    str(account_name)
                )
            elif tool_name == "list_blob_containers":
                storage_account_url = arguments.get("storage_account_url")
                if not storage_account_url:
                    return {"error": "storage_account_url is required"}
                result = await self.client._list_blob_containers(str(storage_account_url))
            elif tool_name == "upload_blob":
                storage_account_url = arguments.get("storage_account_url")
                container_name = arguments.get("container_name")
                blob_name = arguments.get("blob_name")
                data = arguments.get("data")
                if not all([storage_account_url, container_name, blob_name, data]):
                    return {"error": "storage_account_url, container_name, blob_name, and data are required"}
                result = await self.client._upload_blob(
                    str(storage_account_url),
                    str(container_name),
                    str(blob_name),
                    str(data)
                )
            else:
                return {"error": f"Unknown tool: {tool_name}"}
            
            # Parse the result
            if result and len(result) > 0:
                try:
                    return json.loads(result[0].text)
                except json.JSONDecodeError:
                    return {"result": result[0].text}
            
            return {"error": "No result returned"}
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {"error": str(e)}
    
    async def list_resource_groups(self) -> Dict[str, Any]:
        """List all resource groups"""
        return await self.execute_tool("list_resource_groups")
    
    async def list_storage_accounts(self) -> Dict[str, Any]:
        """List storage accounts"""
        return await self.execute_tool("list_storage_accounts")
    
    async def list_cognitive_services(self) -> Dict[str, Any]:
        """List cognitive services"""
        return await self.execute_tool("list_cognitive_services")
    
    async def list_resources(self, resource_group_name: str) -> Dict[str, Any]:
        """List resources in a resource group"""
        return await self.execute_tool("list_resources", {"resource_group_name": resource_group_name})


# Synchronous wrapper functions for Flask integration
def create_azure_manager(subscription_id: str) -> AzureMCPManager:
    """Create an Azure MCP manager"""
    return AzureMCPManager(subscription_id)

def run_async_tool(manager: AzureMCPManager, coro):
    """Run an async tool synchronously"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def get_current_subscription_id():
    """Get the current Azure subscription ID from Azure CLI"""
    try:
        import subprocess
        result = subprocess.run(['az', 'account', 'show', '--query', 'id', '-o', 'tsv'], 
                              capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except Exception as e:
        logger.error(f"Failed to get current subscription ID: {e}")
        return None

if __name__ == "__main__":
    # Test the Azure MCP client
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    # Get current subscription from Azure CLI
    subscription_id = get_current_subscription_id()
    if not subscription_id:
        print("❌ Could not get current Azure subscription. Please run 'az login' first.")
        exit(1)
    
    print(f"🔑 Using subscription: {subscription_id}")
    
    async def test_azure_mcp():
        """Test Azure MCP functionality"""
        # subscription_id is guaranteed to be str here due to the check above
        manager = AzureMCPManager(subscription_id)  # type: ignore
        
        try:
            # Initialize the manager
            await manager.initialize()
            print("✅ Azure MCP Manager initialized successfully")
            
            # Test listing resource groups
            print("\n📁 Listing resource groups...")
            rg_result = await manager.list_resource_groups()
            print(f"Found {rg_result.get('count', 0)} resource groups")
            if rg_result.get('resource_groups'):
                for rg in rg_result['resource_groups'][:3]:  # Show first 3
                    print(f"  - {rg['name']} ({rg['location']})")
            
            # Test listing storage accounts
            print("\n💾 Listing storage accounts...")
            storage_result = await manager.list_storage_accounts()
            print(f"Found {storage_result.get('count', 0)} storage accounts")
            if storage_result.get('storage_accounts'):
                for sa in storage_result['storage_accounts'][:3]:  # Show first 3
                    print(f"  - {sa['name']} ({sa['location']}) - {sa['kind']}")
            
            # Test listing cognitive services
            print("\n🧠 Listing cognitive services...")
            cognitive_result = await manager.list_cognitive_services()
            print(f"Found {cognitive_result.get('count', 0)} cognitive services")
            if cognitive_result.get('cognitive_services'):
                for cs in cognitive_result['cognitive_services'][:3]:  # Show first 3
                    print(f"  - {cs['name']} ({cs['location']}) - {cs['kind']}")
            
            print("\n✅ All tests completed successfully!")
            
        except Exception as e:
            print(f"❌ Error during testing: {e}")
            import traceback
            traceback.print_exc()
    
    # Run the test
    asyncio.run(test_azure_mcp())