package com.platform.ratelimit;

public record RateLimitResult(boolean allowed, double remainingCredits) {}