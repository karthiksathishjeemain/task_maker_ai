import React, { useState, useEffect } from 'react';
import './Plugins.css';

function Plugins({ isOpen, onClose }) {
  const [calendarStatus, setCalendarStatus] = useState({
    connected: false,
    email: null,
    loading: true
  });

  useEffect(() => {
    if (isOpen) {
      checkCalendarStatus();
    }
  }, [isOpen]);

  const checkCalendarStatus = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/plugins/google-calendar/status');
      const data = await response.json();
      setCalendarStatus({
        connected: data.connected,
        email: data.email || null,
        loading: false
      });
    } catch (error) {
      console.error('Error checking calendar status:', error);
      setCalendarStatus({
        connected: false,
        email: null,
        loading: false
      });
    }
  };

  const handleConnect = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/plugins/google-calendar/auth');
      const data = await response.json();
      
      if (data.auth_url) {
        // Open OAuth URL in a new window
        const width = 600;
        const height = 700;
        const left = (window.screen.width / 2) - (width / 2);
        const top = (window.screen.height / 2) - (height / 2);
        
        const authWindow = window.open(
          data.auth_url,
          'Google Calendar Authorization',
          `width=${width},height=${height},left=${left},top=${top}`
        );

        // Poll for window closure and check status
        const pollTimer = setInterval(() => {
          if (authWindow.closed) {
            clearInterval(pollTimer);
            checkCalendarStatus();
          }
        }, 500);
      }
    } catch (error) {
      console.error('Error initiating OAuth:', error);
      alert('Failed to start authorization. Please try again.');
    }
  };

  const handleDisconnect = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/plugins/google-calendar/disconnect', {
        method: 'POST'
      });
      
      if (response.ok) {
        setCalendarStatus({
          connected: false,
          email: null,
          loading: false
        });
      }
    } catch (error) {
      console.error('Error disconnecting calendar:', error);
      alert('Failed to disconnect. Please try again.');
    }
  };

  if (!isOpen) return null;

  return (
    <>
      <div className="plugins-overlay" onClick={onClose}></div>
      <div className="plugins-drawer">
        <div className="plugins-header">
          <h2>🔌 Plugins</h2>
          <button className="close-button" onClick={onClose}>✕</button>
        </div>
        
        <div className="plugins-content">
          <div className="plugin-card">
            <div className="plugin-icon">📅</div>
            <div className="plugin-info">
              <h3>Google Calendar</h3>
              <p className="plugin-description">
                View your engagements and book events through natural conversation.
              </p>
              
              {calendarStatus.loading ? (
                <div className="plugin-status loading">
                  <span className="status-dot"></span>
                  Checking connection...
                </div>
              ) : calendarStatus.connected ? (
                <div className="plugin-status connected">
                  <span className="status-dot"></span>
                  Connected as {calendarStatus.email}
                </div>
              ) : (
                <div className="plugin-status disconnected">
                  <span className="status-dot"></span>
                  Not connected
                </div>
              )}
              
              <div className="plugin-actions">
                {calendarStatus.connected ? (
                  <button 
                    className="plugin-button disconnect"
                    onClick={handleDisconnect}
                  >
                    Disconnect
                  </button>
                ) : (
                  <button 
                    className="plugin-button connect"
                    onClick={handleConnect}
                    disabled={calendarStatus.loading}
                  >
                    Connect with Google
                  </button>
                )}
              </div>
              
              {calendarStatus.connected && (
                <div className="plugin-capabilities">
                  <strong>What you can do:</strong>
                  <ul>
                    <li>Ask "What's on my calendar today?"</li>
                    <li>Say "Book a meeting tomorrow at 2pm"</li>
                    <li>Request "Show my upcoming events"</li>
                  </ul>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

export default Plugins;
