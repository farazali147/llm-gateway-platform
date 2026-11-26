
package com.platform.admin.dto;

public record SystemHealthDto(
        String status,
        String database,
        String redis,
        String aiService,
        boolean ragLoaded,
        boolean llmConfigured
) {
}
