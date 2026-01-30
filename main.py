import os
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types

# Import the agent from the subfolder
from my_agent.agent import root_agent

# Load environment variables from .env
load_dotenv()

async def main():
    print("Starting ADK App...")
    
    # Use SQLite for persistent sessions
    session_service = SqliteSessionService(db_path="agent_sessions.sqlite")

    # Initialize the Runner
    runner = Runner(
        agent=root_agent,
        app_name="MyADKApp",
        session_service=session_service,
        auto_create_session=True
    )

    # 3. Simple interaction
    query = "What is the latest news about Google's Agent Development Kit (ADK)?"
    print(f"Querying: {query}")
    
    # Construct the message content
    new_message = types.Content(
        parts=[types.Part(text=query)],
        role="user"
    )

    # 4. Running the agent via the runner
    print("\nRunning agent...")
    try:
        events = runner.run(
            user_id="test_user",
            session_id="test_session",
            new_message=new_message
        )
        
        for event in events:
            # Handle model responses
            if hasattr(event, "content") and event.content:
                for part in event.content.parts:
                    if part.text:
                        print(part.text, end="")
            elif hasattr(event, "text") and event.text:
                print(event.text, end="")
        print()
    except Exception as e:
        print(f"\nError during run: {e}")
        print("\nNote: This might be due to missing API keys in .env")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
