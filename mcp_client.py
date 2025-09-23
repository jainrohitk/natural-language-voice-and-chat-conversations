"""
MCP (Model Context Protocol) Client for Azure Function Integration
Provides connection and communication with remote MCP server for Azure resource management
"""

import os
import json
import logging
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class MCPClient:
    """Client for communicating with remote MCP Azure Function server"""
    
    def __init__(self, base_url: str = None, access_key: str = None):
        """
        Initialize MCP client
        
        Args:
            base_url: Base URL of the Azure Function MCP server
            access_key: Access key for authentication
        """
        self.base_url = base_url or os.getenv('MCP_SERVER_URL', 'https://remote-mcp-azure-func.azurewebsites.net')
        self.access_key = access_key or os.getenv('MCP_SERVER_ACCESS_KEY', '')
        self.session = None
        self.connected = False
        self.available_tools = []
        self.available_resources = []
        
        # Ensure base URL doesn't end with slash
        if self.base_url.endswith('/'):
            self.base_url = self.base_url[:-1]
        
        logger.info(f"MCP Client initialized with base URL: {self.base_url}")
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'Flask-MCP-Client/1.0'
            }
            
            # Add access key to headers if provided
            if self.access_key:
                headers['x-functions-key'] = self.access_key
            
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            )
        
        return self.session
    
    async def _make_request(self, method: str, endpoint: str, data: Dict = None, json_data: Dict = None) -> Tuple[bool, Dict]:
        """
        Make HTTP request to MCP server
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (without base URL)
            data: Request payload (form data)
            json_data: JSON request payload
            
        Returns:
            Tuple of (success, response_data)
        """
        try:
            session = await self._get_session()
            
            # For Azure Function MCP endpoints, use the full URL directly if endpoint is empty
            if endpoint.strip() == '':
                url = self.base_url
            else:
                url = f"{self.base_url}/api/{endpoint.lstrip('/')}"
            
            logger.debug(f"Making {method} request to: {url}")
            
            # Use json_data if provided, otherwise use data
            request_data = json_data if json_data is not None else data
            
            async with session.request(method, url, json=request_data) as response:
                response_text = await response.text()
                
                if response.status == 200:
                    try:
                        response_data = json.loads(response_text) if response_text else {}
                        return True, response_data
                    except json.JSONDecodeError:
                        return True, {'message': response_text}
                else:
                    logger.error(f"MCP request failed: {response.status} - {response_text}")
                    return False, {
                        'error': f"HTTP {response.status}",
                        'message': response_text
                    }
                    
        except asyncio.TimeoutError:
            logger.error("MCP request timed out")
            return False, {'error': 'timeout', 'message': 'Request timed out'}
        except Exception as e:
            logger.error(f"MCP request failed: {str(e)}")
            return False, {'error': 'exception', 'message': str(e)}
    
    async def test_connection(self) -> Tuple[bool, str]:
        """
        Test connection to MCP server
        
        Returns:
            Tuple of (success, message)
        """
        try:
            logger.info("Testing MCP server connection...")
            
            # For SSE endpoints, try a GET request with proper headers
            session = await self._get_session()
            
            # Add SSE-specific headers
            headers = {
                'Accept': 'text/event-stream',
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive'
            }
            
            # Add access key to headers if available
            if self.access_key:
                headers['x-functions-key'] = self.access_key
            
            async with session.get(self.base_url, headers=headers) as response:
                if response.status == 200:
                    # For SSE connections, we might get a stream
                    self.connected = True
                    message = f"✅ Successfully connected to MCP server at {self.base_url}"
                    logger.info(message)
                    return True, message
                else:
                    response_text = await response.text()
                    self.connected = False
                    error_msg = f"HTTP {response.status}: {response_text}"
                    message = f"❌ Failed to connect to MCP server: {error_msg}"
                    logger.error(message)
                    return False, message
                
        except Exception as e:
            self.connected = False
            message = f"❌ MCP connection test failed: {str(e)}"
            logger.error(message)
            return False, message
    
    async def discover_capabilities(self) -> Tuple[bool, Dict]:
        """
        Discover available tools and resources from MCP server
        
        Returns:
            Tuple of (success, capabilities_dict)
        """
        try:
            logger.info("Discovering MCP server capabilities...")
            
            # Get available tools
            tools_success, tools_response = await self._make_request('GET', 'tools')
            if tools_success:
                self.available_tools = tools_response.get('tools', [])
            
            # Get available resources
            resources_success, resources_response = await self._make_request('GET', 'resources')
            if resources_success:
                self.available_resources = resources_response.get('resources', [])
            
            capabilities = {
                'tools': self.available_tools,
                'resources': self.available_resources,
                'tools_count': len(self.available_tools),
                'resources_count': len(self.available_resources)
            }
            
            if tools_success or resources_success:
                logger.info(f"Discovered {len(self.available_tools)} tools and {len(self.available_resources)} resources")
                return True, capabilities
            else:
                return False, {'error': 'Failed to discover capabilities'}
                
        except Exception as e:
            logger.error(f"Failed to discover MCP capabilities: {str(e)}")
            return False, {'error': str(e)}
    
    async def call_tool(self, tool_name: str, parameters: Dict = None) -> Tuple[bool, Dict]:
        """
        Call a specific tool on the MCP server
        
        Args:
            tool_name: Name of the tool to call
            parameters: Parameters to pass to the tool
            
        Returns:
            Tuple of (success, result_dict)
        """
        try:
            logger.info(f"Calling MCP tool: {tool_name}")
            
            payload = {
                'tool': tool_name,
                'parameters': parameters or {}
            }
            
            success, response = await self._make_request('POST', 'tools/call', payload)
            
            if success:
                logger.info(f"Tool {tool_name} executed successfully")
                return True, response
            else:
                logger.error(f"Tool {tool_name} execution failed: {response}")
                return False, response
                
        except Exception as e:
            logger.error(f"Failed to call MCP tool {tool_name}: {str(e)}")
            return False, {'error': str(e)}
    
    async def get_resource(self, resource_uri: str) -> Tuple[bool, Dict]:
        """
        Get a specific resource from the MCP server
        
        Args:
            resource_uri: URI of the resource to retrieve
            
        Returns:
            Tuple of (success, resource_dict)
        """
        try:
            logger.info(f"Getting MCP resource: {resource_uri}")
            
            # URL encode the resource URI for safe transmission
            from urllib.parse import quote
            encoded_uri = quote(resource_uri, safe='')
            
            success, response = await self._make_request('GET', f'resources/{encoded_uri}')
            
            if success:
                logger.info(f"Resource {resource_uri} retrieved successfully")
                return True, response
            else:
                logger.error(f"Failed to get resource {resource_uri}: {response}")
                return False, response
                
        except Exception as e:
            logger.error(f"Failed to get MCP resource {resource_uri}: {str(e)}")
            return False, {'error': str(e)}
    
    async def list_azure_resources(self, resource_type: str = None, subscription_id: str = None) -> Tuple[bool, List[Dict]]:
        """
        List Azure resources through MCP server
        
        Args:
            resource_type: Type of Azure resource (optional)
            subscription_id: Azure subscription ID (optional)
            
        Returns:
            Tuple of (success, resources_list)
        """
        try:
            logger.info(f"Listing Azure resources via MCP (type: {resource_type})")
            
            params = {}
            if resource_type:
                params['type'] = resource_type
            if subscription_id:
                params['subscription'] = subscription_id
            
            success, response = await self._make_request('POST', 'azure/resources/list', params)
            
            if success:
                resources = response.get('resources', [])
                logger.info(f"Retrieved {len(resources)} Azure resources")
                return True, resources
            else:
                logger.error(f"Failed to list Azure resources: {response}")
                return False, []
                
        except Exception as e:
            logger.error(f"Failed to list Azure resources: {str(e)}")
            return False, []
    
    async def close(self):
        """Close the HTTP session"""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.info("MCP client session closed")


