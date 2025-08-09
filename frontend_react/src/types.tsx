export type MessageStatus = 'sent' | 'delivered' | 'read';

export interface Conversation {
  id: string;
  name: string;
  timestamp: string;
  text: string;
  wa_id: string;
  phone_no: string;
  status?: MessageStatus;
}

export interface ChatMessage {
  id: string;
  from: string;
  text: string;
  timestamp: number;
  type: "incoming" | "outgoing";
  status?: MessageStatus;
  status_timestamp?: number;
}
