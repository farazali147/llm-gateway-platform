package com.platform.admin.dto;

public record UserPlanDto(
        String email,
        String role,
        String plan
) {
}