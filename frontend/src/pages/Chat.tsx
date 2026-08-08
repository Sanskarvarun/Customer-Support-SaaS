import { useState, useEffect, useCallback } from 'react';
import { Sidebar } from '../components/common/Sidebar';
import { ChatWindow } from '../components/chat/ChatWindow';
import { Conversation, Message, CitationSource, ChatResponse } from '../types';
import { chatService } from '../services/chat';

interface LocalMessage extends Message {
  citations?: CitationSource[];
}

export function Chat() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<number | undefined>();
  const [messages, setMessages] = useState<LocalMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isNewConversation, setIsNewConversation] = useState(true);

  // Load conversation list
  useEffect(() => {
    chatService.listConversations().then(setConversations).catch(() => {});
  }, []);

  // Load messages for active conversation
  useEffect(() => {
    if (activeConversationId) {
      chatService.getMessages(activeConversationId).then(msgs => {
        setMessages(msgs.map(m => ({ ...m, citations: undefined })));
      }).catch(() => {});
    }
  }, [activeConversationId]);

  const handleNewConversation = () => {
    setActiveConversationId(undefined);
    setMessages([]);
    setError(null);
    setIsNewConversation(true);
  };

  const handleSelectConversation = async (id: number) => {
    setActiveConversationId(id);
    setIsNewConversation(false);
    setError(null);
  };

  const handleSend = async (text: string): Promise<ChatResponse | void> => {
    setIsLoading(true);
    setError(null);

    // Optimistically add user message
    const tempUserMsg: LocalMessage = {
      id: Date.now(),
      conversation_id: activeConversationId ?? -1,
      sender: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMsg]);

    try {
      const response = await chatService.sendMessage({
        message: text,
        conversation_id: activeConversationId,
      });

      // Update conversation ID if new
      if (!activeConversationId) {
        setActiveConversationId(response.conversation_id);
        setIsNewConversation(false);
      }

      // Add AI response
      const aiMsg: LocalMessage = {
        id: response.message_id,
        conversation_id: response.conversation_id,
        sender: 'assistant',
        content: response.message,
        category: response.category,
        sentiment: response.sentiment,
        created_at: new Date().toISOString(),
        citations: response.citations,
      };
      setMessages(prev => [...prev, aiMsg]);

      // Refresh conversation list to show new/updated title
      chatService.listConversations().then(setConversations).catch(() => {});

      return response;
    } catch (err: any) {
      // Remove optimistic user message on error
      setMessages(prev => prev.filter(m => m.id !== tempUserMsg.id));
      setError(
        err?.response?.data?.detail ||
        'Failed to send message. Please check your connection and try again.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        onNewConversation={handleNewConversation}
        onSelectConversation={handleSelectConversation}
      />
      <main className="flex-1 overflow-hidden">
        <ChatWindow
          messages={messages}
          onSend={handleSend}
          isLoading={isLoading}
          error={error}
          onRetry={() => setError(null)}
          isNewConversation={isNewConversation}
        />
      </main>
    </div>
  );
}
