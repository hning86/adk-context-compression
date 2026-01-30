import os
import json
import asyncio
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.apps import App
from google.adk.apps.app import EventsCompactionConfig
from google.adk.apps.compaction import LlmEventSummarizer
from google.adk.models import Gemini
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types
from my_agent.agent import root_agent

# Load environment variables from .env
load_dotenv()

def calculate_effective_events(events):
    """Calculates how many events would actually be sent to the LLM context."""
    if not events:
        return 0
        
    compacted_ranges = []
    summary_indices = []
    
    for i, event in enumerate(events):
        if event.actions and event.actions.compaction:
            c = event.actions.compaction
            compacted_ranges.append((c.start_timestamp, c.end_timestamp))
            summary_indices.append(i)
    
    effective_indices = set(summary_indices)
    
    for i, event in enumerate(events):
        if i in effective_indices:
            continue
            
        # Check if this event falls within ANY compacted range
        is_compacted = False
        if event.timestamp:
            for start, end in compacted_ranges:
                if start <= event.timestamp <= end:
                    is_compacted = True
                    break
                    
        if not is_compacted:
            effective_indices.add(i)
            
    return len(effective_indices)

async def run_mode(mode_name, turns, compaction_config):
    print(f"\n=== Starting Test: {mode_name} ===")
    db_path = f"test_context_{mode_name.split()[0].lower()}.sqlite"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    session_service = SqliteSessionService(db_path=db_path)
    
    app = App(
        name="my_agent",
        root_agent=root_agent,
        events_compaction_config=compaction_config
    )

    runner = Runner(
        app=app,
        session_service=session_service,
        auto_create_session=True
    )

    session_id = f"session_{mode_name.split()[0].lower()}"
    user_id = "test_user"
    
    turn_history = []

    for turn_idx, turn_text in enumerate(turns):
        print(f"Turn {turn_idx + 1}/{len(turns)}...")
        
        new_message = types.Content(
            parts=[types.Part(text=turn_text)],
            role="user"
        )

        async for _ in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=new_message
        ):
            pass
        
        # Fetch session to count events
        session = await session_service.get_session(
            app_name=app.name,
            user_id=user_id,
            session_id=session_id
        )
        
        total_stored = len(session.events)
        effective_count = calculate_effective_events(session.events)
        
        turn_history.append({
            "turn": turn_idx + 1,
            "total_stored": total_stored,
            "effective_count": effective_count
        })
        print(f"  Stored: {total_stored} | Effective (LLM): {effective_count}")

    return turn_history

async def run_comparison_test():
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

    # Baseline: No Compaction
    baseline_history = await run_mode("Baseline (No Compaction)", turns, None)

    # Compacted: Interval=2
    # Use Gemini for summarization
    summarizer_llm = Gemini(model_name="gemini-2.0-flash")
    summarizer = LlmEventSummarizer(llm=summarizer_llm)
    compaction_config = EventsCompactionConfig(
        summarizer=summarizer,
        compaction_interval=5,
        overlap_size=1
    )
    compacted_history = await run_mode("Compacted (Interval=2)", turns, compaction_config)

    # Final Comparison Print
    print("\n\n" + "="*75)
    print("EFFECTIVE CONTEXT COMPRESSION COMPARISON (LLM PAYLOAD)")
    print("="*75)
    print(f"{'Turn':<6} | {'Baseline (LLM)':<18} | {'Compacted (LLM)':<18} | {'Real Reduction'}")
    print("-" * 75)
    
    for b, c in zip(baseline_history, compacted_history):
        b_eff = b['effective_count']
        c_eff = c['effective_count']
        reduction = b_eff - c_eff
        reduction_pct = (reduction / b_eff * 100) if b_eff > 0 else 0
        print(f"{b['turn']:<6} | {b_eff:<18} | {c_eff:<18} | {reduction} ({reduction_pct:.1f}%)")
    print("="*75)
    print("\nNOTE: 'Total Stored' (DB records) remains high to preserve audit trails,")
    print("      but 'Effective' events show what is actually sent to the LLM.")

if __name__ == "__main__":
    asyncio.run(run_comparison_test())
