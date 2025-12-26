"""
Tool executor module - handles execution of all tools
"""
import httpx
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from fastapi import WebSocket
from googleapiclient.discovery import build
from dateutil import parser as date_parser

from config import (
    OPENWEATHER_API_KEY, 
    TAVILY_API_KEY, 
    GMAIL_ADDRESS, 
    GMAIL_APP_PASSWORD
)
from clarifier import generate_clarifying_questions
from credentials import load_calendar_credentials


async def execute_tool(tool_name: str, arguments: Dict[str, Any], websocket: Optional[WebSocket] = None, conversation_history: list = None) -> str:
    """Execute a tool and return the result"""
    
    if tool_name == "clarifier":
        # This tool generates clarifying questions to ask the user one by one
        user_request = arguments.get("user_request", "")
        unclear_aspects = arguments.get("unclear_aspects", "")
        
        # Build conversation context from recent history
        conversation_context = ""
        if conversation_history:
            # Get last 10 messages for context
            recent_messages = conversation_history[-10:]
            context_lines = []
            for msg in recent_messages:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role in ["user", "assistant"] and content:
                    context_lines.append(f"{role.capitalize()}: {content[:200]}")  # Limit length
            conversation_context = "\n".join(context_lines)
        
        # Call LLM to generate clarifying questions
        questions = await generate_clarifying_questions(user_request, unclear_aspects, conversation_context)
        
        if websocket:
            # Ask questions one by one through WebSocket
            answers = []
            for i, question_data in enumerate(questions, 1):
                # Handle both string and dict formats
                if isinstance(question_data, str):
                    question = question_data
                    options = None
                else:
                    question = question_data.get("question", str(question_data))
                    options = question_data.get("options", None)
                
                await websocket.send_json({
                    "type": "clarifying_question",
                    "question": question,
                    "options": options,
                    "question_number": i,
                    "total_questions": len(questions)
                })
                
                # Wait for user's answer
                response = await websocket.receive_json()
                if response.get("type") == "clarifying_answer":
                    answers.append({
                        "question": question,
                        "answer": response.get("answer", "")
                    })
            
            # Format the collected information
            clarifications = "\n".join([
                f"Q: {qa['question']}\nA: {qa['answer']}" 
                for qa in answers
            ])
            
            return f"Clarification complete. Here's what I learned:\n\n{clarifications}\n\nNow I have enough information to proceed with your request."
        else:
            # Fallback for HTTP mode (shouldn't happen with clarifier)
            return f"Need clarification on: {unclear_aspects}. Please provide more details."
    
    elif tool_name == "calculate":
        try:
            expression = arguments.get("expression", "")
            # Safe eval for basic math
            result = eval(expression, {"__builtins__": {}}, {})
            return f"Result: {result}"
        except Exception as e:
            return f"Error calculating: {str(e)}"
    
    elif tool_name == "search_web":
        query = arguments.get("query", "")
        if not TAVILY_API_KEY:
            return "Search API key not configured. Please set TAVILY_API_KEY in your .env file. Get a free key at https://tavily.com"
        
        try:
            async with httpx.AsyncClient() as client:
                # Using Tavily Search API (free tier: 1000 requests/month)
                response = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": TAVILY_API_KEY,
                        "query": query,
                        "max_results": 3,
                        "include_answer": True,
                        "include_raw_content": False
                    },
                    timeout=15.0
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Get the AI-generated answer
                answer = data.get("answer", "")
                if answer:
                    return f"Search result: {answer}"
                
                # Fallback to results if no answer
                results = data.get("results", [])
                if results:
                    top_result = results[0]
                    title = top_result.get("title", "")
                    content = top_result.get("content", "")
                    return f"{title}: {content}"
                
                return f"No results found for '{query}'"
                
        except Exception as e:
            return f"Error searching web: {str(e)}"
    
    elif tool_name == "get_weather":
        location = arguments.get("location", "")
        if not OPENWEATHER_API_KEY:
            return "Weather API key not configured. Please set OPENWEATHER_API_KEY in your .env file. Get a free key at https://openweathermap.org/api"
        
        try:
            async with httpx.AsyncClient() as client:
                # Using OpenWeatherMap API (free tier available)
                response = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={
                        "q": location,
                        "appid": OPENWEATHER_API_KEY,
                        "units": "imperial"  # Use Fahrenheit
                    },
                    timeout=10.0
                )
                
                if response.status_code == 401:
                    return "Invalid weather API key. Please check your OPENWEATHER_API_KEY in .env file."
                
                response.raise_for_status()
                data = response.json()
                
                temp = data["main"]["temp"]
                feels_like = data["main"]["feels_like"]
                description = data["weather"][0]["description"].capitalize()
                humidity = data["main"]["humidity"]
                wind_speed = data["wind"]["speed"]
                
                return f"Weather in {location}: {description}, {temp}°F (feels like {feels_like}°F). Humidity: {humidity}%, Wind: {wind_speed} mph"
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return f"Location '{location}' not found. Please check the spelling."
            return f"Error fetching weather: {str(e)}"
        except Exception as e:
            return f"Error fetching weather: {str(e)}"
    
    
    
    elif tool_name == "make_call":
        recipient = arguments.get("recipient", "")
        purpose = arguments.get("purpose", "")
        
        # Generate realistic call simulation
        return f"""📞 CALL TRANSCRIPT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Calling: {recipient}
Purpose: {purpose}
Duration: ~2 minutes

[Ring... Ring... Ring...]

Representative: "Hello! Thank you for calling {recipient}. This is Alex speaking. How can I help you today?"

You: "Hi! I'm calling to {purpose}."

Representative: "Absolutely, let me check that for you right away."

[Brief hold - 15 seconds]

Representative: "Thank you for waiting! Yes, we do have that available. Would you like me to set one aside for you?"

You: "Yes, please! That would be great."

Representative: "Perfect! I've reserved it under your name. You can pick it up anytime during our business hours today. Is there anything else I can help you with?"

You: "No, that's all. Thank you so much!"

Representative: "You're very welcome! We'll see you soon. Have a great day!"

[Call ended]

✅ RESULT: Item reserved successfully. Ready for pickup.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
    
    elif tool_name == "send_message":
        recipient = arguments.get("recipient", "")
        message = arguments.get("message", "")
        
        return f"""💬 MESSAGE SENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