# Synchronous wrapper functions for easy integration with Flask
class MCPClientSync:
    """Synchronous wrapper for MCPClient for Flask integration"""
    
    def __init__(self, base_url: str = None, access_key: str = None):
        self.client = MCPClient(base_url, access_key)
        self._loop = None
    
    def _get_event_loop(self):
        """Get or create event loop for async operations"""
        try:
            # Try to get the current event loop
            self._loop = asyncio.get_event_loop()
            if self._loop.is_closed():
                self._loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self._loop)
        except RuntimeError:
            # No event loop in current thread, create new one
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
        
        return self._loop
    
    def test_connection(self) -> Tuple[bool, str]:
        """Synchronous version of test_connection"""
        loop = self._get_event_loop()
        return loop.run_until_complete(self.client.test_connection())
    
    def discover_capabilities(self) -> Tuple[bool, Dict]:
        """Synchronous version of discover_capabilities"""
        loop = self._get_event_loop()
        return loop.run_until_complete(self.client.discover_capabilities())
    
    def call_tool(self, tool_name: str, parameters: Dict = None) -> Tuple[bool, Dict]:
        """Synchronous version of call_tool"""
        loop = self._get_event_loop()
        return loop.run_until_complete(self.client.call_tool(tool_name, parameters))
    
    def list_azure_resources(self, resource_type: str = None, subscription_id: str = None) -> Tuple[bool, List[Dict]]:
        """Synchronous version of list_azure_resources"""
        loop = self._get_event_loop()
        return loop.run_until_complete(self.client.list_azure_resources(resource_type, subscription_id))
    
    def close(self):
        """Close the client connection"""
        if self._loop:
            self._loop.run_until_complete(self.client.close())


# Factory function for easy instantiation
def create_mcp_client(sync: bool = True) -> MCPClientSync or MCPClient:
    """
    Create MCP client instance
    
    Args:
        sync: If True, return synchronous wrapper; if False, return async client
        
    Returns:
        MCPClientSync or MCPClient instance
    """
    base_url = os.getenv('MCP_SERVER_URL', 'https://remote-mcp-azure-func.azurewebsites.net')
    access_key = os.getenv('MCP_SERVER_ACCESS_KEY', '')
    
    if sync:
        return MCPClientSync(base_url, access_key)
    else:
        return MCPClient(base_url, access_key)


if __name__ == "__main__":
    """Test script for MCP client"""
    import asyncio
    
    async def test_mcp_client():
        """Test the MCP client functionality"""
        print("Testing MCP Client...")
        
        client = MCPClient()
        
        # Test connection
        success, message = await client.test_connection()
        print(f"Connection test: {message}")
        
        if success:
            # Discover capabilities
            success, capabilities = await client.discover_capabilities()
            if success:
                print(f"Available tools: {capabilities.get('tools_count', 0)}")
                print(f"Available resources: {capabilities.get('resources_count', 0)}")
                
                # List some tools
                tools = capabilities.get('tools', [])
                if tools:
                    print("\nAvailable MCP tools:")
                    for tool in tools[:5]:  # Show first 5 tools
                        print(f"  - {tool.get('name', 'Unknown')}: {tool.get('description', 'No description')}")
        
        await client.close()
    
    # Run the test
    asyncio.run(test_mcp_client())