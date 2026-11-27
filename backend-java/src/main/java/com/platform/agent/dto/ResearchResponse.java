package com.platform.agent.dto;

import java.util.List;

public record ResearchResponse(
        String correlationId,
        String question,
        String status,
        String answer,
        List<ResearchKeyPoint> keyPoints,
        List<ResearchCitation> citations,
        List<String> evidenceGaps,
        List<String> limitations,
        String investigatorRunId,
        int investigatorIterations,
        int investigatorToolCalls,
        int investigatorModelCalls,
        int analystModelCalls,
        Integer investigatorDurationMs,
        int analystDurationMs,
        long totalDurationMs
) {
}
