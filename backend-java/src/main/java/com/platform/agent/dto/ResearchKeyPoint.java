package com.platform.agent.dto;

import java.util.List;

public record ResearchKeyPoint(
        String statement,
        String basis,
        List<String> evidenceIds
) {
}
