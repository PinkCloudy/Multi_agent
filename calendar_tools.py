import json
from google_apis import create_service
import streamlit as st
from datetime import datetime, timedelta
client_secret = 'client_secret.json'

def construct_google_calendar_client(client_secret):
    """
    Constructs a Google Calendar API client.

    Parameters:
    - client_secret (str): The path to the client secret JSON file.

    Returns:
    - service: The Google Calendar API service instance.
    """
    API_NAME = 'calendar'
    API_VERSION = 'v3'
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    service = create_service(client_secret, API_NAME, API_VERSION, SCOPES)
    return service

calendar_service = construct_google_calendar_client(client_secret)

def create_calendar(calendar_name):
    """
    Creates a new calendar list.

    Parameters:
    - calendar_name (str): The name of the new calendar list.

    Returns:
    - dict: A dictionary containing the ID of the new calendar list.
    """
    calendar_list = {
        'summary': calendar_name
    }
    created_calendar_list = calendar_service.calendars().insert(body=calendar_list).execute()
    return created_calendar_list

def list_calendar_list(max_capacity=200):
    """
    Lists calendar lists until the total number of items reaches max_capacity.

    Parameters:
    - max_capacity (int or str, optional): The maximum number of calendar lists to retrieve. Defaults to 200.
      If a string is provided, it will be converted to an integer.

    Returns:
    - list: A list of dictionaries containing cleaned calendar list information with 'id', 'name', and 'description'.
    """
    if isinstance(max_capacity, str):
        max_capacity = int(max_capacity)

    all_calendars = []
    all_calendars_cleaned = []
    next_page_token = None
    capacity_tracker = 0

    while True:
        calendar_list = calendar_service.calendarList().list(
            maxResults=min(200, max_capacity - capacity_tracker),
            pageToken=next_page_token
        ).execute()

        calendars = calendar_list.get('items', [])
        all_calendars.extend(calendars)
        capacity_tracker += len(calendars)

        if capacity_tracker >= max_capacity:
            break

        next_page_token = calendar_list.get('nextPageToken')
        if not next_page_token:
            break

    for calendar in all_calendars:
        all_calendars_cleaned.append({
            'id': calendar['id'],
            'name': calendar['summary'],
            'description': calendar.get('description', '')
        })

    return all_calendars_cleaned
def insert_calendar_event(**kwargs):
    print("\n=== DEBUG: BẮT ĐẦU TẠO SỰ KIỆN ===")
    print(f"📥 Dữ liệu thô AI gửi xuống: {kwargs}")

    # 1. Khởi tạo Google Service
    try:
        # Đảm bảo bạn đã thêm client_secret vào secrets.toml như hướng dẫn trước
        client_secret = st.secrets["client_secret"]
        service = construct_google_calendar_client(client_secret)
    except Exception as e:
        return f"Lỗi cấu hình: Không tìm thấy client_secret hoặc lỗi xác thực. Chi tiết: {str(e)}"

    # 2. Xử lý dữ liệu đầu vào (Phần này hay bị lỗi nhất)
    request_body = {}
    
    # Trường hợp 1: AI gửi tham số gói trong key 'kwargs' (kiểu của Swarm)
    if 'kwargs' in kwargs:
        data = kwargs['kwargs']
        if isinstance(data, str):
            try:
                request_body = json.loads(data) # Nếu là chuỗi JSON thì giải mã
            except:
                return "Lỗi: AI gửi JSON sai định dạng."
        elif isinstance(data, dict):
            request_body = data
    # Trường hợp 2: AI gửi tham số trực tiếp
    else:
        request_body = kwargs

    print(f"🔧 Dữ liệu sau khi xử lý: {request_body}")

    # 3. Lấy Calendar ID
    calendar_id = request_body.get('calendarId', 'primary')
    # Xóa calendarId khỏi body vì Google API insert không cần key này trong body
    if 'calendarId' in request_body:
        del request_body['calendarId']

    # 4. TỰ ĐỘNG SỬA LỖI THIẾU GIỜ KẾT THÚC (END TIME)
    if 'end' not in request_body:
        print("⚠️ Cảnh báo: Thiếu 'end time'. Đang tự động tính toán...")
        
        if 'start' in request_body and 'dateTime' in request_body['start']:
            try:
                start_str = request_body['start']['dateTime']
                # Chuyển string -> object thời gian
                start_dt = datetime.fromisoformat(start_str)
                # Cộng thêm 1 tiếng
                end_dt = start_dt + timedelta(hours=1)
                
                # Gán vào body
                request_body['end'] = {'dateTime': end_dt.isoformat()}
                print(f"✅ Đã thêm end time: {end_dt.isoformat()}")
            except Exception as e:
                return f"Lỗi xử lý thời gian: {str(e)}"
        else:
            return "Lỗi: Không tìm thấy 'start time' để tính toán."

    # 5. Gửi lệnh cho Google
    try:
        print(f"🚀 Đang gửi lệnh tới Google Calendar...")
        event = service.events().insert(
            calendarId=calendar_id,
            body=request_body
        ).execute()
        print("🎉 THÀNH CÔNG!")
        return json.dumps(event)
    except Exception as e:
        print(f"❌ Lỗi Google API: {str(e)}")
        return f"Google Calendar API báo lỗi: {str(e)}"
