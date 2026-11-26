package com.platform.chat;

import com.platform.chat.client.AIServiceClient;
import com.platform.chat.client.dto.AIChatRequest;
import com.platform.chat.client.dto.AIChatResponse;
import com.platform.chat.client.dto.AISourceDto;
import com.platform.chat.dto.ChatRequest;
import com.platform.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ChatServiceTest {

    @Mock
    private AIServiceClient aiServiceClient;

    @Test
    void generatesConversationIdWhenNoneProvided() {
        ChatService chatService = new ChatService(aiServiceClient);
        when(aiServiceClient.chat(any())).thenReturn(
                new AIChatResponse("answer", List.of(new AISourceDto("d1", "github", "T", 0.9)))
        );

        ChatResponse response = chatService.handleChat("user_1", new ChatRequest("hello", null));

        assertThat(response.conversationId()).isNotBlank();
        assertThat(response.answer()).isEqualTo("answer");
        assertThat(response.sources().get(0).docId()).isEqualTo("d1");
    }

    @Test
    void reusesProvidedConversationId() {
        ChatService chatService = new ChatService(aiServiceClient);
        when(aiServiceClient.chat(any())).thenReturn(new AIChatResponse("answer", List.of()));

        ChatResponse response = chatService.handleChat("user_1", new ChatRequest("hello", "conv_123"));

        assertThat(response.conversationId()).isEqualTo("conv_123");
    }

    @Test
    void passesUserIdAndConversationIdToAiService() {
        ChatService chatService = new ChatService(aiServiceClient);
        when(aiServiceClient.chat(any())).thenReturn(new AIChatResponse("answer", List.of()));

        chatService.handleChat("user_42", new ChatRequest("hi", "conv_5"));

        ArgumentCaptor<AIChatRequest> captor = ArgumentCaptor.forClass(AIChatRequest.class);
        verify(aiServiceClient).chat(captor.capture());
        assertThat(captor.getValue().userId()).isEqualTo("user_42");
        assertThat(captor.getValue().conversationId()).isEqualTo("conv_5");
    }
}