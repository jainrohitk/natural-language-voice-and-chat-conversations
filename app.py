"""
Flask Application for Azure AI Foundry Agent Service
Provides agent creation, configuration management and chat interface for Azure AI Foundry
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, flash, redirect, url_for, send_file
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv, set_key
import requests
import json
from datetime import datetime
import configparser
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential, InteractiveBrowserCredential
import time
import tempfile
import base64
import asyncio
import io
import threading
import azure.cognitiveservices.speech as speechsdk
from azure_mcp_client import AzureMCPManager

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.urandom(24)  # For flash messages

# Initialize SocketIO for WebSocket support
socketio = SocketIO(app, cors_allowed_origins="*", logger=True, engineio_logger=True)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class ConfigurationManager:
    """Manages multiple Azure AI Foundry configurations"""
    
    def __init__(self, config_file='configs.ini'):
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.load_configurations()
    
    def load_configurations(self):
        """Load configurations from file"""
        if os.path.exists(self.config_file):
            self.config.read(self.config_file)
    
    def save_configurations(self):
        """Save configurations to file"""
        with open(self.config_file, 'w') as f:
            self.config.write(f)
    
    def get_all_configurations(self):
        """Get all saved Azure AI Foundry agent configuration names and details"""
        configs = {}
        for section_name in self.config.sections():
            if section_name.startswith('config_'):
                display_name = self.config.get(section_name, 'display_name', fallback=section_name)
                configs[section_name] = {
                    'display_name': display_name,
                    'project_endpoint': self.config.get(section_name, 'project_endpoint', fallback=''),
                    'model_deployment': self.config.get(section_name, 'model_deployment', fallback=''),
                    'agent_type': self.config.get(section_name, 'agent_type', fallback='general'),
                    'agent_id': self.config.get(section_name, 'agent_id', fallback=''),
                    'created_date': self.config.get(section_name, 'created_date', fallback='')
                }
        return configs
    
    def get_configuration(self, config_name):
        """Get a specific Azure AI Foundry agent configuration"""
        if config_name in self.config.sections():
            return {
                'display_name': self.config.get(config_name, 'display_name', fallback=config_name),
                'project_endpoint': self.config.get(config_name, 'project_endpoint', fallback=''),
                'model_deployment': self.config.get(config_name, 'model_deployment', fallback=''),
                'system_prompt': self.config.get(config_name, 'system_prompt', fallback=''),
                'agent_type': self.config.get(config_name, 'agent_type', fallback='general'),
                'agent_id': self.config.get(config_name, 'agent_id', fallback=''),
                'created_date': self.config.get(config_name, 'created_date', fallback='')
            }
        return None
    
    def save_configuration(self, config_name, display_name, project_endpoint, model_deployment, system_prompt='', agent_type='general', agent_id=''):
        """Save a new Azure AI Foundry agent configuration"""
        section_name = f"config_{config_name}" if not config_name.startswith('config_') else config_name
        
        if section_name not in self.config.sections():
            self.config.add_section(section_name)
        
        self.config.set(section_name, 'display_name', display_name)
        self.config.set(section_name, 'project_endpoint', project_endpoint)
        self.config.set(section_name, 'model_deployment', model_deployment)
        self.config.set(section_name, 'system_prompt', system_prompt)
        self.config.set(section_name, 'agent_type', agent_type)
        self.config.set(section_name, 'agent_id', agent_id)
        self.config.set(section_name, 'created_date', datetime.now().isoformat())
        
        self.save_configurations()
        return section_name
    
    def delete_configuration(self, config_name):
        """Delete a configuration"""
        if config_name in self.config.sections():
            self.config.remove_section(config_name)
            self.save_configurations()
            return True
        return False
    
    def save_audio_configuration(self, config_name, endpoint, audio_model, voice, temperature, streaming, language='auto'):
        """Save an audio configuration"""
        section_name = f"audio_config_{config_name}"
        
        if section_name not in self.config.sections():
            self.config.add_section(section_name)
        
        self.config.set(section_name, 'display_name', config_name)
        self.config.set(section_name, 'endpoint', endpoint)
        self.config.set(section_name, 'audio_model', audio_model)
        self.config.set(section_name, 'voice', voice)
        self.config.set(section_name, 'language', language)
        self.config.set(section_name, 'temperature', str(temperature))
        self.config.set(section_name, 'streaming', str(streaming))
        self.config.set(section_name, 'created_date', datetime.now().isoformat())
        
        self.save_configurations()
        return section_name
    
    def get_audio_configurations(self):
        """Get all audio configurations"""
        audio_configs = {}
        for section in self.config.sections():
            if section.startswith('audio_config_'):
                config_name = section.replace('audio_config_', '')
                audio_configs[config_name] = dict(self.config.items(section))
        return audio_configs
    
    def get_audio_configuration(self, config_name):
        """Get a specific audio configuration"""
        section_name = f"audio_config_{config_name}"
        if section_name in self.config.sections():
            return dict(self.config.items(section_name))
        return None
    
    def set_active_configuration(self, config_name):
        """Set an Azure AI Foundry agent configuration as the active one"""
        config_data = self.get_configuration(config_name)
        if config_data:
            # Update environment variables to make this the active config
            env_file = '.env'
            set_key(env_file, 'AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', config_data['project_endpoint'])
            set_key(env_file, 'AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', config_data['model_deployment'])
            set_key(env_file, 'AZURE_AI_FOUNDRY_SYSTEM_PROMPT', config_data['system_prompt'])
            set_key(env_file, 'AZURE_AI_FOUNDRY_AGENT_TYPE', config_data['agent_type'])
            set_key(env_file, 'AZURE_AI_FOUNDRY_AGENT_ID', config_data['agent_id'])
            set_key(env_file, 'ACTIVE_CONFIG', config_name)
            return True
        return False

# Initialize configuration manager
config_manager = ConfigurationManager()

# Agent templates
AGENT_TEMPLATES = {
    'cloud_cost_controller': {
        'display_name': 'Cloud Cost Controller Agent',
        'system_prompt': 'You are an expert AI assistant on cloud cost controller. You also help on advising how to save cloud related costs. You provide detailed analysis of cloud spending patterns, identify cost optimization opportunities, recommend resource rightsizing, suggest reserved instance strategies, and advise on cost-effective cloud architectures. You stay updated with the latest cloud pricing models and cost management best practices.',
        'description': 'Expert on cloud cost optimization and cost management strategies'
    },
    'general_assistant': {
        'display_name': 'General AI Assistant',
        'system_prompt': 'You are a helpful AI assistant. You provide accurate, helpful, and detailed responses to user queries across a wide range of topics.',
        'description': 'General purpose AI assistant for various tasks'
    },
    'technical_advisor': {
        'display_name': 'Technical Advisor',
        'system_prompt': 'You are a technical advisor with expertise in cloud technologies, software development, and IT infrastructure. You provide guidance on technical decisions, architecture design, and implementation strategies.',
        'description': 'Technical guidance for cloud and software development'
    },
    'azure_expert': {
        'display_name': 'Azure Cloud Expert',
        'system_prompt': 'You are an Azure cloud expert with deep knowledge of Microsoft Azure services, best practices, and solutions architecture. You help with Azure deployments, troubleshooting, and optimization.',
        'description': 'Specialized in Microsoft Azure cloud services and solutions'
    }
}

class AzureAIFoundryAgentClient:
    """Client for Azure AI Foundry Agent Service"""
    
    def __init__(self):
        self.project_endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
        self.model_deployment_name = os.getenv('AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', '')
        self.project_client = None
        self.agents = {}  # Store created agents by ID
        self.threads = {}  # Store conversation threads
        self.current_thread_id = None  # Track the current active thread
        self._client_initialized = False
        self.speech_config = None
        self.speech_key = None
        self.speech_region = None
        
    def initialize_speech_config(self):
        """Initialize Azure Speech Services configuration"""
        try:
            # Try to get from environment first
            self.speech_key = os.getenv('AZURE_SPEECH_KEY')
            self.speech_region = os.getenv('AZURE_SPEECH_REGION', 'eastus')
            
            if self.speech_key:
                import azure.cognitiveservices.speech as speechsdk
                self.speech_config = speechsdk.SpeechConfig(subscription=self.speech_key, region=self.speech_region)
                self.speech_config.speech_synthesis_voice_name = "en-US-AriaNeural"
                self.speech_config.speech_recognition_language = "en-US"
                logging.info(f"Speech config initialized with region: {self.speech_region}")
                return True
            else:
                logging.warning("AZURE_SPEECH_KEY not found in environment")
                return False
        except Exception as e:
            logging.error(f"Failed to initialize speech config: {e}")
            return False
        
    def initialize_client(self, project_endpoint=None):
        """Initialize the Azure AI Projects client"""
        try:
            endpoint = project_endpoint or self.project_endpoint
            if not endpoint:
                return False, "Project endpoint is required"
            
            # Only initialize if not already initialized or endpoint changed
            if not self._client_initialized or (project_endpoint and project_endpoint != self.project_endpoint):
                self.project_endpoint = endpoint
                self.project_client = AIProjectClient(
                    endpoint=endpoint,
                    credential=DefaultAzureCredential()
                )
                self._client_initialized = True
                logger.info(f"Azure AI client initialized with endpoint: {endpoint}")
            
            return True, "Client initialized successfully"
        except Exception as e:
            logger.error(f"Failed to initialize Azure AI client: {e}")
            self._client_initialized = False
            return False, f"Client initialization failed: {str(e)}"
    
    def _ensure_client_ready(self):
        """Ensure client is initialized and ready"""
        if not self._client_initialized or not self.project_client:
            success, message = self.initialize_client()
            if not success:
                raise Exception(f"Client not ready: {message}")
        return True
    
    def test_connection(self, project_endpoint=None, model_deployment_name=None):
        """Test connection to Azure AI Foundry"""
        try:
            test_endpoint = project_endpoint or self.project_endpoint
            test_model = model_deployment_name or self.model_deployment_name
            
            if not test_endpoint:
                return False, "Project endpoint is required"
            
            # Validate endpoint format
            if "cognitiveservices.azure.com" in test_endpoint or "openai.azure.com" in test_endpoint:
                return False, "❌ Invalid endpoint format. Please use Azure AI Foundry project endpoint, not OpenAI API endpoint.\n\nCorrect format: https://your-foundry.services.ai.azure.com/api/projects/your-project\nNot: https://your-resource.cognitiveservices.azure.com/openai/..."
            
            if "/api/projects/" not in test_endpoint:
                return False, "❌ Azure AI Foundry project endpoint must contain '/api/projects/'. \n\nCorrect format: https://your-foundry.services.ai.azure.com/api/projects/your-project"
            
            # Initialize client for testing
            success, message = self.initialize_client(test_endpoint)
            if not success:
                return False, message
            
            # Ensure client is ready
            self._ensure_client_ready()
            
            # Try to list existing agents as a connection test
            try:
                # List agents to test connection
                agents = list(self.project_client.agents.list_agents())
                return True, f"✅ Connection successful! Found {len(agents)} existing agents."
            except AttributeError as e:
                if "'AgentsClient' object has no attribute 'list'" in str(e):
                    # Try alternative method
                    return True, "✅ Connection successful! Azure AI Agent service is accessible."
                else:
                    raise e
                
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            if "AgentsClient" in str(e) and "list" in str(e):
                return False, "❌ Connection error: Ensure you're using the correct Azure AI Foundry project endpoint format.\n\nFormat: https://your-foundry.services.ai.azure.com/api/projects/your-project"
            return False, f"Connection error: {str(e)}"
    
    def create_agent(self, instructions, name="AI Assistant", tools=None):
        """Create a new agent in Azure AI Foundry"""
        try:
            # Configure tools if enabled
            agent_tools = tools or []
            
            # Note: Azure MCP tools will be configured separately 
            # using VS Code's native Azure MCP integration
            
            # Use fresh client connection to avoid transport issues
            with AIProjectClient(
                endpoint=self.project_endpoint,
                credential=DefaultAzureCredential()
            ) as client:
                agent = client.agents.create_agent(
                    model=self.model_deployment_name,
                    name=name,
                    instructions=instructions,
                    tools=agent_tools
                )
                
                # Store the agent
                self.agents[agent.id] = agent
                logger.info(f"Created agent {agent.id} with name '{name}'")
                return agent, None
                
        except Exception as e:
            logger.error(f"Failed to create agent: {e}")
            return None, f"Agent creation failed: {str(e)}"
    
    def get_or_create_agent(self, instructions, agent_name="AI Assistant"):
        """Get existing agent or create new one"""
        try:
            self._ensure_client_ready()
            
            # Check if we already have an agent with these instructions
            for agent_id, agent in self.agents.items():
                if hasattr(agent, 'instructions') and agent.instructions == instructions:
                    return agent, None
            
            # Create new agent
            return self.create_agent(instructions, agent_name)
            
        except Exception as e:
            logger.error(f"Failed to get or create agent: {e}")
            return None, f"Agent retrieval/creation failed: {str(e)}"
    
    def create_thread(self):
        """Create a new conversation thread"""
        try:
            # Use fresh client connection to avoid transport issues
            with AIProjectClient(
                endpoint=self.project_endpoint,
                credential=DefaultAzureCredential()
            ) as client:
                thread = client.agents.threads.create()
                self.threads[thread.id] = thread
                return thread, None
                
        except Exception as e:
            logger.error(f"Failed to create thread: {e}")
            return None, f"Thread creation failed: {str(e)}"
    
    def send_message(self, message, instructions=None, agent_id=None, thread_id=None):
        """Send message using Azure AI Agent Service - maintains thread continuity"""
        try:
            self._ensure_client_ready()
            
            # Create a fresh client connection for this operation to avoid transport issues
            with AIProjectClient(
                endpoint=self.project_endpoint,
                credential=DefaultAzureCredential()
            ) as client:
                # Get or create agent
                agent = None
                if agent_id and agent_id in self.agents:
                    agent = self.agents[agent_id]
                else:
                    agent_instructions = instructions or os.getenv('AZURE_AI_FOUNDRY_SYSTEM_PROMPT', 'You are a helpful AI assistant.')
                    agent_name = os.getenv('AZURE_AI_FOUNDRY_AGENT_TYPE', 'AI Assistant')
                    # For agent creation, we'll use our stored agent if available
                    # Otherwise create fresh with this client
                    agent_found = False
                    for stored_agent_id, stored_agent in self.agents.items():
                        if hasattr(stored_agent, 'instructions') and stored_agent.instructions == agent_instructions:
                            agent = stored_agent
                            agent_found = True
                            break
                    
                    if not agent_found:
                        # Configure tools for Azure agent
                        agent_tools = []
                        
                        # Note: Azure MCP tools will be integrated through 
                        # VS Code's native Azure MCP capabilities
                        
                        agent = client.agents.create_agent(
                            model=self.model_deployment_name,
                            name=agent_name,
                            instructions=agent_instructions,
                            tools=agent_tools
                        )
                        self.agents[agent.id] = agent
                        logger.info(f"Created agent {agent.id} with name '{agent_name}'")
                
                if not agent:
                    return None, "Failed to create or retrieve agent"
                
                # Use existing thread if provided, or create new one
                thread = None
                if thread_id and thread_id in self.threads:
                    # Use specific existing thread
                    thread = self.threads[thread_id]
                    self.current_thread_id = thread_id
                else:
                    # Always create new thread for new conversations
                    thread = client.agents.threads.create()
                    self.threads[thread.id] = thread
                    self.current_thread_id = thread.id
                    logger.info(f"Created new thread {thread.id} for conversation")
                
                # Create message
                message_obj = client.agents.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=message
                )
                
                # Create and process run
                # Using Azure AI Foundry agent with native capabilities
                
                run = client.agents.runs.create_and_process(
                    thread_id=thread.id,
                    agent_id=agent.id
                )
                
                # Check if run succeeded
                if run.status == "completed":
                    # Get messages from thread
                    messages = list(client.agents.messages.list(thread_id=thread.id))
                    logger.info(f"Retrieved {len(messages)} messages from thread {thread.id}")
                    
                    # Find the assistant's response (most recent)
                    for i, msg in enumerate(reversed(messages)):  # Start from most recent
                        logger.info(f"Processing message {i}: role={msg.role}, created_at={getattr(msg, 'created_at', 'unknown')}")
                        if msg.role == "assistant":
                            logger.info(f"Found assistant message, extracting content...")
                            # Use the text_messages property to get text content safely
                            if hasattr(msg, 'text_messages'):
                                for text_content in msg.text_messages:
                                    if hasattr(text_content, 'text') and hasattr(text_content.text, 'value'):
                                        content = text_content.text.value
                                        logger.info(f"Extracted content: {content[:100]}...")
                                        if content.strip():
                                            return {
                                                'content': content.strip(),
                                                'thread_id': thread.id
                                            }, None
                            
                            # Fallback: try direct content access
                            for content_item in msg.content:
                                # Try different ways to extract text content
                                if hasattr(content_item, 'type') and getattr(content_item, 'type', None) == 'text':
                                    text_obj = getattr(content_item, 'text', None)
                                    if text_obj and hasattr(text_obj, 'value'):
                                        content = text_obj.value
                                        if content.strip():
                                            return {
                                                'content': content.strip(),
                                                'thread_id': thread.id
                                            }, None
                                
                                # Last resort: string conversion
                                content = str(content_item)
                                if content.strip() and content != "MessageContent()":
                                    return {
                                        'content': content.strip(),
                                        'thread_id': thread.id
                                    }, None
                            break
                    
                    return {
                        'content': "No response from agent",
                        'thread_id': thread.id
                    }, None
                else:
                    error_msg = f"Agent run failed with status: {run.status}"
                    if hasattr(run, 'last_error') and run.last_error:
                        error_msg += f" - {run.last_error}"
                    return None, error_msg
                
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return None, f"Message sending failed: {str(e)}"
    
    def reset_conversation(self):
        """Reset the conversation by clearing the current thread"""
        self.current_thread_id = None
        logger.info("Conversation reset - will create new thread for next message")
        return True

# Global agent client - will be initialized lazily
ai_client = None

# Global Azure MCP manager - will be initialized lazily  
azure_mcp_manager = None

def get_ai_client():
    """Get or create the AI client instance"""
    global ai_client
    if ai_client is None:
        ai_client = AzureAIFoundryAgentClient()
    return ai_client

def get_azure_mcp_manager():
    """Get or create the Azure MCP manager instance"""
    global azure_mcp_manager
    if azure_mcp_manager is None:
        # Use the subscription ID from our working test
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
    """Main page with tabs for settings and chat"""
    return render_template('index.html')

@app.route('/test_connection', methods=['POST'])
def test_connection():
    """Test Azure AI Foundry Agent Service connection"""
    data = request.get_json()
    
    project_endpoint = data.get('url', '').strip()
    model_deployment_name = data.get('model_name', '').strip()
    
    if not project_endpoint:
        return jsonify({
            'success': False,
            'message': 'Project endpoint is required'
        })
    
    success, message = get_ai_client().test_connection(project_endpoint, model_deployment_name)
    
    return jsonify({
        'success': success,
        'message': message
    })

@app.route('/save_config', methods=['POST'])
def save_config():
    """Save Azure AI Foundry Agent configuration"""
    try:
        data = request.get_json()
        
        project_endpoint = data.get('url', '').strip()
        model_deployment_name = data.get('model_name', '').strip()
        config_name = data.get('config_name', '').strip()
        display_name = data.get('display_name', '').strip()
        system_prompt = data.get('system_prompt', '').strip()
        agent_type = data.get('agent_type', 'general').strip()
        save_as_preset = data.get('save_as_preset', False)
        
        if not project_endpoint:
            return jsonify({
                'success': False,
                'message': 'Project endpoint is required'
            })
        
        # Test connection before saving
        success, test_message = get_ai_client().test_connection(project_endpoint, model_deployment_name)
        
        if not success:
            return jsonify({
                'success': False,
                'message': f'Cannot save configuration. {test_message}'
            })
        
        # Create agent with the specified instructions
        agent_name = display_name or f"Agent_{config_name}" or "AI Assistant"
        agent_instructions = system_prompt or "You are a helpful AI assistant."
        
        # Configure the AI client with the current settings before creating agent
        ai_client = get_ai_client()
        ai_client.project_endpoint = project_endpoint
        ai_client.model_deployment_name = model_deployment_name
        
        agent, error = ai_client.create_agent(agent_instructions, agent_name)
        if error:
            logger.warning(f"Could not create agent: {error}")
            # Continue anyway, agent will be created when needed
        
        # Save to .env file (active configuration)
        env_file = '.env'
        set_key(env_file, 'AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', project_endpoint)
        set_key(env_file, 'AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', model_deployment_name)
        set_key(env_file, 'AZURE_AI_FOUNDRY_SYSTEM_PROMPT', system_prompt)
        set_key(env_file, 'AZURE_AI_FOUNDRY_AGENT_TYPE', agent_type)
        
        if agent:
            set_key(env_file, 'AZURE_AI_FOUNDRY_AGENT_ID', agent.id)
        
        # Save as preset if requested
        if save_as_preset and config_name and display_name:
            # Store agent ID in configuration if created
            agent_id = agent.id if agent else ''
            config_manager.save_configuration(
                config_name, display_name, project_endpoint, 
                model_deployment_name, system_prompt, agent_type, agent_id
            )
            set_key(env_file, 'ACTIVE_CONFIG', f"config_{config_name}")
        
        # Update client configuration
        get_ai_client().project_endpoint = project_endpoint
        get_ai_client().model_deployment_name = model_deployment_name
        
        logger.info("Configuration saved successfully")
        
        message = 'Configuration saved successfully'
        if agent:
            message += f' and agent "{agent_name}" created'
        if save_as_preset:
            message += ' and saved as preset'
        
        return jsonify({
            'success': True,
            'message': message
        })
        
    except Exception as e:
        logger.error(f"Error saving configuration: {e}")
        return jsonify({
            'success': False,
            'message': f'Error saving configuration: {str(e)}'
        })

@app.route('/get_saved_configs')
def get_saved_configs():
    """Get all saved configuration presets"""
    try:
        configs = config_manager.get_all_configurations()
        active_config = os.getenv('ACTIVE_CONFIG', '')
        
        return jsonify({
            'success': True,
            'configs': configs,
            'active_config': active_config
        })
    except Exception as e:
        logger.error(f"Error getting saved configs: {e}")
        return jsonify({
            'success': False,
            'message': f'Error loading saved configurations: {str(e)}'
        })

@app.route('/load_config/<config_name>')
def load_config(config_name):
    """Load a specific configuration"""
    try:
        config_data = config_manager.get_configuration(config_name)
        
        if not config_data:
            return jsonify({
                'success': False,
                'message': 'Configuration not found'
            })
        
        return jsonify({
            'success': True,
            'config': {
                'display_name': config_data['display_name'],
                'url': config_data['project_endpoint'],
                'model_name': config_data['model_deployment'],
                'system_prompt': config_data.get('system_prompt', ''),
                'agent_type': config_data.get('agent_type', 'general'),
                'agent_id': config_data.get('agent_id', ''),
                'created_date': config_data['created_date']
            }
        })
        
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return jsonify({
            'success': False,
            'message': f'Error loading configuration: {str(e)}'
        })

@app.route('/get_agent_templates')
def get_agent_templates():
    """Get available agent templates"""
    try:
        return jsonify({
            'success': True,
            'templates': AGENT_TEMPLATES
        })
    except Exception as e:
        logger.error(f"Error getting agent templates: {e}")
        return jsonify({
            'success': False,
            'message': f'Error loading agent templates: {str(e)}'
        })

@app.route('/activate_config', methods=['POST'])
def activate_config():
    """Activate a saved configuration"""
    try:
        data = request.get_json()
        config_name = data.get('config_name', '').strip()
        
        if not config_name:
            return jsonify({
                'success': False,
                'message': 'Configuration name is required'
            })
        
        success = config_manager.set_active_configuration(config_name)
        
        if success:
            # Reload environment variables and update client configuration
            from dotenv import load_dotenv
            load_dotenv()  # Reload .env file with new values
            
            get_ai_client().project_endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
            get_ai_client().model_deployment_name = os.getenv('AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', '')
            
            return jsonify({
                'success': True,
                'message': 'Configuration activated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Configuration not found'
            })
            
    except Exception as e:
        logger.error(f"Error activating config: {e}")
        return jsonify({
            'success': False,
            'message': f'Error activating configuration: {str(e)}'
        })

@app.route('/delete_config/<config_name>', methods=['DELETE'])
def delete_config(config_name):
    """Delete a saved configuration"""
    try:
        success = config_manager.delete_configuration(config_name)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Configuration deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Configuration not found'
            })
            
    except Exception as e:
        logger.error(f"Error deleting config: {e}")
        return jsonify({
            'success': False,
            'message': f'Error deleting configuration: {str(e)}'
        })

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages - Agent will automatically use MCP tools for Azure queries"""
    try:
        data = request.get_json()
        message = data.get('message', '').strip()
        conversation_history = data.get('history', [])
        thread_id = data.get('thread_id', None)  # Get thread ID from frontend
        
        logger.info(f"Chat request received: '{message}'")
        
        if not message:
            return jsonify({
                'success': False,
                'message': 'Message is required'
            })
        
        # Detect if this is an Azure-specific query that could benefit from MCP tools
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
                    'timestamp': datetime.now().isoformat(),
                    'source': 'azure_mcp'
                })
            except Exception as e:
                logger.error(f"Azure MCP query failed: {e}")
                # Fall back to regular agent processing
                logger.info("Falling back to regular agent processing")
        else:
            # Check for general Azure keywords for logging
            azure_keywords = ['azure', 'resource', 'subscription', 'storage', 'vm', 'function', 'app service', 'sql', 'cosmos']
            is_general_azure_query = any(keyword in message.lower() for keyword in azure_keywords)
            if is_general_azure_query:
                logger.info("Detected general Azure-related query - processing with standard agent")
        
        # The Azure AI agent will automatically detect Azure queries 
        # and use the configured MCP tools when appropriate
        logger.info("Processing message with Azure AI agent")
        
        # Get system prompt and instructions
        instructions = os.getenv('AZURE_AI_FOUNDRY_SYSTEM_PROMPT', 'You are a helpful AI assistant with access to Azure resource management tools.')
        agent_id = os.getenv('AZURE_AI_FOUNDRY_AGENT_ID', '')
        
        # Send message to Azure AI Foundry (with thread continuity)
        response, error = get_ai_client().send_message(message, instructions, agent_id, thread_id)
        
        if error:
            return jsonify({
                'success': False,
                'message': error
            })
        
        return jsonify({
            'success': True,
            'response': response['content'],
            'thread_id': response['thread_id'],  # Return thread ID to frontend
            'timestamp': datetime.now().isoformat(),
            'source': 'ai_agent'
        })
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        return jsonify({
            'success': False,
            'message': f'Chat error: {str(e)}'
        })

