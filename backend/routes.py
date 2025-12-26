"""
API routes for chat endpoints
"""
from fastapi import HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import RedirectResponse, JSONResponse
import httpx
import json
from typing import List, Dict
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from models import ChatMessage, ChatResponse
from config import OPENROUTER_API_KEY, OPENROUTER_URL, SYSTEM_PROMPT
from config import GOOGLE_CALENDAR_CLIENT_ID, GOOGLE_CALENDAR_CLIENT_SECRET, OAUTH_REDIRECT_URI
from tools_definition import TOOLS
from tool_executor import execute_tool
from credentials import save_calendar_credentials, load_calendar_credentials, delete_calendar_credentials, has_valid_credentials

# Google Calendar OAuth Scopes
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Store OAuth flow temporarily (in production, use Redis or database)
oauth_flows = {}


async def chat_endpoint(chat_message: ChatMessage):
    """HTTP endpoint for chat interactions"""
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=500, detail="OpenRouter API key not configured")
    
    try:
        # Build conversation messages with system prompt
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]
        
        # Add conversation history if available
        for msg in chat_message.conversation_history:
            messages.append(msg)
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": chat_message.message
        })
        
        actions_performed = []
        max_iterations = 10  # Increased for multi-step tasks
        iteration = 0
        
        async with httpx.AsyncClient() as client:
            while iteration < max_iterations:
                iteration += 1
                
                # Call LLM with function calling capability
                response = await client.post(
                    OPENROUTER_URL,
                    headers={
                        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "http://localhost:3000",
                        "X-Title": "Agentic Chat System"
                    },
                    json={
                        "model": "mistralai/devstral-2512:free",
                        "messages": messages,
                        "tools": TOOLS,
                        "tool_choice": "auto"
                    },
                    timeout=30.0
                )
                
                response.raise_for_status()
                data = response.json()
                
                assistant_message = data["choices"][0]["message"]
                messages.append(assistant_message)
                
                # Check if AI wants to call a tool
                tool_calls = assistant_message.get("tool_calls", [])
                
                if not tool_calls:
                    # No more tools to call, return the response
                    final_response = assistant_message.get("content", "")
                    return ChatResponse(
                        response=final_response,
                        actions=actions_performed
                    )
                
                # Execute each tool call
                for tool_call in tool_calls:
                    function_name = tool_call["function"]["name"]
                    function_args = json.loads(tool_call["function"]["arguments"])
                    
                    print(f"[Iteration {iteration}] Executing tool: {function_name} with args: {function_args}")
                    
                    # Execute the tool (no websocket for HTTP endpoint)
                    tool_result = await execute_tool(function_name, function_args, None, messages)
                    
                    # Record action
                    actions_performed.append({
                        "action": function_name,
                        "arguments": function_args,
                        "result": tool_result
                    })
                    
                    # Add tool result to messages
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "name": function_name,
                        "content": tool_result
                    })
            
        return ChatResponse(
            response="I've completed the requested actions. Please see the details above.",
            actions=actions_performed
        )
            
    except httpx.HTTPError as e:
        print(f"HTTP Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error calling OpenRouter API: {str(e)}")
    except Exception as e:
        print(f"Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for interactive chat with clarifying questions"""
    await websocket.accept()
    
    conversation_history = []
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            if data.get("type") == "chat_message":
                user_message = data.get("message", "")
                
                # Send thinking status
                await websocket.send_json({
                    "type": "status",
                    "status": "thinking",
                    "message": "🤔 Thinking and planning..."
                })
                
                # Build conversation messages with system prompt
                messages = [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    }
                ]
                
                # Add conversation history
                for msg in conversation_history:
                    messages.append(msg)
                
                # Add current user message
                messages.append({
                    "role": "user",
                    "content": user_message
                })
                
                actions_performed = []
                max_iterations = 10
                iteration = 0
                
                async with httpx.AsyncClient() as client:
                    while iteration < max_iterations:
                        iteration += 1
                        print(f"[WebSocket Iteration {iteration}] Calling LLM...")
                        # Call LLM with function calling capability
                        response = await client.post(
                            OPENROUTER_URL,
                            headers={
                                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                                "Content-Type": "application/json",
                                "HTTP-Referer": "http://localhost:3000",
                                "X-Title": "Agentic Chat System"
                            },
                            json={
                                "model": "mistralai/devstral-2512:free",
                                "messages": messages,
                                "tools": TOOLS,
                                "tool_choice": "auto"
                            },
                            timeout=30.0
                        )
                        
                        response.raise_for_status()
                        llm_data = response.json()
                        
                        assistant_message = llm_data["choices"][0]["message"]
                        messages.append(assistant_message)
                        print(assistant_message)
                        # Check if AI wants to call a tool
                        tool_calls = assistant_message.get("tool_calls", [])
                        
                        if not tool_calls:
                            print("No more tools to call, finishing up.")
                            # No more tools to call, return the response
                            final_response = assistant_message.get("content", "")
                            
                            # Update conversation history
                            conversation_history.append({"role": "user", "content": user_message})
                            conversation_history.append({"role": "assistant", "content": final_response})
                            
                            await websocket.send_json({
                                "type": "response",
                                "response": final_response,
                                "actions": actions_performed
                            })
                            break
                        
                        # Execute each tool call
                        for tool_call in tool_calls:
                            function_name = tool_call["function"]["name"]
                            function_args = json.loads(tool_call["function"]["arguments"])
                            
                            print(f"[Iteration {iteration}] Executing tool: {function_name} with args: {function_args}")
                            
                            # Send action status
                            await websocket.send_json({
                                "type": "action_status",
                                "action": function_name,
                                "status": "executing"
                            })
                            
                            # Execute the tool (pass websocket for clarifier)
                            tool_result = await execute_tool(function_name, function_args, websocket, messages)
                            
                            # Record action
                            actions_performed.append({
                                "action": function_name,
                                "arguments": function_args,
                                "result": tool_result
                            })
                            
                            # Add tool result to messages
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call["id"],
                                "name": function_name,
                                "content": tool_result
                            })
                
    except WebSocketDisconnect:
        print("WebSocket disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"An error occurred: {str(e)}"
            })
        except:
            pass


