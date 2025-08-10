import axios from "axios";
import type { Conversation, ChatMessage } from "./types";

const API_BASE_URL = import.meta.env.REACT_APP_API_URL || "https://whatsapp-backend-latest-kryq.onrender.com";

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
});

export const fetchConversations = async (): Promise<Conversation[]> => {
  const { data } = await api.get<Conversation[]>("/conversations");
  return data;
};

export const fetchChatMessages = async (chatId: string): Promise<ChatMessage[]> => {
  const { data } = await api.get<ChatMessage[]>(`/conversations/${chatId}`);
  return data;
};

export const sendChatMessage = async (chatId: string, message_length: number, text: string): Promise<void> => {
  await api.post(`/conversations/${chatId}/send`, { message_length, text });
};

export { API_BASE_URL };
