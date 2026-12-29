
export interface ChatRequest {
  message: string;
  conversation_id: number | null;
}

export interface ChatResponse {
  conversation_id: string;
  response: string;
  status: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}
