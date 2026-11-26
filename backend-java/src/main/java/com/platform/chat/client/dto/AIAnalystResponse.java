package com.platform.chat.client.dto;

import java.util.List;

public record AIAnalystResponse(
        String run_id,
        String investigator_run_id,
        String question,
        String status,
        String answer,
        List<AIKeyPoint> key_points,
        List<AICitation> citations,
        List<String> evidence_gaps,
        List<String> limitations,
        int model_calls_used,
        int duration_ms,
        List<AITraceEvent> trace
) {
}
