import os
import json
from datetime import datetime
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from pathlib import Path

CREDENTIALS_DIR = Path(__file__).parent / "user_credentials"
CALENDAR_CREDS_FILE = CREDENTIALS_DIR / "google_calendar_token.json"

def ensure_credentials_dir():
    """Ensure the credentials directory exists"""
    CREDENTIALS_DIR.mkdir(exist_ok=True)
    
def save_calendar_credentials(credentials: Credentials, user_email: str = None):
    """Save Google Calendar OAuth credentials to file"""
    ensure_credentials_dir()
    
    creds_data = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes,
        'user_email': user_email,
        'saved_at': datetime.now().isoformat()
    }
    
    with open(CALENDAR_CREDS_FILE, 'w') as f:
        json.dump(creds_data, f, indent=2)
    
    print(f"✅ Calendar credentials saved for {user_email}")

def load_calendar_credentials():
    """Load Google Calendar OAuth credentials from file"""
    if not CALENDAR_CREDS_FILE.exists():
        return None
    
    try:
        with open(CALENDAR_CREDS_FILE, 'r') as f:
            creds_data = json.load(f)
        
        credentials = Credentials(
            token=creds_data.get('token'),
            refresh_token=creds_data.get('refresh_token'),
            token_uri=creds_data.get('token_uri'),
            client_id=creds_data.get('client_id'),
            client_secret=creds_data.get('client_secret'),
            scopes=creds_data.get('scopes')
        )
        
        # Check if token is expired and refresh if needed
        if credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                # Save refreshed credentials
                save_calendar_credentials(credentials, creds_data.get('user_email'))
                print("🔄 Calendar credentials refreshed")
            except Exception as e:
                print(f"❌ Failed to refresh credentials: {e}")
                return None
        
        return credentials, creds_data.get('user_email')
    
    except Exception as e:
        print(f"❌ Error loading credentials: {e}")
        return None

def delete_calendar_credentials():
    """Delete stored Google Calendar credentials"""
    if CALENDAR_CREDS_FILE.exists():
        CALENDAR_CREDS_FILE.unlink()
        print("🗑️ Calendar credentials deleted")
        return True
    return False

def has_valid_credentials():
    """Check if valid credentials exist"""
    result = load_calendar_credentials()
    if result is None:
        return False, None
    
    credentials, user_email = result
    return credentials.valid, user_email