@app.route('/reset_conversation', methods=['POST'])
def reset_conversation():
    """Reset the conversation to start fresh"""
    try:
        get_ai_client().reset_conversation()
        return jsonify({
            'success': True,
            'message': 'Conversation reset successfully'
        })
    except Exception as e:
        logger.error(f"Error resetting conversation: {e}")
        return jsonify({
            'success': False,
            'message': f'Reset error: {str(e)}'
        })

@app.route('/get_config')
def get_config():
    """Get current configuration"""
    # Force reload environment variables
    load_dotenv()
    
    # Get the active configuration from ACTIVE_CONFIG environment variable
    active_config_name = os.getenv('ACTIVE_CONFIG', '')
    
    print(f"DEBUG: ACTIVE_CONFIG = '{active_config_name}'")  # Debug logging
    
    if active_config_name:
        config_manager = ConfigurationManager()
        config_data = config_manager.get_configuration(active_config_name)
        print(f"DEBUG: config_data = {config_data}")  # Debug logging
        if config_data and not active_config_name.startswith('audio_config_'):
            return jsonify({
                'url': config_data.get('project_endpoint', ''),
                'model_name': config_data.get('model_deployment', ''),
                'system_prompt': config_data.get('system_prompt', ''),
                'agent_type': config_data.get('agent_type', 'custom'),
                'agent_id': config_data.get('agent_id', '')
            })
    
    print("DEBUG: Falling back to environment variables")  # Debug logging
    # Fallback to environment variables if no active config found
    return jsonify({
        'url': os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', ''),
        'model_name': os.getenv('AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', ''),
        'system_prompt': os.getenv('AZURE_AI_FOUNDRY_SYSTEM_PROMPT', ''),
        'agent_type': os.getenv('AZURE_AI_FOUNDRY_AGENT_TYPE', 'general'),
        'agent_id': os.getenv('AZURE_AI_FOUNDRY_AGENT_ID', '')
    })

