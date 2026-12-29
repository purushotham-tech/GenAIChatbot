
import { useEffect, useRef, useState } from "react";

import {
  Box,
  Typography,
  CircularProgress
} from "@mui/material";

import {
  logoutUser,
  getCurrentUser
} from "../services/authService";

import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";
import ChatSidebar from "./ChatSidebar";

import { sendChatMessage } from "../services/chatService";

import {
  getAllConversations,
  type Conversation
} from "../services/conversationService";

import api from "../services/api";

import type { ChatMessage as ChatMessageType } from "../types/chat";

const ChatWindow = () => {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(false);
  const [userName, setUserName] = useState("User");

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchConversations();
    fetchCurrentUser();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const fetchCurrentUser = async () => {
    try {
      const user = await getCurrentUser();
      setUserName(user.name);
    } catch (error) {
      console.error("Failed to fetch user details:", error);
    }
  };

  const fetchConversations = async () => {
    try {
      const response = await getAllConversations();
      setConversations(response.conversations);
    } catch (error) {
      console.error("Failed to fetch conversations:", error);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setConversationId(null);
  };

  const handleSelectConversation = async (id: string) => {
    setLoading(true);

    try {
      const response = await api.get(`/chat/${id}`);

      setConversationId(response.data.conversation_id);

      setMessages(
        response.data.messages.map((message: ChatMessageType) => ({
          role: message.role,
          content: message.content
        }))
      );
    } catch (error) {
      console.error("Failed to load conversation:", error);
    } finally {
      setLoading(false);
    }
  };

  // Delete conversation
  const handleDeleteConversation = async (id: string) => {
    try {
      await api.delete(`/chat/${id}`);

      setConversations((previousConversations) =>
        previousConversations.filter(
          (conversation) => conversation.conversation_id !== id
        )
      );

      if (conversationId === id) {
        setConversationId(null);
        setMessages([]);
      }
    } catch (error) {
      console.error("Failed to delete conversation:", error);
      alert("Failed to delete conversation. Please try again.");
    }
  };

  // Rename conversation
  const handleRenameConversation = async (
    id: string,
    title: string
  ) => {
    try {
      await api.patch(`/chat/${id}/title`, { title });

      setConversations((previousConversations) =>
        previousConversations.map((conversation) =>
          conversation.conversation_id === id
            ? { ...conversation, title }
            : conversation
        )
      );
    } catch (error) {
      console.error("Failed to rename conversation:", error);
      alert("Failed to rename conversation. Please try again.");
    }
  };

  const handleSendMessage = async (message: string) => {
    const userMessage: ChatMessageType = {
      role: "user",
      content: message
    };

    setMessages((previousMessages) => [
      ...previousMessages,
      userMessage
    ]);

    setLoading(true);

    try {
      const response = await sendChatMessage({
        message,
        conversation_id: conversationId
      });

      setConversationId(response.conversation_id);

      setMessages((previousMessages) => [
        ...previousMessages,
        {
          role: "assistant",
          content: response.response
        }
      ]);

      await fetchConversations();

    } catch (error) {
      console.error("Chat API error:", error);

      setMessages((previousMessages) => [
        ...previousMessages,
        {
          role: "assistant",
          content: "Something went wrong. Please try again."
        }
      ]);

    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await logoutUser();
      console.log("Logout successful");
    } catch (error) {
      console.error("Logout API error:", error);
    } finally {
      localStorage.removeItem("access_token");
      window.location.href = "/";
    }
  };

  return (
    <Box sx={{ display: "flex", height: "100%" }}>

      <ChatSidebar
        conversations={conversations}
        selectedConversationId={conversationId}
        userName={userName}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        onRenameConversation={handleRenameConversation}
        onLogout={handleLogout}
      />

      <Box sx={{ flex: 1, display: "flex", flexDirection: "column" }}>

        <Box sx={{ flex: 1, overflowY: "auto", p: 3 }}>

          {messages.length === 0 && (
            <Typography color="white" textAlign="center">
              Welcome! Start a conversation.
            </Typography>
          )}

          {messages.map((message, index) => (
            <ChatMessage key={index} message={message} />
          ))}

          {loading && (
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <CircularProgress size={18} />
              <Typography color="white">
                Thinking...
              </Typography>
            </Box>
          )}

          <div ref={messagesEndRef} />

        </Box>

        <ChatInput
          onSend={handleSendMessage}
          disabled={loading}
        />

      </Box>
    </Box>
  );
};

export default ChatWindow;
