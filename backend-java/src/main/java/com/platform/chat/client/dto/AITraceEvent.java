package com.platform.chat.client.dto;

import java.time.OffsetDateTime;

public record AITraceEvent(
        String step,
        OffsetDateTime timestamp,
        String detail
) {
}