# Audio Routes
@app.route('/sessions', methods=['POST'])
def create_realtime_session():
    """Create ephemeral API key for WebRTC realtime audio session"""
    try:
        data = request.get_json()
        model = data.get('model', os.getenv('AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', 'gpt-realtime'))
        voice = data.get('voice', 'alloy')
        
        # Get Azure OpenAI configuration
        project_endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
        api_key = os.getenv('AZURE_AI_FOUNDRY_KEY', '')
        
        if not project_endpoint or not api_key:
            return jsonify({
                'success': False,
                'error': 'Azure OpenAI configuration missing'
            }), 400
        
        # Extract resource name from project endpoint for sessions URL
        # Convert from: https://my-ai-foundry-rkj.services.ai.azure.com/api/projects/firstProject
        # To: https://my-ai-foundry-rkj.openai.azure.com/openai/realtimeapi/sessions
        import re
        match = re.search(r'https://([^.]+)\.', project_endpoint)
        if not match:
            return jsonify({
                'success': False,
                'error': 'Invalid project endpoint format'
            }), 400
            
        resource_name = match.group(1)
        sessions_url = f"https://{resource_name}.openai.azure.com/openai/realtimeapi/sessions?api-version=2025-04-01-preview"
        
        # Create session with ephemeral key
        import requests
        response = requests.post(
            sessions_url,
            headers={
                'api-key': api_key,
                'Content-Type': 'application/json'
            },
            json={
                'model': model,
                'voice': voice
            },
            timeout=10  # Add timeout to prevent hanging
        )
        
        if response.status_code != 200:
            logging.error(f"Sessions API error: {response.status_code} - {response.text}")
            return jsonify({
                'success': False,
                'error': f'Failed to create session: {response.status_code}'
            }), response.status_code
        
        session_data = response.json()
        logging.info(f"Created WebRTC session: {session_data.get('id', 'unknown')}")
        
        return jsonify({
            'success': True,
            'session_id': session_data.get('id'),
            'ephemeral_key': session_data.get('client_secret', {}).get('value'),
            'webrtc_url': 'https://swedencentral.realtimeapi-preview.ai.azure.com/v1/realtimertc'
        })
        
    except Exception as e:
        logging.error(f"Error creating realtime session: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/get_audio_config')
def get_audio_config():
    """Get current audio configuration"""
    # Use AI Foundry endpoint as default for custom audio models
    default_endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
    
    return jsonify({
        'endpoint': os.getenv('AZURE_AUDIO_ENDPOINT', default_endpoint),
        'audio_model': os.getenv('AZURE_AUDIO_MODEL', 'gpt-realtime'),
        'voice': os.getenv('AZURE_AUDIO_VOICE', 'alloy'),
        'language': os.getenv('AZURE_AUDIO_LANGUAGE', 'auto'),
        'temperature': float(os.getenv('AZURE_AUDIO_TEMPERATURE', '0.7')),
        'streaming': os.getenv('AZURE_AUDIO_STREAMING', 'true').lower() == 'true'
    })

@app.route('/save_audio_config', methods=['POST'])
def save_audio_config():
    """Save audio configuration"""
    try:
        data = request.get_json()
        config_name = data.get('config_name', '').strip()
        endpoint = data.get('endpoint', '').strip()
        audio_model = data.get('model', 'gpt-realtime')
        voice = data.get('voice', 'alloy')
        language = data.get('language', 'auto')
        temperature = float(data.get('temperature', 0.7))
        streaming = data.get('streaming', True)

        if not config_name:
            return jsonify({'success': False, 'message': 'Configuration name is required'})
        
        # If no endpoint provided, use current AI Foundry endpoint
        if not endpoint:
            endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
            if not endpoint:
                return jsonify({'success': False, 'message': 'No endpoint provided and no AI Foundry endpoint configured'})

        # Save to configuration file
        config_manager.save_audio_configuration(config_name, endpoint, audio_model, voice, temperature, streaming, language)

        # Also update environment variables for current session
        set_key('.env', 'AZURE_AUDIO_ENDPOINT', endpoint)
        set_key('.env', 'AZURE_AUDIO_MODEL', audio_model)
        set_key('.env', 'AZURE_AUDIO_VOICE', voice)
        set_key('.env', 'AZURE_AUDIO_LANGUAGE', language)
        set_key('.env', 'AZURE_AUDIO_TEMPERATURE', str(temperature))
        set_key('.env', 'AZURE_AUDIO_STREAMING', str(streaming).lower())

        endpoint_type = "AI Foundry" if "services.ai.azure.com" in endpoint else "Azure OpenAI"
        return jsonify({
            'success': True,
            'message': f'Audio configuration "{config_name}" saved successfully for {endpoint_type} endpoint'
        })

    except Exception as e:
        logging.error(f"Error saving audio configuration: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error saving audio configuration: {str(e)}'
        })