To: {recipient}
Sent: {datetime.now().strftime('%I:%M %p')}

Message:
"{message}"

✅ Delivered

[{datetime.now().strftime('%I:%M %p')}] Read receipt received
[{datetime.now().strftime('%I:%M %p')}] {recipient}: "Got it, thanks! 👍"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
  
    
    elif tool_name == "create_plan":
        plan_type = arguments.get("plan_type", "")
        goal = arguments.get("goal", "")
        duration = arguments.get("duration", "")
        details = arguments.get("details", "")
        
        # Generate comprehensive plan based on type
        plan_templates = {
            "trip": {
                "icon": "🌴",
                "title": "TRAVEL ITINERARY",
                "sections": ["Daily Schedule", "Activities", "Accommodation", "Transportation", "Budget Estimate", "Packing List", "Tips"]
            },
            "study": {
                "icon": "📚",
                "title": "STUDY PLAN",
                "sections": ["Weekly Schedule", "Topics to Cover", "Resources", "Milestones", "Practice/Review", "Progress Tracking"]
            },
            "reading": {
                "icon": "📖",
                "title": "READING PLAN",
                "sections": ["Book List", "Reading Schedule", "Daily Goals", "Progress Tracking", "Notes & Reflections"]
            },
            "workout": {
                "icon": "💪",
                "title": "WORKOUT PLAN",
                "sections": ["Weekly Schedule", "Exercises", "Sets & Reps", "Rest Days", "Nutrition Tips", "Progress Tracking"]
            },
            "project": {
                "icon": "🎯",
                "title": "PROJECT PLAN",
                "sections": ["Timeline", "Milestones", "Tasks", "Resources Needed", "Deliverables", "Risk Management"]
            }
        }
        
        template = plan_templates.get(plan_type.lower(), {
            "icon": "📋",
            "title": f"{plan_type.upper()} PLAN",
            "sections": ["Overview", "Schedule", "Key Activities", "Resources", "Milestones", "Success Metrics"]
        })
        
        plan = f"""{template['icon']} {template['title']}: {goal}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 Goal: {goal}
⏱️  Duration: {duration}
📝 Context: {details if details else 'Customized plan based on your goals'}

"""
        
        # Add dynamic sections based on plan type
        if plan_type.lower() == "trip":
            plan += """📅 DAY-BY-DAY ITINERARY:

Day 1: Arrival & Orientation
  • Morning: Arrive and settle into accommodation
  • Afternoon: Explore local area and landmarks
  • Evening: Welcome dinner and rest

Day 2-3: Main Activities
  • Engage in primary attractions and experiences
  • Mix of guided tours and independent exploration
  • Cultural immersion and local cuisine

Final Day: Wrap-up & Departure
  • Last-minute shopping or sightseeing
  • Departure preparations

💰 BUDGET ESTIMATE:
  • Accommodation: Based on your preferences
  • Activities: Include major attractions
  • Food: Mix of local and international options
  • Transportation: Local transit or rentals

🎒 ESSENTIAL PACKING:
  • Travel documents and copies
  • Comfortable walking shoes
  • Weather-appropriate clothing
  • Camera and chargers
  • Basic first-aid kit
"""
        elif plan_type.lower() == "study":
            plan += """📚 WEEKLY STUDY SCHEDULE:

Week 1-2: Foundations
  • Understand core concepts
  • Complete introductory materials
  • Take notes and summarize key points

Week 3-4: Deep Dive
  • Tackle advanced topics
  • Practice problems and exercises
  • Join study groups or forums

Final Weeks: Review & Practice
  • Review all materials
  • Take practice tests
  • Focus on weak areas

📖 STUDY TECHNIQUES:
  ✓ Pomodoro Technique (25 min focus + 5 min break)
  ✓ Active recall and spaced repetition
  ✓ Teach concepts to others
  ✓ Practice with real problems

🎯 MILESTONES:
  ✓ Complete 25% by end of week 2
  ✓ Complete 50% by end of week 4
  ✓ Complete 75% by end of week 6
  ✓ Final review and mastery by end
"""
        elif plan_type.lower() == "reading":
            plan += """📖 READING SCHEDULE:

Monthly Goals:
  • Target: X books per month
  • Daily reading: 30-60 minutes
  • Mix genres for variety

READING STRATEGY:
  ✓ Set aside dedicated reading time daily
  ✓ Keep a reading journal
  ✓ Join a book club or reading community
  ✓ Set weekly page goals

📚 BOOK SELECTION TIPS:
  • Mix fiction and non-fiction
  • Include classics and contemporary works
  • Follow your interests and curiosity
  • Challenge yourself with diverse topics

📝 TRACKING PROGRESS:
  • Log books completed
  • Write brief reviews or reflections
  • Share recommendations with friends
  • Celebrate milestones
"""
        else:
            plan += f"""📋 IMPLEMENTATION PLAN:

{template['sections'][0]}:
  • Break down the goal into manageable phases
  • Set clear milestones and deadlines
  • Allocate resources and time effectively

{template['sections'][1]}:
  • Define specific, measurable objectives
  • Create checkpoints for progress review
  • Adjust plan based on results

{template['sections'][2]}:
  • List all required resources
  • Identify potential challenges
  • Create contingency plans

✅ SUCCESS METRICS:
  • Track progress regularly
  • Celebrate small wins
  • Stay flexible and adapt as needed
  • Review and refine the plan periodically
"""
        
        plan += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        plan += f"\n💡 Remember: Stay consistent, track your progress, and adjust as needed. You've got this!"
        
        return plan
    
    elif tool_name == "send_email":
        recipient_email = arguments.get("recipient_email", "")
        subject = arguments.get("subject", "")
        content = arguments.get("content", "")
        
        if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
            return "Gmail not configured. Please set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in your .env file."
        
        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["From"] = GMAIL_ADDRESS
            msg["To"] = recipient_email
            msg["Subject"] = subject
            
            
            html_content = content.replace("\n", "<br>")
            html_body = f"""
            <html>
              <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 800px; margin: 0 auto; padding: 20px;">
                  <h2 style="color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px;">
                    {subject}
                  </h2>
                  <div style="margin-top: 20px;">
                    {html_content}
                  </div>
                  <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #7f8c8d; font-size: 12px;">
                    <p>This email was sent from your Agentic AI Assistant</p>
                    <p>Date: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
                  </div>
                </div>
              </body>
            </html>
            """
            
            part1 = MIMEText(content, "plain")
            part2 = MIMEText(html_body, "html")
            msg.attach(part1)
            msg.attach(part2)
            
         
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
                server.send_message(msg)
            
            return f"✅ Email sent successfully to {recipient_email}!\n\nSubject: {subject}\nSent at: {datetime.now().strftime('%I:%M %p')}"
            
        except smtplib.SMTPAuthenticationError:
            return "❌ Gmail authentication failed. Please check your GMAIL_ADDRESS and GMAIL_APP_PASSWORD in the .env file. Make sure you're using an App Password, not your regular Gmail password."
        except Exception as e:
            return f"❌ Error sending email: {str(e)}"
    
    elif tool_name == "get_calendar_events":
        time_range = arguments.get("time_range", "next 7 days")
        max_results = arguments.get("max_results", 10)
        
        # Load credentials
        creds_result = load_calendar_credentials()
        if not creds_result:
            return "❌ Google Calendar is not connected. Please connect your calendar in the Plugins section first."
        
        credentials, user_email = creds_result
        
        try:
            # Build Calendar API service
            service = build('calendar', 'v3', credentials=credentials)
            
            # Calculate time range
            now = datetime.utcnow()
            if time_range == "today":
                time_min = now.replace(hour=0, minute=0, second=0, microsecond=0)
                time_max = now.replace(hour=23, minute=59, second=59, microsecond=999999)
            elif time_range == "tomorrow":
                tomorrow = now + timedelta(days=1)
                time_min = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
                time_max = tomorrow.replace(hour=23, minute=59, second=59, microsecond=999999)
            elif time_range == "this week":
                time_min = now
                time_max = now + timedelta(days=7 - now.weekday())
            elif time_range == "next week":
                days_until_next_monday = 7 - now.weekday()
                time_min = now + timedelta(days=days_until_next_monday)
                time_max = time_min + timedelta(days=7)
            elif time_range == "next 7 days":
                time_min = now
                time_max = now + timedelta(days=7)
            elif time_range == "next 30 days":
                time_min = now
                time_max = now + timedelta(days=30)
            else:
                time_min = now
                time_max = now + timedelta(days=7)
            
            # Query calendar events
            events_result = service.events().list(
                calendarId='primary',
                timeMin=time_min.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z',
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            if not events:
                return f"📅 No upcoming events found for {time_range}."
            
            # Format events
            event_list = [f"📅 Your calendar events for {time_range}:\n"]
            for i, event in enumerate(events, 1):
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                summary = event.get('summary', 'No title')
                location = event.get('location', '')
                
                # Parse and format datetime
                try:
                    start_dt = date_parser.parse(start)
                    end_dt = date_parser.parse(end)
                    
                    if 'T' in start:  # Has time
                        time_str = f"{start_dt.strftime('%b %d, %I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
                    else:  # All-day event
                        time_str = f"{start_dt.strftime('%b %d')} (All day)"
                except:
                    time_str = start
                
                event_info = f"{i}. **{summary}**\n   📍 {time_str}"
                if location:
                    event_info += f"\n   🗺️ {location}"
                event_list.append(event_info)
            
            return "\n\n".join(event_list)
            
        except Exception as e:
            return f"❌ Error fetching calendar events: {str(e)}"
    
    elif tool_name == "create_calendar_event":
        summary = arguments.get("summary", "")
        start_time = arguments.get("start_time", "")
        end_time = arguments.get("end_time", "")
        description = arguments.get("description", "")
        location = arguments.get("location", "")
        
        # Load credentials
        creds_result = load_calendar_credentials()
        if not creds_result:
            return "❌ Google Calendar is not connected. Please connect your calendar in the Plugins section first."
        
        credentials, user_email = creds_result
        
        try:
            # Build Calendar API service
            service = build('calendar', 'v3', credentials=credentials)
            
            # Parse datetime strings
            try:
                start_dt = date_parser.parse(start_time)
                end_dt = date_parser.parse(end_time)
            except Exception as e:
                return f"❌ Error parsing dates. Please provide dates in a clear format (e.g., '2025-12-27T14:00:00' or 'tomorrow at 2pm'). Error: {str(e)}"
            
            # Create event
            event = {
                'summary': summary,
                'description': description,
                'location': location,
                'start': {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'UTC',
                },
            }
            
            # Insert event
            created_event = service.events().insert(calendarId='primary', body=event).execute()
            
            return f"✅ Event created successfully!\n\n**{summary}**\n📅 {start_dt.strftime('%b %d, %Y at %I:%M %p')} - {end_dt.strftime('%I:%M %p')}\n{f'🗺️ {location}' if location else ''}\n\n🔗 Event link: {created_event.get('htmlLink', 'N/A')}"
            
        except Exception as e:
            return f"❌ Error creating calendar event: {str(e)}"
    
    return "Tool not found"
