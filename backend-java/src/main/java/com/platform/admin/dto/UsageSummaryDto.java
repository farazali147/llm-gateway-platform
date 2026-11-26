package com.platform.admin.dto;

public record UsageSummaryDto(
        long totalRequests,
        long allowedRequests,
        long deniedRequests,
        long creditsConsumed,
        long deniedCreditsAttempted
) {
}