package com.platform.chat.client.dto;

import java.util.List;

public record AIFinding(
        String statement,
        List<String> evidence_ids,
        String basis
) {
}
