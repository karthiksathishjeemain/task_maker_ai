"""
Main FastAPI application - entry point for the backend server
"""
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from models import ChatMessage, ChatResponse
from routes import (
    chat_endpoint, 
    websocket_endpoint,
    google_calendar_auth,
    google_calendar_callback,
    google_calendar_status,
    google_calendar_disconnect
)

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/chat", response_model=ChatResponse)
async def chat(chat_message: ChatMessage):
    """HTTP endpoint for chat interactions"""
    return await chat_endpoint(chat_message)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Chat API is running"}

@app.websocket("/ws")
async def websocket_handler(websocket: WebSocket):
    """WebSocket endpoint for interactive chat with clarifying questions"""
    await websocket_endpoint(websocket)

# Google Calendar OAuth endpoints
@app.get("/api/plugins/google-calendar/auth")
async def calendar_auth():
    """Initiate Google Calendar OAuth flow"""
    return await google_calendar_auth()

@app.get("/api/plugins/google-calendar/callback")
async def calendar_callback(code: str, state: str):
    """Handle OAuth callback from Google"""
    return await google_calendar_callback(code, state)

@app.get("/api/plugins/google-calendar/status")
async def calendar_status():
    """Check Google Calendar connection status"""
    return await google_calendar_status()

@app.post("/api/plugins/google-calendar/disconnect")
async def calendar_disconnect():
    """Disconnect Google Calendar"""
    return await google_calendar_disconnect()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