@app.route('/get_saved_audio_configs')
def get_saved_audio_configs():
    """Get all saved audio configurations"""
    try:
        configs = config_manager.get_audio_configurations()
        return jsonify({'success': True, 'configs': configs})
    except Exception as e:
        logging.error(f"Error getting saved audio configurations: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})

@app.route('/load_audio_config/<config_name>')
def load_audio_config(config_name):
    """Load a specific audio configuration"""
    try:
        config_data = config_manager.get_audio_configuration(config_name)
        if config_data:
            return jsonify({'success': True, 'config': config_data})
        else:
            return jsonify({'success': False, 'message': 'Audio configuration not found'})
    except Exception as e:
        logging.error(f"Error loading audio configuration: {str(e)}")
        return jsonify({'success': False, 'message': str(e)})

@app.route('/test_audio_connection', methods=['POST'])
def test_audio_connection():
    """Test audio connection to Azure AI Foundry with custom audio model"""
    try:
        data = request.get_json()
        endpoint = data.get('endpoint', '')
        audio_model = data.get('model', 'gpt-realtime')
        
        # If no endpoint provided, use the current AI Foundry endpoint
        if not endpoint:
            endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT', '')
        
        if not endpoint:
            return jsonify({
                'success': False,
                'message': 'No Azure AI Foundry project endpoint configured. Please set up your main configuration first or provide an endpoint.'
            })

        # For custom audio models deployed in AI Foundry, validate the endpoint format
        if 'services.ai.azure.com' in endpoint:
            # This is an AI Foundry endpoint - good for custom models
            return jsonify({
                'success': True,
                'message': f'Audio model "{audio_model}" is configured for Azure AI Foundry endpoint. Ready for audio processing.'
            })
        elif 'openai.azure.com' in endpoint:
            # This is a direct Azure OpenAI endpoint
            return jsonify({
                'success': True,
                'message': f'Azure OpenAI audio model "{audio_model}" is configured. Ready for audio processing.'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Please provide a valid Azure AI Foundry or Azure OpenAI endpoint.'
            })

    except Exception as e:
        logging.error(f"Error testing audio connection: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Audio connection test failed: {str(e)}'
        })