# ========== Google Calendar OAuth Endpoints ==========

async def google_calendar_auth():
    """Initiate Google Calendar OAuth flow"""
    try:
        if not GOOGLE_CALENDAR_CLIENT_ID or not GOOGLE_CALENDAR_CLIENT_SECRET:
            raise HTTPException(
                status_code=500, 
                detail="Google Calendar OAuth not configured. Please set GOOGLE_CALENDAR_CLIENT_ID and GOOGLE_CALENDAR_CLIENT_SECRET in .env"
            )
        
        # Create OAuth flow
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": GOOGLE_CALENDAR_CLIENT_ID,
                    "client_secret": GOOGLE_CALENDAR_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [OAUTH_REDIRECT_URI]
                }
            },
            scopes=SCOPES,
            redirect_uri=OAUTH_REDIRECT_URI
        )
        
        auth_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        # Store flow temporarily
        oauth_flows[state] = flow
        
        return JSONResponse({
            "auth_url": auth_url,
            "state": state
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def google_calendar_callback(code: str, state: str):
    """Handle OAuth callback from Google"""
    try:
        # Retrieve the flow
        flow = oauth_flows.get(state)
        if not flow:
            raise HTTPException(status_code=400, detail="Invalid OAuth state")
        
        # Exchange authorization code for credentials
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        # Get user's email from Google
        try:
            service = build('calendar', 'v3', credentials=credentials)
            calendar_list = service.calendarList().get(calendarId='primary').execute()
            user_email = calendar_list.get('id', 'unknown@gmail.com')
        except:
            user_email = "unknown@gmail.com"
        
        # Save credentials
        save_calendar_credentials(credentials, user_email)
        
        # Clean up
        del oauth_flows[state]
        
        # Redirect to frontend with success
        return RedirectResponse(url="http://localhost:3000?calendar_connected=true")
        
    except Exception as e:
        print(f"OAuth callback error: {e}")
        return RedirectResponse(url="http://localhost:3000?calendar_error=true")


async def google_calendar_status():
    """Check Google Calendar connection status"""
    try:
        is_valid, user_email = has_valid_credentials()
        
        return JSONResponse({
            "connected": is_valid,
            "email": user_email if is_valid else None
        })
    except Exception as e:
        return JSONResponse({
            "connected": False,
            "email": None,
            "error": str(e)
        })


async def google_calendar_disconnect():
    """Disconnect Google Calendar"""
    try:
        delete_calendar_credentials()
        return JSONResponse({"success": True, "message": "Calendar disconnected"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

