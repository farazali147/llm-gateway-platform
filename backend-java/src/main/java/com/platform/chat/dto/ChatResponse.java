package com.platform.chat.dto;

import java.util.List;

public record ChatResponse(
        String requestId,
        String conversationId,
        String messageId,
        String answer,
        List<SourceDto> sources
) {}