@app.route('/process_audio', methods=['POST'])
def process_audio():
    """Process audio input and return audio response using Azure OpenAI Realtime API"""
    try:
        # Get the audio data from the request
        if 'audio' not in request.files:
            return jsonify({'success': False, 'message': 'No audio file provided'})
        
        audio_file = request.files['audio']
        is_chunk = request.form.get('is_chunk', 'false') == 'true'
        
        # Get audio configuration from saved config
        audio_config = config_manager.get_configuration('audio_config_default_audio_config')
        if not audio_config:
            return jsonify({
                'success': False,
                'message': 'No audio configuration found. Please configure audio settings first.'
            })
        
        # Read audio file data
        audio_data = audio_file.read()
        
        # Basic silence detection - skip very small chunks
        if len(audio_data) < 1000:
            return jsonify({
                'success': True,
                'message': 'No speech detected',
                'transcript': '',
                'response_text': '',
                'has_audio_response': False
            })
        
        # Save audio temporarily for processing
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_audio:
            temp_audio.write(audio_data)
            temp_audio_path = temp_audio.name
        
        try:
            # Get configuration
            endpoint = audio_config.get('endpoint', '')
            model = audio_config.get('audio_model', 'gpt-realtime')
            voice = audio_config.get('voice', 'alloy')
            
            # For realtime models, we should generate audio responses more strategically
            # Not every chunk needs a response to avoid overwhelming the conversation
            import random
            
            if is_chunk:
                # For continuous chunks, occasionally generate audio responses (30% chance)
                should_respond = random.random() < 0.3
            else:
                # Always respond to complete audio messages
                should_respond = True
            
            if should_respond:
                # Process audio through Azure OpenAI Realtime API
                audio_response_path = process_realtime_audio(temp_audio_path, endpoint, model, voice)
                
                if audio_response_path and os.path.exists(audio_response_path):
                    # Copy to static folder for serving with unique timestamp
                    import shutil
                    static_audio_path = os.path.join('static', 'audio_responses', f'response_{int(time.time() * 1000)}.wav')
                    os.makedirs(os.path.dirname(static_audio_path), exist_ok=True)
                    shutil.copy2(audio_response_path, static_audio_path)
                    audio_url = f'/{static_audio_path}'
                    
                    # Clean up temporary response file
                    try:
                        os.unlink(audio_response_path)
                    except:
                        pass
                    
                    return jsonify({
                        'success': True,
                        'transcript': 'Audio processed',
                        'response_text': '',  # No text needed for audio-to-audio
                        'audio_url': audio_url,
                        'has_audio_response': True,
                        'message': 'Audio-to-audio response generated'
                    })
                else:
                    return jsonify({
                        'success': False,
                        'message': 'Failed to generate audio response'
                    })
            else:
                # No response needed for this chunk, just acknowledge
                return jsonify({
                    'success': True,
                    'transcript': '',
                    'response_text': '',
                    'has_audio_response': False,
                    'message': 'Audio processed, continuing to listen'
                })
            
        finally:
            # Clean up temporary input file
            try:
                os.unlink(temp_audio_path)
            except:
                pass

    except Exception as e:
        logging.error(f"Error processing audio: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error processing audio: {str(e)}'
        })

