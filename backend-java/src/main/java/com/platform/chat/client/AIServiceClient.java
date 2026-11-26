package com.platform.chat.client;

import com.platform.chat.client.dto.AIChatRequest;
import com.platform.chat.client.dto.AIChatResponse;
import com.platform.chat.client.dto.AIAnalystRequest;
import com.platform.chat.client.dto.AIAnalystResponse;
import com.platform.chat.client.dto.AIInvestigatorRequest;
import com.platform.chat.client.dto.AIInvestigatorResponse;

public interface AIServiceClient {
    AIChatResponse chat(AIChatRequest request);

    AIInvestigatorResponse investigate(AIInvestigatorRequest request, String correlationId);

    AIAnalystResponse analyze(AIAnalystRequest request, String correlationId);
}