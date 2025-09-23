"""
Simple Flask app to test Azure MCP chat integration
"""

import os
import logging
from flask import Flask, render_template, request, jsonify
import asyncio
from azure_mcp_client import AzureMCPManager

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.urandom(24)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global Azure MCP manager
azure_mcp_manager = None

def get_azure_mcp_manager():
    """Get or create the Azure MCP manager instance"""
    global azure_mcp_manager
    if azure_mcp_manager is None:
        azure_mcp_manager = AzureMCPManager(subscription_id="95ed7532-532b-45ba-89b7-18ac7040fa65")
    return azure_mcp_manager

def is_azure_query(message: str) -> str | None:
    """
    Detect if a message is Azure-related and return the appropriate MCP tool
    Returns the tool name if Azure-related, None otherwise
    """
    message_lower = message.lower()
    
    # Resource groups detection
    if any(keyword in message_lower for keyword in [
        'resource group', 'resource groups', 'list resource', 'show resource'
    ]):
        return 'list_resource_groups'
    
    # Storage accounts detection
    if any(keyword in message_lower for keyword in [
        'storage account', 'storage accounts', 'blob storage', 'list storage', 'show storage'
    ]):
        return 'list_storage_accounts'
    
    # Cognitive services detection
    if any(keyword in message_lower for keyword in [
        'cognitive service', 'cognitive services', 'ai service', 'ai services', 
        'list cognitive', 'show cognitive', 'openai', 'speech service'
    ]):
        return 'list_cognitive_services'
    
    return None

async def process_azure_mcp_query(tool_name: str) -> str:
    """
    Process an Azure MCP query and return formatted response for chat
    """
    try:
        mcp_manager = get_azure_mcp_manager()
        result = await mcp_manager.execute_tool(tool_name, {})
        
        if "error" in result:
            return f"❌ Error accessing Azure resources: {result['error']}"
        
        # Format response based on tool type
        if tool_name == 'list_resource_groups':
            resource_groups = result.get("resource_groups", [])
            if not resource_groups:
                return "📂 No resource groups found in your Azure subscription."
            
            response = f"📂 **Found {len(resource_groups)} Resource Groups:**\n\n"
            for rg in resource_groups[:10]:  # Limit to first 10
                response += f"• **{rg['name']}** - {rg['location']}\n"
            
            if len(resource_groups) > 10:
                response += f"\n... and {len(resource_groups) - 10} more resource groups."
            
            return response
        
        elif tool_name == 'list_storage_accounts':
            storage_accounts = result.get("storage_accounts", [])
            if not storage_accounts:
                return "💾 No storage accounts found in your Azure subscription."
            
            response = f"💾 **Found {len(storage_accounts)} Storage Accounts:**\n\n"
            for sa in storage_accounts[:10]:  # Limit to first 10
                response += f"• **{sa['name']}** ({sa['kind']}) - {sa['location']}\n"
                if sa.get('sku'):
                    response += f"  └ SKU: {sa['sku']}\n"
            
            if len(storage_accounts) > 10:
                response += f"\n... and {len(storage_accounts) - 10} more storage accounts."
            
            return response
        
        elif tool_name == 'list_cognitive_services':
            cognitive_services = result.get("cognitive_services", [])
            if not cognitive_services:
                return "🧠 No cognitive services found in your Azure subscription."
            
            response = f"🧠 **Found {len(cognitive_services)} Cognitive Services:**\n\n"
            for cs in cognitive_services[:10]:  # Limit to first 10
                response += f"• **{cs['name']}** ({cs['kind']}) - {cs['location']}\n"
                if cs.get('sku'):
                    response += f"  └ SKU: {cs['sku']}\n"
            
            if len(cognitive_services) > 10:
                response += f"\n... and {len(cognitive_services) - 10} more cognitive services."
            
            return response
        
        return "✅ Azure MCP query completed successfully."
        
    except Exception as e:
        return f"❌ Error processing Azure query: {str(e)}"

@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Azure MCP Chat Test</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            .chat-box { border: 1px solid #ccc; height: 400px; overflow-y: scroll; padding: 10px; margin-bottom: 10px; }
            .message { margin-bottom: 10px; padding: 8px; border-radius: 5px; }
            .user-message { background: #e3f2fd; text-align: right; }
            .azure-message { background: #f0f8ff; border-left: 4px solid #4a90e2; }
            .regular-message { background: #f5f5f5; }
            input[type="text"] { width: 70%; padding: 8px; }
            button { padding: 8px 16px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Azure MCP Chat Integration Test</h1>
            <div id="chat-box" class="chat-box"></div>
            <input type="text" id="message-input" placeholder="Try: 'list my resource groups' or 'hello'">
            <button onclick="sendMessage()">Send</button>
            
            <h3>Test Queries:</h3>
            <ul>
                <li>list my resource groups</li>
                <li>show me storage accounts</li>
                <li>what cognitive services do I have?</li>
                <li>hello (non-Azure query)</li>
            </ul>
        </div>
        
        <script>
        async function sendMessage() {
            const input = document.getElementById('message-input');
            const chatBox = document.getElementById('chat-box');
            const message = input.value.trim();
            
            if (!message) return;
            
            // Add user message
            chatBox.innerHTML += '<div class="message user-message"><strong>You:</strong> ' + message + '</div>';
            
            // Clear input
            input.value = '';
            
            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: message })
                });
                
                const result = await response.json();
                
                if (result.success) {
                    const messageClass = result.source === 'azure_mcp' ? 'azure-message' : 'regular-message';
                    const source = result.source === 'azure_mcp' ? 'Azure MCP' : 'Regular';
                    chatBox.innerHTML += '<div class="message ' + messageClass + '"><strong>' + source + ':</strong> ' + result.response.replace(/\\n/g, '<br>') + '</div>';
                } else {
                    chatBox.innerHTML += '<div class="message regular-message"><strong>Error:</strong> ' + result.message + '</div>';
                }
            } catch (error) {
                chatBox.innerHTML += '<div class="message regular-message"><strong>Error:</strong> ' + error.message + '</div>';
            }
            
            // Scroll to bottom
            chatBox.scrollTop = chatBox.scrollHeight;
        }
        
        // Allow Enter key to send message
        document.getElementById('message-input').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
        </script>
    </body>
    </html>
    '''

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages with Azure MCP integration"""
    try:
        data = request.get_json()
        message = data.get('message', '').strip()
        
        logger.info(f"Chat request received: '{message}'")
        
        if not message:
            return jsonify({
                'success': False,
                'message': 'Message is required'
            })
        
        # Check if this is an Azure MCP query
        azure_tool = is_azure_query(message)
        
        if azure_tool:
            logger.info(f"Detected Azure MCP query - using tool: {azure_tool}")
            try:
                # Process Azure MCP query in event loop
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                azure_response = loop.run_until_complete(process_azure_mcp_query(azure_tool))
                loop.close()
                
                return jsonify({
                    'success': True,
                    'response': azure_response,
                    'source': 'azure_mcp'
                })
            except Exception as e:
                logger.error(f"Azure MCP query failed: {e}")
                return jsonify({
                    'success': False,
                    'message': f'Azure MCP error: {str(e)}'
                })
        else:
            # For non-Azure queries, return a simple response
            return jsonify({
                'success': True,
                'response': f"This is a regular response to: '{message}'. For Azure queries, try asking about resource groups, storage accounts, or cognitive services.",
                'source': 'regular'
            })
            
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        return jsonify({
            'success': False,
            'message': f'Chat error: {str(e)}'
        })

if __name__ == '__main__':
    app.run(debug=True, port=5001)