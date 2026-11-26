package com.platform.admin.dto;

public record UserUsageDto(
        String userId,
        String endpoint,
        long totalRequests,
        long allowedRequests,
        long deniedRequests,
        long creditsConsumed,
        long deniedCreditsAttempted
) {
}