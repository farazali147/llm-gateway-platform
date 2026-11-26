package com.platform.admin.dto;

import com.platform.user.model.Plan;
import jakarta.validation.constraints.NotNull;

public record UpdatePlanRequest(
        @NotNull Plan plan
) {
}