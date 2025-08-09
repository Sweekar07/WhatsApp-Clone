import { useState, useEffect, useMemo, useRef, useCallback } from 'react';
import './App.css';
import { fetchConversations, fetchChatMessages, sendChatMessage } from './api';
import { getSocket } from './sockets';
import type { Conversation, ChatMessage, MessageStatus } from './types';
import { formatDateLabel, formatTime } from './utils/date';
import { FiArrowLeft, FiMenu, FiMessageSquare, FiSend } from "react-icons/fi";

function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedChat, setSelectedChat] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isMobileView, setIsMobileView] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [newMessage, setNewMessage] = useState("");
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const socketRef = useRef(getSocket());

  // Fetch conversations on load
  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await fetchConversations();
        if (active) setConversations(data);
      } catch (error) {
        console.error('Error fetching conversations:', error);
      }
    };
    load();
    return () => { active = false; };
  }, []);

  // Scroll to bottom when messages change
  useEffect(() => {
    const smooth = window.innerWidth > 768 ? "smooth" : "auto";
    messagesEndRef.current?.scrollIntoView({ behavior: smooth });
  }, [messages]);

  // Socket listeners
  useEffect(() => {
    const socket = socketRef.current;

    const onConnect = () => {
      console.log("Connected to socket:", socket.id);
    };
    const onNewMessage = (message: ChatMessage) => {
      setMessages(prev => [...prev, message]);
    };

    socket.on("connect", onConnect);
    socket.on("new_message", onNewMessage);

    return () => {
      socket.off("connect", onConnect);
      socket.off("new_message", onNewMessage);
    };
  }, []);

  const groupedMessages = useMemo(() => {
    return messages.reduce((acc: Record<string, ChatMessage[]>, msg) => {
      const label = formatDateLabel(msg.timestamp);
      if (!acc[label]) acc[label] = [];
      acc[label].push(msg);
      return acc;
    }, {});
  }, [messages]);

  const getStatusIcon = (status: MessageStatus | undefined): string => {
    if (!status) return '✓';
    return status === 'sent' ? '✓' : '✓✓';
  };

  const openChat = useCallback(async (chat: Conversation) => {
    try {
      const data = await fetchChatMessages(chat.id);
      setMessages(data);

      // join room
      socketRef.current.emit("join_room", { room: chat.id });

      if (window.innerWidth <= 768) setIsMobileView(true);
      setSelectedChat(chat);
    } catch (error) {
      console.error("Error fetching chat messages:", error);
    }
  }, []);

  const onSendMessage = useCallback(async () => {
    if (!newMessage.trim() || !selectedChat) return;
    try {
      await sendChatMessage(selectedChat.id, messages.length, newMessage);
      setNewMessage("");
      // Reload messages to preserve original behavior
      openChat(selectedChat);
    } catch (error) {
      console.error("Error sending message:", error);
    }
  }, [newMessage, selectedChat, messages.length, openChat]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") onSendMessage();
  };

  const goBack = () => {
    setIsMobileView(false);
    setSelectedChat(null);
  };

  // New: toggle sidebar collapsed (desktop/tablet). On mobile, also ensure we go to list.
  const toggleSidebar = () => {
    // Mobile: hamburger should act as "back to list" if chat is open
    if (isMobileView && selectedChat) {
    goBack();
    return;
    }
    // Mobile on list: no collapse/expand, just keep full list visible
    if (isMobileView) {
    setIsSidebarCollapsed(false);
    return;
    }
    // Desktop/tablet: toggle collapse
    setIsSidebarCollapsed(prev => !prev);
  };

  // New: open chats list (same as back if a chat is open)
  const openChatsList = () => {
    // Always go to list if in a chat
    if (selectedChat) {
    goBack();
    return;
    }
    // If already on list:
    if (isMobileView) {
    // ensure not collapsed; sidebar is full-width list on mobile
    setIsSidebarCollapsed(false);
    } else {
    // on desktop, ensure expanded so the list is readable
    setIsSidebarCollapsed(false);
    }
  };

  return (
    <div className={`whatsapp-container ${isSidebarCollapsed ? "sidebar-collapsed" : ""} ${isMobileView && selectedChat ? "chat-open-mobile" : ""}`}>
      {/* Left toggle rail (always visible) */}
      <div className="left-rail">
        <button className="rail-btn" onClick={toggleSidebar} aria-label="Menu" title="Menu" >
        <FiMenu size={20} aria-hidden="true" />
        </button>
        <button className="rail-btn" onClick={openChatsList} aria-label="Chats" title="Chats" >
        <FiMessageSquare size={20} aria-hidden="true" />
        </button>
      </div>

      {/* Sidebar */}
      <div className={`sidebar ${isMobileView && selectedChat ? "hidden" : ""}`}>
        <div className="sidebar-header">
          <h2>Chats</h2>
          <button className="load-btn">New Chat</button>
        </div>
        <div className="conversations-list">
          {conversations.map((conv) => (
            <div
              key={conv.id}
              className={`conversation-item ${selectedChat?.wa_id === conv.wa_id ? "active" : ""}`}
              onClick={() => openChat(conv)}
            >
              <div className="contact-avatar">
                {conv.name.charAt(0).toUpperCase()}
              </div>
              <div className="contact-info">
                <div className="contact-name">{conv.name}</div>
                <div className="last-message">
                  {conv.text.length > 40 ? conv.text.substring(0, 40) + "..." : conv.text}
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
                <button className="back-btn" onClick={goBack} aria-label="Back" title="Back"><FiArrowLeft size={20} aria-hidden="true" /></button>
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
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                autoFocus={!!selectedChat}
              />
              <button 
                className="send-btn" 
                onClick={onSendMessage}
                disabled={!newMessage.trim()}
                aria-label="Send message"
                ><FiSend size={18} aria-hidden="true" /></button>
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
