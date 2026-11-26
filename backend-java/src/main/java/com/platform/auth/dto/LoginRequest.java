package com.platform.auth.dto;

import jakarta.validation.constraints.NotBlank;

/**
 * Represents a login request.
 *
 * @param email The user's email address. Must not be blank.
 * @param password The user's password. Must not be blank.
 */
public record LoginRequest(@NotBlank String email, @NotBlank String password) {}
