
package com.platform.chat.client.dto;

public record AIHealthResponse(
        String status,
        boolean ragLoaded,
        boolean llmConfigured
) {
}