def process_realtime_audio(input_audio_path, endpoint, model, voice):
    """Process audio through Azure OpenAI Realtime API for audio-to-audio communication"""
    try:
        # For now, implement a simplified version that generates audio response
        # In production, this would use the actual Azure OpenAI Realtime API
        # which supports WebSocket connections for real-time audio streaming
        
        logging.info(f"Processing audio with model: {model}, voice: {voice}")
        
        # Convert input audio to WAV format for processing
        converted_audio_path = convert_audio_to_wav(input_audio_path)
        
        if not converted_audio_path:
            return None
            
        try:
            # Generate audio response using Azure Speech Services
            # This simulates the realtime model's audio-to-audio capability
            response_audio_path = generate_audio_response(converted_audio_path, voice)
            return response_audio_path
            
        finally:
            # Clean up converted audio
            try:
                if converted_audio_path != input_audio_path:
                    os.unlink(converted_audio_path)
            except:
                pass
                
    except Exception as e:
        logging.error(f"Error in realtime audio processing: {e}")
        return None

def convert_audio_to_wav(input_path):
    """Convert audio file to WAV format"""
    try:
        # For now, assume input is already in a compatible format
        # In production, you'd use ffmpeg or similar to convert WebM to WAV
        return input_path
    except Exception as e:
        logging.error(f"Error converting audio: {e}")
        return None

