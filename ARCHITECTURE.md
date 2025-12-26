# Clarifier Tool - Technical Architecture

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (React)                     │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  WebSocket Client (ws://localhost:8000/ws)           │  │
│  │  - Maintains persistent connection                   │  │
│  │  - Sends: chat_message, clarifying_answer            │  │
│  │  - Receives: clarifying_question, status, response   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  UI State Management                                  │  │
│  │  - messages: array of chat messages                  │  │
│  │  - waitingForAnswer: boolean flag                    │  │
│  │  - currentQuestion: current clarifying question      │  │
│  │  - isConnected: WebSocket connection status          │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ WebSocket
                              │
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  WebSocket Endpoint (/ws)                             │  │
│  │  - Accepts WebSocket connections                      │  │
│  │  - Manages conversation flow                          │  │
│  │  - Coordinates tool execution                         │  │
│  └──────────────────────────────────────────────────────┘  │
│                              │                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  LLM Integration (OpenRouter API)                     │  │
│  │  - Function calling with tools                        │  │
│  │  - Decides when to use clarifier                      │  │
│  │  - Generates clarifying questions                     │  │
│  └──────────────────────────────────────────────────────┘  │
│                              │                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Tool Execution Layer                                 │  │
│  │  - execute_tool() function                            │  │
│  │  - Clarifier tool handler                             │  │
│  │  - Other tools (search, weather, etc.)                │  │
│  └──────────────────────────────────────────────────────┘  │
│                              │                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Clarifier Question Generator                         │  │
│  │  - generate_clarifying_questions()                    │  │
│  │  - LLM call to generate 2-4 questions                │  │
│  │  - JSON parsing and fallback handling                │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Communication Flow

### 1. Initial User Message
```
Frontend                          Backend
   │                                 │
   ├─── chat_message ──────────────>│
   │    { message: "I want food" }  │
   │                                 ├─── Sends to LLM
   │<──── status ───────────────────┤
   │    { status: "thinking" }      │
```

### 2. LLM Decides to Use Clarifier
```
Backend                           LLM (OpenRouter)
   │                                 │
   ├─── Send message with tools ───>│
   │                                 │
   │<──── tool_call: clarifier ─────┤
   │     { user_request: "...",     │
   │       unclear_aspects: "..." } │
```

### 3. Generate Questions
```
Backend
   │
   ├─── generate_clarifying_questions()
   │    │
   │    ├─── LLM API call (question generation)
   │    │
   │    └─── Returns: ["Q1?", "Q2?", "Q3?"]
```

### 4. Ask Questions One-by-One
```
Backend                          Frontend
   │                                │
   ├─── clarifying_question ──────>│
   │    { question: "Q1?",          │
   │      question_number: 1,       │
   │      total_questions: 3 }      │
   │                                ├─── Display Q1
   │                                ├─── Wait for user
   │<──── clarifying_answer ────────┤
   │    { answer: "A1" }            │
   │                                │
   ├─── clarifying_question ──────>│
   │    { question: "Q2?", ... }    │
   │                                ├─── Display Q2
   │<──── clarifying_answer ────────┤
   │    { answer: "A2" }            │
   │                                │
   └─── (repeat for all questions) │
```

### 5. Continue with Full Context
```
Backend                          LLM
   │                                │
   ├─── Add clarifications ────────>│
   │    to tool result              │
   │                                │
   │<──── Continue processing ──────┤
   │                                │
   └─── Final response with actions│
```

## Key Components

### Backend: `execute_tool()` Function
```python
async def execute_tool(tool_name: str, 
                      arguments: Dict[str, Any], 
                      websocket: Optional[WebSocket] = None) -> str:
    if tool_name == "clarifier":
        # Generate questions
        questions = await generate_clarifying_questions(...)
        
        if websocket:
            answers = []
            # Ask each question
            for i, question in enumerate(questions):
                await websocket.send_json({
                    "type": "clarifying_question",
                    "question": question,
                    ...
                })
                
                # Wait for answer
                response = await websocket.receive_json()
                answers.append(response["answer"])
            
            # Return formatted clarifications
            return "Clarification complete..."
```

### Backend: `generate_clarifying_questions()`
```python
async def generate_clarifying_questions(
    user_request: str, 
    unclear_aspects: str
) -> List[str]:
    # Call LLM to generate questions
    response = await client.post(OPENROUTER_URL, json={
        "model": "...",
        "messages": [
            {"role": "system", "content": "Generate questions..."},
            {"role": "user", "content": f"Request: {user_request}..."}
        ]
    })
    
    # Parse JSON array of questions
    questions = json.loads(response_content)
    return questions[:4]  # Limit to 4 questions
```

### Frontend: WebSocket Message Handler
```javascript
websocket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'clarifying_question') {
        // Display question with special styling
        setMessages(prev => [...prev, {
            text: `❓ Question ${data.question_number}/${data.total_questions}: ${data.question}`,
            isClarifying: true
        }]);
        
        // Enable answer mode
        setWaitingForAnswer(true);
        setCurrentQuestion(data);
    }
};
```

### Frontend: Send Handler with Answer Mode
```javascript
const handleSend = (e) => {
    e.preventDefault();
    
    if (waitingForAnswer) {
        // Send as answer to clarifying question
        ws.send(JSON.stringify({
            type: 'clarifying_answer',
            answer: input
        }));
        setWaitingForAnswer(false);
    } else {
        // Send as new chat message
        ws.send(JSON.stringify({
            type: 'chat_message',
            message: input
        }));
    }
};
```

## Data Structures

### Message Types (Frontend State)
```javascript
{
    text: string,              // Message content
    sender: 'user' | 'bot',    // Who sent it
    timestamp: Date,           // When sent
    isClarifying?: boolean,    // Is this a clarifying question?
    isAnswer?: boolean,        // Is this an answer to a question?
    isThinking?: boolean,      // Is this a thinking status?
    isAction?: boolean,        // Is this an action status?
    actions?: Array            // Actions performed (if any)
}
```

### WebSocket Message Formats

**Chat Message (Frontend → Backend)**
```json
{
    "type": "chat_message",
    "message": "user's message"
}
```

**Clarifying Answer (Frontend → Backend)**
```json
{
    "type": "clarifying_answer",
    "answer": "user's answer"
}
```

**Clarifying Question (Backend → Frontend)**
```json
{
    "type": "clarifying_question",
    "question": "What type of cuisine?",
    "question_number": 1,
    "total_questions": 3
}
```

**Final Response (Backend → Frontend)**
```json
{
    "type": "response",
    "response": "Here's what I found...",
    "actions": [
        {
            "action": "search_web",
            "arguments": {"query": "..."},
            "result": "..."
        }
    ]
}
```

## Error Handling

### Connection Errors
- Frontend detects disconnect and updates UI
- Shows "Disconnected" status in header
- Disables input when not connected
- Automatically reconnects on page refresh

### Question Generation Errors
- Fallback to generic questions if LLM call fails
- Parse errors handled with text extraction fallback
- Minimum 2 questions always generated

### WebSocket Errors
- Try-catch blocks around websocket operations
- Error messages sent through WebSocket
- Frontend displays errors in chat

## Performance Considerations

1. **Sequential Questions**: Questions asked one at a time to avoid overwhelming user
2. **Connection Reuse**: Single persistent WebSocket connection
3. **Message Batching**: Status updates sent immediately for responsiveness
4. **Timeout Handling**: LLM calls have 20-30 second timeouts
5. **Question Limit**: Maximum 4 questions to keep interaction brief

## Security Considerations

1. **CORS**: Configured to allow only localhost:3000
2. **Input Validation**: All user inputs validated before processing
3. **API Keys**: Stored in .env file, not committed to repo
4. **WebSocket Auth**: Can add authentication token in future
5. **Rate Limiting**: Consider adding rate limits for production
