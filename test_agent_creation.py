import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import get_ai_client
import logging

# Set up logging to see what's happening
logging.basicConfig(level=logging.INFO)

# Test data matching your new config
project_endpoint = "https://my-ai-foundry-rkj.services.ai.azure.com/api/projects/firstProject"
model_deployment = "gpt-4o"
system_prompt = "You are a helpful AI assistant. Provide clear, accurate, and concise responses to user questions. Be friendly, professional, and focus on being genuinely helpful."
agent_name = "gpt-4o"

print("Testing agent creation with corrected flow...")
print(f"Project endpoint: {project_endpoint}")
print(f"Model deployment: {model_deployment}")
print(f"Agent name: {agent_name}")

try:
    # Get AI client and configure it (like the fixed save_config route)
    ai_client = get_ai_client()
    ai_client.project_endpoint = project_endpoint
    ai_client.model_deployment_name = model_deployment
    
    print(f"AI client configured:")
    print(f"  - project_endpoint: {ai_client.project_endpoint}")
    print(f"  - model_deployment_name: {ai_client.model_deployment_name}")
    
    # Test connection first
    success, message = ai_client.test_connection(project_endpoint, model_deployment)
    print(f"Connection test: {success} - {message}")
    
    if success:
        # Try to create agent
        print("Creating agent...")
        agent, error = ai_client.create_agent(system_prompt, agent_name)
        
        if agent:
            print(f"✅ SUCCESS: Agent created with ID: {agent.id}")
            print(f"   Agent name: {agent.name}")
        else:
            print(f"❌ FAILED: Agent creation failed: {error}")
    else:
        print(f"❌ Connection failed, skipping agent creation")
        
except Exception as e:
    print(f"❌ ERROR: {e}")
    import traceback
    traceback.print_exc()