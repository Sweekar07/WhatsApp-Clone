// import { useState } from 'react'
// import reactLogo from './assets/react.svg'
// import viteLogo from '/vite.svg'
// import './App.css'

// function App() {
//   const [count, setCount] = useState(0)

//   return (
//     <>
//       <div>
//         <a href="https://vite.dev" target="_blank">
//           <img src={viteLogo} className="logo" alt="Vite logo" />
//         </a>
//         <a href="https://react.dev" target="_blank">
//           <img src={reactLogo} className="logo react" alt="React logo" />
//         </a>
//       </div>
//       <h1>Vite + React</h1>
//       <div className="card">
//         <button onClick={() => setCount((count) => count + 1)}>
//           count is {count}
//         </button>
//         <p>
//           Edit <code>src/App.tsx</code> and save to test HMR
//         </p>
//       </div>
//       <p className="read-the-docs">
//         Click on the Vite and React logos to learn more
//       </p>
//     </>
//   )
// }

// export default App




// using fetch
// import PingButton from "./PingButton"

// function App() {
//   return (
//     <div>
//       <h1>WhatsApp Clone</h1>
//       <PingButton />
//     </div>
//   );
// }

// export default App


import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { io } from "socket.io-client";
import { format, isToday, isYesterday, differenceInCalendarDays } from 'date-fns';
import './App.css';

const API_BASE_URL = import.meta.env.REACT_APP_API_URL || 'http://localhost:8000';

interface Conversation {
  id: string;
  name: string;
  timestamp: string;
  text: string;
  wa_id: string;
  phone_no: string,
  status?: 'sent' | 'delivered' | 'read';
}

interface ChatMessage {
  id: string;
  from: string;
  text: string;
  timestamp: number;
  type: "incoming" | "outgoing";
  status?: 'sent' | 'delivered' | 'read';
}

function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedChat, setSelectedChat] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isMobileView, setIsMobileView] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const [newMessage, setNewMessage] = useState("");

  // Fetch conversations on load
  useEffect(() => {
    const fetchConversations = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/conversations`);
        setConversations(response.data);
      } catch (error) {
        console.error('Error fetching conversations:', error);
      }
    };
    fetchConversations();
  }, []);

  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages]);

  useEffect(() => {
    socket.on("connect", () => {
      console.log("Connected to socket:", socket.id);
    });

    socket.on("new_message", (message) => {
      console.log("New message received:", message);
      setMessages((prev) => [...prev, message]);
    });

    return () => {
      socket.off("new_message");
    };
  }, []);

  const socket = io(API_BASE_URL, {
    transports: ["websocket", "polling"],
    withCredentials: true
  });

  // Helper to format date label
  const formatDateLabel = (timestamp: number) => {
    const date = new Date(timestamp * 1000);
    if (isToday(date)) return "Today";
    if (isYesterday(date)) return "Yesterday";

    const daysDiff = differenceInCalendarDays(new Date(), date);
    if (daysDiff < 7) {
      return format(date, 'EEEE'); // Monday, Tuesday...
    }
    return format(date, 'd MMMM yyyy'); // 31 July 2025
  };

  // Group messages by date
  const groupedMessages = messages.reduce((acc: Record<string, ChatMessage[]>, msg) => {
    const label = formatDateLabel(msg.timestamp);
    if (!acc[label]) acc[label] = [];
    acc[label].push(msg);
    return acc;
  }, {});

  const formatTime = (timestamp?: string): string => {
    try {
      if (!timestamp) return '';
      const date = new Date(parseInt(timestamp) * 1000);
      // return format(date, 'dd/MM/yyyy');
      return format(date, 'HH:mm');
    } catch {
      return '';
    }
  };

  type MessageStatus = 'sent' | 'delivered' | 'read';
  const getStatusIcon = (status: MessageStatus | undefined): string => {
    if (!status) return '';
    return status === 'sent' ? '✓' : '✓✓';
  };

  const openChat = async (chat: Conversation) => {
    try {
      // Fetch messages for the selected chat
      const res = await axios.get<ChatMessage[]>(`${API_BASE_URL}/conversations/${chat.id}`);
      setMessages(res.data);

      // Join chat room for socket
      socket.emit("join_room", { room: chat.id });

      // If mobile, switch to chat view
      if (window.innerWidth <= 768) {
        setIsMobileView(true);
      }

      // Optionally store selected chat
      setSelectedChat(chat);
    } catch (error) {
      console.error("Error fetching chat messages:", error);
    }
  };

  const sendMessage = async () => {
    if (!newMessage.trim() || !selectedChat) return;

    try {
      await axios.post(`${API_BASE_URL}/conversations/${selectedChat.id}/send`, {
        message_length: messages.length,
        text: newMessage
      });
      
      setNewMessage("");
      // refresh messages after sending
      openChat(selectedChat);
    } catch (err) {
      console.error("Error sending message:", err);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      sendMessage();
    }
  };

  const goBack = () => {
    setIsMobileView(false);
    setSelectedChat(null);
  };

  return (
    <div className="whatsapp-container">
      {/* Sidebar */}
      <div className={`sidebar ${isMobileView ? "hidden" : ""}`}>
        <div className="sidebar-header">
          <h2>Chats</h2>
          <button className="load-btn">New Chat</button>
        </div>
        <div className="conversations-list">
          {conversations.map((conv) => (
            <div
              key={conv.wa_id}
              className={`conversation-item ${
                selectedChat?.wa_id === conv.wa_id ? "active" : ""
              }`}
              onClick={() => openChat(conv)}
            >
              <div className="contact-avatar">
                {conv.name.charAt(0).toUpperCase()}
              </div>
              <div className="contact-info">
                <div className="contact-name">{conv.name}</div>
                <div className="last-message">
                  {conv.text.length > 40
                    ? conv.text.substring(0, 40) + "..."
                    : conv.text}
                </div>
              </div>
              <div>
                <div className="message-time">{formatTime(conv.timestamp)}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Area */}
      <div className="chat-area">
        {selectedChat ? (
          <>
            <div className="chat-header">
              {isMobileView && (
                <button className="back-btn" onClick={goBack}>
                  ←
                </button>
              )}
              <div className="contact-avatar">
                {selectedChat.name.charAt(0).toUpperCase()}
              </div>
              <div className="contact-details">
                <div className="contact-name">{selectedChat.name}</div>
                <div className="contact-number">{selectedChat.phone_no}</div>
              </div>
            </div>

            <div className="messages-container">
              {Object.entries(groupedMessages).map(([dateLabel, msgs]) => (
                <div key={dateLabel}>
                  <div className="date-separator">{dateLabel}</div>
                  {msgs.map((msg) => (
                    <div key={msg.id} className={`message ${msg.type}`}>
                      <div className="message-content">
                        <span className='message-text'>{msg.text}</span>
                        <span className="message-time">
                          {formatTime(msg.timestamp.toString())}
                          {msg.type === "outgoing" && (
                            <span className={`message-status ${msg.status}`}>
                              {getStatusIcon(msg.status)}
                            </span>
                          )}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>

            <div className="message-input-container">
              <input
                type="text"
                placeholder="Type a message"
                className="message-input"
                value={newMessage}
                onChange={(e) => setNewMessage(e.target.value)}
                onKeyDown={handleKeyDown}
              />
              <button className="send-btn" onClick={sendMessage}>➤</button>
            </div>
          </>
        ) : (
          <div className="no-chat no-chat-selected">
            <h3>Select a conversation to start messaging</h3>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;