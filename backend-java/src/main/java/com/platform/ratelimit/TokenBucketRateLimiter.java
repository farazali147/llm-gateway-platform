package com.platform.ratelimit;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.RedisScript;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class TokenBucketRateLimiter {

    private final StringRedisTemplate redisTemplate;
    private final RedisScript<List> tokenBucketScript;
    private final RateLimitProperties properties;

    public TokenBucketRateLimiter(
            StringRedisTemplate redisTemplate,
            RedisScript<List> tokenBucketScript,
            RateLimitProperties properties
    ) {
        this.redisTemplate = redisTemplate;
        this.tokenBucketScript = tokenBucketScript;
        this.properties = properties;
    }

    public RateLimitResult tryConsume(
            String userId,
            int cost,
            double capacity
    ) {
        if (userId == null || userId.isBlank()) {
            throw new IllegalArgumentException("User ID is required");
        }

        if (cost < 0) {
            throw new IllegalArgumentException("Cost cannot be negative");
        }

        if (!Double.isFinite(capacity) || capacity <= 0) {
            throw new IllegalArgumentException("Capacity must be positive");
        }

        String key = "ratelimit:%s".formatted(userId);
        long nowSeconds = System.currentTimeMillis() / 1000;

        List<?> result = redisTemplate.execute(
                tokenBucketScript,
                List.of(key),
                String.valueOf(capacity),
                String.valueOf(properties.refillPerSecond()),
                String.valueOf(cost),
                String.valueOf(nowSeconds)
        );

        if (result == null || result.size() < 2) {
            throw new IllegalStateException(
                    "Redis token bucket script returned an invalid result"
            );
        }

        // Redis/Lua may return the allowed flag as a number or string.
        boolean allowed = "1".equals(String.valueOf(result.get(0)));
        double remaining = Double.parseDouble(
                String.valueOf(result.get(1))
        );

        return new RateLimitResult(allowed, remaining);
    }

    /**
     * Compatibility overload. New request-processing code should pass
     * the capacity resolved from the user's plan.
     */
    public RateLimitResult tryConsume(String userId, int cost) {
        return tryConsume(userId, cost, properties.capacity());
    }

    /**
     * Reads/refills the bucket without consuming credits.
     */
    public double peekRemaining(String userId, double capacity) {
        return tryConsume(userId, 0, capacity).remainingCredits();
    }

    public double peekRemaining(String userId) {
        return peekRemaining(userId, properties.capacity());
    }
}