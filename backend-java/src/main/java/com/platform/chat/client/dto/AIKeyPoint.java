package com.platform.chat.client.dto;

import java.util.List;

public record AIKeyPoint(
        String statement,
        String basis,
        List<String> evidence_ids
) {
}
