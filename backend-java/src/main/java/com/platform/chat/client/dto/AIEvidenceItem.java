package com.platform.chat.client.dto;

public record AIEvidenceItem(
        String evidence_id,
        String doc_id,
        String chunk_id,
        String source_type,
        String title,
        String snippet
) {
}
