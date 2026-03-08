from google_apis import create_service
import base64
from email.message import EmailMessage

# --- CẤU HÌNH API ---
CLIENT_SECRET_FILE = 'client_secret.json'
API_NAME = 'gmail'
API_VERSION = 'v1'

# Chứa cả 2 quyền: Đọc (readonly) và Gửi (send)
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send'
]

# Khởi tạo dịch vụ Gmail
gmail_service = create_service(CLIENT_SECRET_FILE, API_NAME, API_VERSION, SCOPES, prefix='_gmail')


# --- CÁC HÀM (TOOLS) CHO GMAIL AGENT ---

def get_recent_emails(max_results=5):
    """
    Retrieves the most recent emails from the user's primary inbox.
    Returns a list of dictionaries containing the sender, subject, and snippet.
    """
    try:
        results = gmail_service.users().messages().list(
            userId='me', 
            maxResults=max_results, 
            labelIds=['INBOX']
        ).execute()
        
        messages = results.get('messages', [])
        
        if not messages:
            return "No new messages found."
        
        email_data = []
        for msg in messages:
            msg_detail = gmail_service.users().messages().get(
                userId='me', 
                id=msg['id'], 
                format='metadata',
                metadataHeaders=['Subject', 'From']
            ).execute()
            
            snippet = msg_detail.get('snippet', '')
            headers = msg_detail.get('payload', {}).get('headers', [])
            
            subject = next((header['value'] for header in headers if header['name'] == 'Subject'), 'No Subject')
            sender = next((header['value'] for header in headers if header['name'] == 'From'), 'Unknown Sender')
            
            email_data.append({
                "id": msg['id'],
                "sender": sender,
                "subject": subject,
                "snippet": snippet
            })
            
        return email_data
    except Exception as e:
        return f"Error fetching emails: {str(e)}"


def send_email(to_email, subject, body):
    """
    Sends an email to the specified address.
    """
    try:
        message = EmailMessage()
        message.set_content(body)
        message['To'] = to_email
        message['From'] = 'me' 
        message['Subject'] = subject

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {'raw': encoded_message}

        sent_message = gmail_service.users().messages().send(
            userId="me", 
            body=create_message
        ).execute()
        
        return f"Successfully sent email to {to_email} (ID: {sent_message.get('id')})"
    except Exception as e:
        return f"Error sending email: {str(e)}"