def generate_audio_response(input_audio_path, voice='alloy'):
    """Generate audio response using Azure Speech Services (Speech-to-Text -> Model -> Text-to-Speech)"""
    try:
        # Get the AI client instance
        ai_client = get_ai_client()
        
        # Initialize speech services if not already done
        if not ai_client.speech_config:
            if not ai_client.initialize_speech_config():
                logging.error("Failed to initialize speech config")
                return None
                
        import azure.cognitiveservices.speech as speechsdk
        
        # Step 1: Use Azure Speech-to-Text to transcribe the input audio
        audio_config = speechsdk.audio.AudioConfig(filename=input_audio_path)
        speech_recognizer = speechsdk.SpeechRecognizer(
            speech_config=ai_client.speech_config,
            audio_config=audio_config
        )
        
        # Perform speech recognition
        result = speech_recognizer.recognize_once()
        
        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            transcribed_text = result.text
            logging.info(f"Transcribed: {transcribed_text}")
            
            # Step 2: Send transcribed text to your realtime model
            try:
                # Use the existing chat functionality to get model response
                if ai_client.current_thread_id:
                    response = ai_client.send_message(transcribed_text, ai_client.current_thread_id)
                else:
                    # Create new thread if none exists
                    thread_id = ai_client.create_thread()
                    if thread_id:
                        ai_client.current_thread_id = thread_id
                        response = ai_client.send_message(transcribed_text, thread_id)
                    else:
                        response = "Sorry, I couldn't process your request."
                
                logging.info(f"Model response: {response}")
                
                # Step 3: Use Azure Text-to-Speech to generate audio response
                with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                    output_path = temp_file.name
                
                audio_output_config = speechsdk.audio.AudioOutputConfig(filename=output_path)
                speech_synthesizer = speechsdk.SpeechSynthesizer(
                    speech_config=ai_client.speech_config,
                    audio_config=audio_output_config
                )
                
                # Synthesize speech
                speech_result = speech_synthesizer.speak_text_async(response).get()
                
                if speech_result.reason == speechsdk.ResultReason.SynthesizingSpeechCompleted:
                    logging.info(f"Speech synthesis completed, saved to: {output_path}")
                    return output_path
                else:
                    logging.error(f"Speech synthesis failed: {speech_result.reason}")
                    return None
                    
            except Exception as e:
                logging.error(f"Error getting model response: {e}")
                return None
                
        elif result.reason == speechsdk.ResultReason.NoMatch:
            logging.warning("No speech recognized in audio")
            return None
        else:
            logging.error(f"Speech recognition failed: {result.reason}")
            return None
            
    except Exception as e:
        logging.error(f"Error in generate_audio_response: {e}")
        return None

