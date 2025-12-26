"""
Tool definitions for the AI assistant
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Perform a mathematical calculation",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "The mathematical expression to evaluate (e.g., '2 + 2', '10 * 5')"
                    }
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web for information about any topic, current events, places, facts, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather information for a location",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city or location name"
                    }
                },
                "required": ["location"]
            }
        }
    },
 
    
    
    {
        "type": "function",
        "function": {
            "name": "make_call",
            "description": "Make a phone call to a recipient for a specific purpose. Returns a conversation transcript.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {
                        "type": "string",
                        "description": "Who/where to call (e.g., 'CVS Pharmacy on Main St', 'Hotel Bali Paradise')"
                    },
                    "purpose": {
                        "type": "string",
                        "description": "Purpose of the call (e.g., 'check paracetamol availability', 'make reservation', 'inquire about hours')"
                    }
                },
                "required": ["recipient", "purpose"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_message",
            "description": "Send a message (SMS or chat) to a recipient. Returns a confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {
                        "type": "string",
                        "description": "Who to message"
                    },
                    "message": {
                        "type": "string",
                        "description": "The message content"
                    }
                },
                "required": ["recipient", "message"]
            }}},
    
    {
        "type": "function",
        "function": {
            "name": "create_plan",
            "description": "Create a detailed, structured plan for any activity or goal (trip planning, study schedule, reading plan, workout routine, project timeline, etc.). Returns a comprehensive plan with timeline, milestones, and actionable steps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "plan_type": {
                        "type": "string",
                        "description": "Type of plan (e.g., 'trip', 'study', 'reading', 'workout', 'project', 'diet', 'learning')"
                    },
                    "goal": {
                        "type": "string",
                        "description": "The main goal or objective (e.g., 'Visit Banglore', 'Learn Python', 'Read 12 books this year')"
                    },
                    "duration": {
                        "type": "string",
                        "description": "Duration or timeframe (e.g., '5 days', '3 months', '1 year', '8 weeks')"
                    },
                    "starting_location": {
                        "type": "string",
                        "description": "For trip planning: Where the user will start from (e.g., 'Mumbai', 'Delhi', 'Bangalore'). Required for trips to calculate travel logistics."
                    },
                    "details": {
                        "type": "string",
                        "description": "Additional context like preferences, constraints, level (beginner/advanced), budget (always in INR), interests, or specific requirements"
                    }
                },
                "required": ["plan_type", "goal", "duration"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email with chat insights, summaries, itineraries, or any other information from the conversation. Use this when the user wants to email themselves information, insights, or summaries from the chat.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient_email": {
                        "type": "string",
                        "description": "The recipient's email address"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject line"
                    },
                    "content": {
                        "type": "string",
                        "description": "The email body content - can include chat insights, summaries, itineraries, or any relevant information from the conversation"
                    }
                },
                "required": ["recipient_email", "subject", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "clarifier",
            "description": "MUST be used when ANY information is missing from the user's request. This tool will ask the user clarifying questions one by one. Use this instead of asking questions directly. Examples: location not specified, budget unclear, preferences unknown, email address needed, time/date missing, etc. ALWAYS call this tool first when information is incomplete.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_request": {
                        "type": "string",
                        "description": "The original user request that needs clarification"
                    },
                    "unclear_aspects": {
                        "type": "string",
                        "description": "What aspects are unclear or need more information (e.g., 'location, budget, specific preferences')"
                    }
                },
                "required": ["user_request", "unclear_aspects"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_calendar_events",
            "description": "Get upcoming events from the user's Google Calendar. Shows meetings, appointments, and engagements. Use this when the user asks about their schedule, what's coming up, or their calendar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "time_range": {
                        "type": "string",
                        "description": "Time range to query (e.g., 'today', 'tomorrow', 'this week', 'next week', 'next 7 days')",
                        "enum": ["today", "tomorrow", "this week", "next week", "next 7 days", "next 30 days"]
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return (default: 10)",
                        "default": 10
                    }
                },
                "required": ["time_range"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_calendar_event",
            "description": "Create a new event on the user's Google Calendar. Use this to book meetings, appointments, or reminders at a specific date and time.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "Title/name of the event (e.g., 'Team Meeting', 'Doctor Appointment', 'Gym Session')"
                    },
                    "start_time": {
                        "type": "string",
                        "description": "Start date and time in ISO format (e.g., '2025-12-27T14:00:00') or natural format that can be parsed"
                    },
                    "end_time": {
                        "type": "string",
                        "description": "End date and time in ISO format (e.g., '2025-12-27T15:00:00') or natural format that can be parsed"
                    },
                    "description": {
                        "type": "string",
                        "description": "Optional description or notes about the event"
                    },
                    "location": {
                        "type": "string",
                        "description": "Optional location of the event"
                    }
                },
                "required": ["summary", "start_time", "end_time"]
            }
        }
    }
]
