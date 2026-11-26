package com.platform.chat.client.dto;

import java.util.List;

public record AIInvestigatorResponse(
        String run_id,
        String question,
        String status,
        String summary,
        List<AIFinding> findings,
        List<AIEvidenceItem> evidence,
        List<String> evidence_gaps,
        int iterations_used,
        int tool_calls_used,
        int model_calls_used,
        List<AITraceEvent> trace,
        List<String> limitations
) {
}