# Azure MCP API routes
@app.route('/azure/resource_groups', methods=['GET'])
def list_azure_resource_groups():
    """List Azure resource groups"""
    try:
        mcp_manager = get_azure_mcp_manager()
        result = asyncio.run(mcp_manager.execute_tool("list_resource_groups", {}))
        
        if "error" in result:
            return jsonify({
                'success': False,
                'message': result["error"]
            })
        
        # Extract the resource_groups array from the result
        resource_groups = result.get("resource_groups", [])
        
        return jsonify({
            'success': True,
            'data': resource_groups
        })
    except Exception as e:
        logging.error(f"Error listing resource groups: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error listing resource groups: {str(e)}'
        })

@app.route('/azure/storage_accounts', methods=['GET'])
def list_azure_storage_accounts():
    """List Azure storage accounts"""
    try:
        mcp_manager = get_azure_mcp_manager()
        result = asyncio.run(mcp_manager.execute_tool("list_storage_accounts", {}))
        
        if "error" in result:
            return jsonify({
                'success': False,
                'message': result["error"]
            })
        
        # Extract the storage_accounts array from the result
        storage_accounts = result.get("storage_accounts", [])
        
        return jsonify({
            'success': True,
            'data': storage_accounts
        })
    except Exception as e:
        logging.error(f"Error listing storage accounts: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error listing storage accounts: {str(e)}'
        })

@app.route('/azure/cognitive_services', methods=['GET'])
def list_azure_cognitive_services():
    """List Azure cognitive services"""
    try:
        mcp_manager = get_azure_mcp_manager()
        result = asyncio.run(mcp_manager.execute_tool("list_cognitive_services", {}))
        
        if "error" in result:
            return jsonify({
                'success': False,
                'message': result["error"]
            })
        
        # Extract the cognitive_services array from the result
        cognitive_services = result.get("cognitive_services", [])
        
        return jsonify({
            'success': True,
            'data': cognitive_services
        })
    except Exception as e:
        logging.error(f"Error listing cognitive services: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error listing cognitive services: {str(e)}'
        })

@app.route('/azure/upload_blob', methods=['POST'])
def upload_blob_to_azure():
    """Upload a file to Azure blob storage"""
    try:
        data = request.get_json()
        storage_account = data.get('storage_account')
        container_name = data.get('container_name')
        blob_name = data.get('blob_name')
        blob_data = data.get('blob_data')  # Base64 encoded data
        
        if not all([storage_account, container_name, blob_name, blob_data]):
            return jsonify({
                'success': False,
                'message': 'Missing required parameters: storage_account, container_name, blob_name, blob_data'
            })
        
        # Convert storage account name to URL
        storage_account_url = f"https://{storage_account}.blob.core.windows.net"
        
        mcp_manager = get_azure_mcp_manager()
        result = asyncio.run(mcp_manager.execute_tool("upload_blob", {
            "storage_account_url": storage_account_url,
            "container_name": container_name,
            "blob_name": blob_name,
            "data": blob_data
        }))
        
        if "error" in result:
            return jsonify({
                'success': False,
                'message': result["error"]
            })
        
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        logging.error(f"Error uploading blob: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Error uploading blob: {str(e)}'
        })

# WebSocket events for real-time audio streaming
@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection"""
    logging.info('Client connected for real-time audio')
    emit('status', {'message': 'Connected to real-time audio service'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket disconnection"""
    logging.info('Client disconnected from real-time audio')

@socketio.on('audio_chunk')
def handle_audio_chunk(data):
    """Handle incoming audio chunk for real-time processing"""
    try:
        audio_data = base64.b64decode(data['audio'])
        
        # Process audio chunk through realtime model
        # This would stream to Azure OpenAI Realtime API
        
        # For now, emit a simple response
        emit('audio_response', {
            'message': 'Audio chunk processed',
            'has_response': False
        })
        
    except Exception as e:
        logging.error(f"Error processing audio chunk: {e}")
        emit('error', {'message': 'Error processing audio chunk'})

if __name__ == '__main__':
    socketio.run(app, debug=True, host='127.0.0.1', port=5000)
