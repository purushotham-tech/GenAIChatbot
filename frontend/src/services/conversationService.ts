import api from "./api";

export interface Conversation {
  conversation_id: string;
  title: string;
  updated_at: string | null;
}

export interface ConversationListResponse {
  conversations: Conversation[];
}

export const getAllConversations = async (): Promise<ConversationListResponse> => {
  const response = await api.get<ConversationListResponse>(
    "/conversations"
  );

  return response.data;
};