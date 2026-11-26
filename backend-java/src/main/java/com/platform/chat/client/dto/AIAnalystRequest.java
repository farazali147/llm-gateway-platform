package com.platform.chat.client.dto;

public record AIAnalystRequest(
        String question,
        AIInvestigatorResponse investigatorReport,
        String correlationId
) {
}