def list_calendar_events(calendar_id='primary', max_capacity=10):
    """
    Lists upcoming events from a specific calendar.
    Returns a clean list of events with IDs for deletion/update.
    """
    if isinstance(max_capacity, str):
        max_capacity = int(max_capacity)

    all_events_cleaned = []
    events_result = calendar_service.events().list(
        calendarId=calendar_id,
        maxResults=max_capacity,
        singleEvents=True,
        orderBy='startTime'
    ).execute()

    events = events_result.get('items', [])
    for event in events:
        all_events_cleaned.append({
            "id": event.get("id"),
            "summary": event.get("summary"),
            "start": event.get("start", {}).get("dateTime") or event.get("start", {}).get("date"),
            "end": event.get("end", {}).get("dateTime") or event.get("end", {}).get("date")
        })
    
    return all_events_cleaned

def delete_calendar_event(event_id, calendar_id='primary'):
    """Deletes a specific event using its unique Google Event ID."""
    try:
        calendar_service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        return f"Successfully deleted event with ID: {event_id}"
    except Exception as e:
        return f"Error deleting event: {str(e)}"

def search_calendar_events(query, calendar_id='primary'):
    """Searches for events matching a specific keyword."""
    try:
        events_result = calendar_service.events().list(
            calendarId=calendar_id, 
            q=query, 
            singleEvents=True, 
            orderBy='startTime'
        ).execute()
        events = events_result.get('items', [])
        return [{"id": e.get("id"), "summary": e.get("summary"), "start": e.get("start")} for e in events]
    except Exception as e:
        return f"Search error: {str(e)}"

def update_calendar_event(event_id, calendar_id='primary', **kwargs):
    """Updates fields (summary, location, start, end) of an existing event."""
    try:
        updated_event = calendar_service.events().patch(
            calendarId=calendar_id, 
            eventId=event_id, 
            body=kwargs
        ).execute()
        return f"Successfully updated event: {updated_event.get('summary')}"
    except Exception as e:
        return f"Update error: {str(e)}"

def check_calendar_conflicts(start_time, end_time):
    """Checks if the user is busy during a specific time range."""
    try:
        body = {
            "timeMin": start_time,
            "timeMax": end_time,
            "items": [{"id": "primary"}]
        }
        result = calendar_service.freebusy().query(body=body).execute()
        busy_slots = result.get('calendars', {}).get('primary', {}).get('busy', [])
        
        if busy_slots:
            return f"Conflict detected: You have {len(busy_slots)} overlapping event(s)."
        return "Time slot is free."
    except Exception as e:
        return f"Conflict check error: {str(e)}"