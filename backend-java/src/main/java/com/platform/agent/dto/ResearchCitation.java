package com.platform.agent.dto;

public record ResearchCitation(
        String evidenceId,
        String docId,
        String chunkId,
        String sourceType,
        String title
) {
}
