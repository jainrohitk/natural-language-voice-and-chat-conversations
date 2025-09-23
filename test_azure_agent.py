#!/usr/bin/env python3
"""
Test Azure AI Foundry Agent Service integration
This script tests creating real agents in Azure AI Foundry
"""

import os
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

def test_azure_agent_creation():
    """Test creating an Azure AI Foundry agent"""
    
    # You need to set these environment variables:
    # AZURE_AI_FOUNDRY_PROJECT_ENDPOINT - Your Azure AI Foundry project endpoint
    # AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT - Your model deployment name
    
    project_endpoint = os.getenv('AZURE_AI_FOUNDRY_PROJECT_ENDPOINT')
    model_deployment = os.getenv('AZURE_AI_FOUNDRY_MODEL_DEPLOYMENT', 'gpt-4o')
    
    if not project_endpoint:
        print("❌ Error: AZURE_AI_FOUNDRY_PROJECT_ENDPOINT environment variable not set")
        print("Please set it to your Azure AI Foundry project endpoint:")
        print("Example: https://your-foundry.services.ai.azure.com/api/projects/your-project")
        return False
    
    try:
        print("🔗 Connecting to Azure AI Foundry...")
        print(f"Project Endpoint: {project_endpoint}")
        print(f"Model Deployment: {model_deployment}")
        
        # Initialize the Azure AI Projects client
        project_client = AIProjectClient(
            endpoint=project_endpoint,
            credential=DefaultAzureCredential()
        )
        
        print("✅ Successfully connected to Azure AI Foundry")
        
        # Test creating a cloud cost controller agent
        print("🤖 Creating Cloud Cost Controller Agent...")
        
        cloud_cost_instructions = """You are an expert AI assistant on cloud cost controller. You also help on advising how to save cloud related cost.

You specialize in:
- Analyzing cloud spending patterns
- Recommending cost optimization strategies
- Identifying unused or underutilized resources
- Suggesting appropriate pricing models
- Monitoring and alerting on cost anomalies
- Best practices for cloud cost management

Please provide actionable advice to help users reduce their cloud expenses while maintaining performance and reliability."""
        
        # Create the agent
        agent = project_client.agents.create_agent(
            model=model_deployment,
            name="Cloud Cost Controller",
            instructions=cloud_cost_instructions,
            tools=[]  # No additional tools for now
        )
        
        print(f"✅ Successfully created agent!")
        print(f"Agent ID: {agent.id}")
        print(f"Agent Name: {agent.name}")
        
        # Create a test conversation thread
        print("💬 Creating conversation thread...")
        thread = project_client.agents.threads.create()
        print(f"Thread ID: {thread.id}")
        
        # Send a test message
        print("📤 Sending test message...")
        message = project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content="Hello! I'm spending too much on my Azure resources. Can you help me identify ways to reduce costs?"
        )
        
        # Run the agent
        print("🚀 Running agent...")
        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id
        )
        
        print(f"Run Status: {run.status}")
        
        if run.status == "completed":
            # Get the agent's response
            messages = list(project_client.agents.messages.list(thread_id=thread.id))
            
            print("💬 Agent Response:")
            for msg in reversed(messages):  # Most recent first
                if msg.role == "assistant":
                    print(f"🤖 Role: {msg.role}")
                    # The content is a list of content items
                    for content_item in msg.content:
                        # Use the text_messages property for easier access
                        pass
                    
                    # Use the text_messages property to get all text content
                    for text_msg in msg.text_messages:
                        if hasattr(text_msg, 'text') and hasattr(text_msg.text, 'value'):
                            print(f"🤖: {text_msg.text.value}")
                            break
                    break
            
            print("✅ Agent test completed successfully!")
            
            # Clean up (optional)
            print("🧹 Cleaning up test resources...")
            # Uncomment the next lines if you want to delete the test agent
            # project_client.agents.delete_agent(agent.id)
            # print("🗑️ Agent deleted")
            
            return True
        else:
            print(f"❌ Agent run failed with status: {run.status}")
            if hasattr(run, 'last_error') and run.last_error:
                print(f"Error: {run.last_error}")
            return False
                
    except Exception as e:
        print(f"❌ Error testing Azure AI agent: {e}")
        print(f"Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Testing Azure AI Foundry Agent Service Integration")
    print("=" * 60)
    
    success = test_azure_agent_creation()
    
    if success:
        print("\n🎉 All tests passed! Azure AI Foundry Agent Service is working correctly.")
        print("\nNext steps:")
        print("1. The agent is now created in your Azure AI Foundry portal")
        print("2. You can view it at https://ai.azure.com")
        print("3. The Flask app can now use real Azure AI agents!")
    else:
        print("\n❌ Tests failed. Please check your configuration and try again.")
        print("\nTroubleshooting:")
        print("1. Ensure you're logged in to Azure CLI: az login")
        print("2. Check your Azure AI Foundry project endpoint")
        print("3. Verify your model deployment name")
        print("4. Ensure you have the correct permissions")