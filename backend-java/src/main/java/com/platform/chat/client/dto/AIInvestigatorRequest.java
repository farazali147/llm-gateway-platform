package com.platform.chat.client.dto;

public record AIInvestigatorRequest(
        String question,
        String correlationId
) {
}
