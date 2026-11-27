package com.platform.agent.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record ResearchRequest(
        @NotBlank(message = "question must not be blank")
        @Size(max = 2_000, message = "question must not exceed 2000 characters")
        String question,

        @Size(max = 256, message = "correlationId must not exceed 256 characters")
        String correlationId
) {
}
