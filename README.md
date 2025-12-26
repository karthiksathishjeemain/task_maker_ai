# AI Agentic Assistant with Clarifier

A web-based chat assistant with a React frontend and FastAPI backend. It supports real-time WebSocket communication, tool-based function calling, and an interactive clarifier that asks follow-up questions one at a time when user requests are ambiguous.

## Features

- Real-time chat over WebSockets between React and FastAPI
- Clarifier tool that asks sequential, context-aware questions
- Tooling for weather, web search, calculations, travel planning, email, and simulated calls/messages
- End-to-end multi-step task execution

## Quick Start

### Backend

1. From the project root:
```bash
cd backend
source myenv/bin/activate
pip install -r requirements.txt
```
2. Create `backend/.env` with required keys (at minimum `OPENROUTER_API_KEY`).
3. Start the backend:
```bash
python main.py
```

### Frontend

From the project root:
```bash
npm install
npm start
```

Frontend: `http://localhost:3000`  ·  Backend: `http://localhost:8000` (WebSocket: `ws://localhost:8000/ws`).

## Usage

- Clear queries (no clarification): for example, "What is the weather in Tokyo?"
- Ambiguous queries (triggers clarifier): for example, "I want food" or "Plan a trip".
- Complex workflows: for example, "Plan a 5-day trip to Paris" or "Find Italian restaurants and email me the list".

## License

MIT
