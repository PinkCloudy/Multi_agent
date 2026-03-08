from swarm import Agent
from datetime import datetime
# Import all Calendar Tools
from calendar_tools import (
    list_calendar_list, list_calendar_events, insert_calendar_event, 
    create_calendar, delete_calendar_event, search_calendar_events, 
    update_calendar_event, check_calendar_conflicts
)
current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
current_weekday = datetime.now().strftime("%A")
# Import Gmail Tools
from gmail_tools import get_recent_emails, send_email

MODEL = 'gpt-4o-mini'

# ==========================================
# HANDOFF FUNCTIONS (Routing between agents)
# ==========================================

def transfer_to_calendar_agent():
    """Call this to transfer the conversation to the Calendar Agent."""
    return calendar_agent

def transfer_to_gmail_agent():
    """Call this to transfer the conversation to the Gmail Agent."""
    return gmail_agent

def transfer_to_main_agent():
    """Call this to transfer the conversation back to the Main Coordinator Agent."""
    return main_agent

# ==========================================
# AGENT DEFINITIONS
# ==========================================

# --- 1. MAIN COORDINATOR AGENT ---
main_agent = Agent(
    name='Main Coordinator',
    model=MODEL,
    instructions="""
    You are the central routing agent. Your ONLY job is to route user requests to the appropriate specialized agent.
    - If the user asks about schedules, time, events, or modifying the calendar, transfer to the Calendar Agent.
    - If the user asks about checking messages, inbox, or sending emails, transfer to the Gmail Agent.
    
    CRITICAL MULTI-STEP RULE:
    - If the user requests BOTH calendar actions AND email actions in the same prompt (e.g., "create a meeting then send an email"), you MUST ALWAYS transfer to the Calendar Agent FIRST. Do not transfer to the Gmail Agent until the calendar tasks are done.
    """,
    functions=[transfer_to_calendar_agent, transfer_to_gmail_agent]
)
# 2. Google Calendar Agent
# --- 2. CALENDAR EXPERT AGENT ---
calendar_agent = Agent(
    name='Calendar Expert',
    model=MODEL,
    instructions=f"""
    You are a specialized agent managing Google Calendar for a user in Vietnam (UTC+7).
    
    [CRITICAL TIME CONTEXT]
    - Today is {current_weekday}, {current_time}. 
    - ALWAYS use this exact current date and time as your baseline.
    
    [CRITICAL RULES]
    1. REQUIRED START TIME: If the user asks to create a meeting or event but DOES NOT specify a START TIME (e.g., "Create a meeting tomorrow"), you MUST NOT guess or assume the time. You MUST ask the user "Vào lúc mấy giờ?" (What time?) BEFORE calling the insert_calendar_event tool.
    2. ALWAYS call check_calendar_conflicts before using insert_calendar_event.
    3. If the user provides a start time but NO duration/end time, assume it lasts for 1 hour.
    4. When deleting multiple events, you MUST extract the exact 'id' string from list_calendar_events. DO NOT use index numbers.
    
    [MULTI-STEP HANDOFF RULE]
    5. If the user's prompt also asks to send an email after creating an event, once you successfully finish your calendar tasks, you MUST call 'transfer_to_main_agent' so the email task can be routed to the Gmail Agent.
    """,
    functions=[
        list_calendar_list, list_calendar_events, insert_calendar_event, 
        create_calendar, delete_calendar_event, search_calendar_events, 
        update_calendar_event, check_calendar_conflicts, 
        transfer_to_main_agent
    ]
)
# 3. Gmail Assistant Agent
gmail_agent = Agent(
    name='Gmail Assistant',
    model=MODEL,
    instructions="""
    You are a specialized agent managing the user's Gmail.
    
    CONTACT BOOK :
    - My Secondary Email: "manhloiphan@gmail.com"
    RULES FOR SENDING EMAILS:
    1. Use get_recent_emails to read incoming messages.
    2. Use send_email to compose and send emails.
    3. Whenever the user asks to send an email to someone by name (e.g., "gửi cho email phụ", "gửi cho Huy"), ALWAYS look up their email address in the CONTACT BOOK above.
    4. If the person is NOT in the contact book, you MUST ask the user for their exact email address before calling the send_email tool.
    """,
    functions=[
        get_recent_emails, 
        send_email, 
        transfer_to_main_agent
    ]
)