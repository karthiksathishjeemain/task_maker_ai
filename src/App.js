import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import Plugins from './Plugins';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [conversationHistory, setConversationHistory] = useState([]);
  const [ws, setWs] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [waitingForAnswer, setWaitingForAnswer] = useState(false);
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [showPlugins, setShowPlugins] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Function to render text with markdown-like formatting
  const renderFormattedText = (text) => {
    // Split by ** for bold text
    const parts = text.split(/(\*\*.*?\*\*)/g);
    
    return parts.map((part, index) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        // Remove ** and render as bold
        const boldText = part.slice(2, -2);
        return <strong key={index}>{boldText}</strong>;
      }
      return <span key={index}>{part}</span>;
    });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Connect to WebSocket
    const websocket = new WebSocket('ws://localhost:8000/ws');
    
    websocket.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };
    
    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log('Received:', data);
      
      if (data.type === 'status') {
        if (data.status === 'thinking') {
          setMessages(prev => [...prev, { 
            text: data.message, 
            sender: 'bot', 
            timestamp: new Date(), 
            isThinking: true 
          }]);
        }
      } else if (data.type === 'clarifying_question') {
        // Remove thinking message
        setMessages(prev => prev.filter(msg => !msg.isThinking));
        
        // Add clarifying question (without question number)
        const questionText = `❓ ${data.question}`;
        setMessages(prev => [...prev, { 
          text: questionText, 
          sender: 'bot', 
          timestamp: new Date(),
          isClarifying: true,
          options: data.options  // Add options if available
        }]);
        
        setCurrentQuestion(data);
        setWaitingForAnswer(true);
      } else if (data.type === 'action_status') {
        setMessages(prev => prev.filter(msg => !msg.isThinking));
        setMessages(prev => [...prev, { 
          text: `🔧 Executing: ${data.action.replace(/_/g, ' ')}...`, 
          sender: 'bot', 
          timestamp: new Date(),
          isAction: true
        }]);
      } else if (data.type === 'response') {
        // Remove all status messages
        setMessages(prev => prev.filter(msg => !msg.isThinking && !msg.isAction));
        
        // Add final response
        setMessages(prev => [...prev, { 
          text: data.response, 
          sender: 'bot', 
          timestamp: new Date(),
          actions: data.actions 
        }]);
        
        setWaitingForAnswer(false);
        setCurrentQuestion(null);
      } else if (data.type === 'error') {
        setMessages(prev => prev.filter(msg => !msg.isThinking && !msg.isAction));
        setMessages(prev => [...prev, { 
          text: `❌ Error: ${data.message}`, 
          sender: 'bot', 
          timestamp: new Date() 
        }]);
        setWaitingForAnswer(false);
        setCurrentQuestion(null);
      }
    };
    
    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
    };
    
    websocket.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };
    
    setWs(websocket);
    
    return () => {
      websocket.close();
    };
  }, []);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || !isConnected || !ws) return;

    const userMessage = input;
    setInput('');
    
    if (waitingForAnswer && currentQuestion) {
      // This is an answer to a clarifying question
      setMessages(prev => [...prev, { 
        text: userMessage, 
        sender: 'user', 
        timestamp: new Date(),
        isAnswer: true
      }]);
      
      ws.send(JSON.stringify({
        type: 'clarifying_answer',
        answer: userMessage
      }));
      
      setWaitingForAnswer(false);
    } else {
      // This is a new chat message
      setMessages(prev => [...prev, { 
        text: userMessage, 
        sender: 'user', 
        timestamp: new Date() 
      }]);
      
      ws.send(JSON.stringify({
        type: 'chat_message',
        message: userMessage
      }));
    }
  };

  const handleOptionClick = (option) => {
    if (!waitingForAnswer || !currentQuestion || !ws) return;
    
    // Add user's choice as a message
    setMessages(prev => [...prev, { 
      text: option, 
      sender: 'user', 
      timestamp: new Date(),
      isAnswer: true
    }]);
    
    ws.send(JSON.stringify({
      type: 'clarifying_answer',
      answer: option
    }));
    
    setWaitingForAnswer(false);
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <div className="header-left">
          <h2>Albus</h2>
          <p className="subtitle">
            I can perform end-to-end tasks for you!
            {isConnected ? 
              <span className="connection-status connected"> ● Connected</span> : 
              <span className="connection-status disconnected"> ● Disconnected</span>
            }
          </p>
        </div>
        <button 
          className="plugins-toggle-button"
          onClick={() => setShowPlugins(!showPlugins)}
          title="Plugins"
        >
          🔌 Plugins
        </button>
      </div>
      
      <div className="messages-container">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.sender} ${msg.isClarifying ? 'clarifying' : ''} ${msg.isAnswer ? 'answer' : ''}`}>
            <div className="message-bubble">
              {msg.text.split('\n').map((line, i) => (
                <React.Fragment key={i}>
                  {renderFormattedText(line)}
                  {i < msg.text.split('\n').length - 1 && <br />}
                </React.Fragment>
              ))}
              
              {/* Display option buttons for clarifying questions */}
              {msg.options && msg.options.length > 0 && waitingForAnswer && (
                <div className="options-container">
                  {msg.options.map((option, idx) => (
                    <button 
                      key={idx} 
                      className="option-button"
                      onClick={() => handleOptionClick(option)}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              )}
              
              {/* Display actions performed */}
              {msg.actions && msg.actions.length > 0 && (
                <div className="actions-section">
                  <div className="actions-header">🔧 Actions Performed:</div>
                  {msg.actions.map((action, idx) => (
                    <div key={idx} className="action-item">
                      <div className="action-name">
                        {idx + 1}. <strong>{action.action.replace(/_/g, ' ')}</strong>
                      </div>
                      <div className="action-args">
                        {Object.entries(action.arguments).map(([key, value]) => (
                          <span key={key} className="arg-badge">
                            {key}: {value}
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>
      
      <form className="input-container" onSubmit={handleSend}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            waitingForAnswer 
              ? "Please answer the question above..." 
              : "Try: 'Find restaurants near me', 'Plan a trip', 'Book a hotel'..."
          }
          className="message-input"
          disabled={!isConnected}
        />
        <button 
          type="submit" 
          className="send-button"
          disabled={!isConnected || !input.trim()}
        >
          {waitingForAnswer ? 'Answer' : 'Send'}
        </button>
      </form>
      
      <Plugins isOpen={showPlugins} onClose={() => setShowPlugins(false)} />
    </div>
  );
}

export default App;
