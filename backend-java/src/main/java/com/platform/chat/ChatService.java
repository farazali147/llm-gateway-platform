package com.platform.chat;

import com.platform.chat.client.AIServiceClient;
import com.platform.chat.client.dto.AIChatRequest;
import com.platform.chat.client.dto.AIChatResponse;
import com.platform.chat.dto.ChatRequest;
import com.platform.chat.dto.ChatResponse;
import com.platform.chat.dto.SourceDto;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.UUID;

@Service
public class ChatService {

    private final AIServiceClient aiServiceClient;

    public ChatService(AIServiceClient aiServiceClient) {
        this.aiServiceClient = aiServiceClient;
    }

    public ChatResponse handleChat(String userId, ChatRequest request) {
        String conversationId = request.conversationId() != null
                ? request.conversationId()
                : UUID.randomUUID().toString();

        AIChatResponse aiResponse = aiServiceClient.chat(
                new AIChatRequest(userId, conversationId, request.message())
        );

        List<SourceDto> sources = aiResponse.sources().stream()
                .map(s -> new SourceDto(s.docId(), s.sourceType(), s.title(), s.relevance()))
                .toList();

        return new ChatResponse(
                UUID.randomUUID().toString(),
                conversationId,
                UUID.randomUUID().toString(),
                aiResponse.answer(),
                sources
        );
    }
}