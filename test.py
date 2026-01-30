import os
import json
import asyncio
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types
from my_agent.agent import root_agent

# Load environment variables from .env
load_dotenv()

async def get_and_print_state(runner, user_id, session_id):
    """Fetches the session and prints its state as a JSON dictionary."""
    session = await runner.session_service.get_session(
        app_name=runner.app_name,
        user_id=user_id,
        session_id=session_id
    )
    if session:
        print(f"--- Session State ---")
        print(json.dumps(session.state, indent=2))
    else:
        print("--- Session State: Not Found ---")

def run_turn(runner, session_id, user_id, text):
    print(f"\n>>> User: {text}")
    
    # Construct the message content
    new_message = types.Content(
        parts=[types.Part(text=text)],
        role="user"
    )

    print("--- Agent Flow ---")
    try:
        events = runner.run(
            user_id=user_id,
            session_id=session_id,
            new_message=new_message
        )
        
        for event in events:
            # Handle tool calls
            if hasattr(event, "tool_call") and event.tool_call:
                for call in event.tool_call.function_calls:
                    print(f"[Tool Call: {call.name}({call.args})]")
            
            # Handle model responses
            if hasattr(event, "content") and event.content:
                for part in event.content.parts:
                    if part.text:
                        print(part.text, end="")
            # Fallback for other event structures
            elif hasattr(event, "text") and event.text:
                print(event.text, end="")
        print("\n")
        
        # Explicitly print session state
        asyncio.run(get_and_print_state(runner, user_id, session_id))
        
        print("----------------------")
    except Exception as e:
        print(f"\nError during run: {e}")

def main():
    # Use a separate test database
    db_path = "test_sessions_hamilton_10.sqlite"
    if os.path.exists(db_path):
        os.remove(db_path) # Start fresh for the test
        
    session_service = SqliteSessionService(db_path=db_path)

    # Initialize the Runner
    runner = Runner(
        agent=root_agent,
        app_name="my_agent",
        session_service=session_service,
        auto_create_session=True
    )
    
    session_id = "hamilton_10_turns"
    user_id = "alex_h"

    print("=== Hamilton 10-Turn Explicit State Test ===")
    
    turns = [
        "My name is Alexander Hamilton and I was born in Nevis. Store these facts.",
        "I'm a bastard, orphan, son of a whore and a Scotsman. Save my background.",
        "At fourteen, I was placed in charge of a trading charter. Save this as my early career.",
        "A hurricane came and devastation reigned. I wrote my first refrain about it. Record this pivotal event.",
        "I grew up to be a hero and a scholar. Please store that I am a scholar.",
        "I am currently living in New York City. Store my location.",
        "Who am I and where was I born according to your session state?",
        "What was my job when I was fourteen in your records?",
        "What pivotal event did I write about based on the stored data?",
        "Tell me about my background and my current location from your state."
    ]

    for turn_text in turns:
        run_turn(runner, session_id, user_id, turn_text)

if __name__ == "__main__":
    main()
