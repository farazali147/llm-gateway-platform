package com.platform.ratelimit;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.RedisScript;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TokenBucketRateLimiterTest {

    @Mock
    private StringRedisTemplate redisTemplate;

    @Mock
    private RedisScript<List> tokenBucketScript;

    private final RateLimitProperties properties =
            new RateLimitProperties(
                    200,
                    200.0 / 86400,
                    Map.of()
            );

    @Test
    void allowsRequestWhenScriptReturnsAllowed() {

        when(redisTemplate.execute(
                any(RedisScript.class),
                anyList(),
                anyString(),
                anyString(),
                anyString(),
                anyString()
        )).thenReturn(List.of("1", "198.0"));

        TokenBucketRateLimiter limiter =
                new TokenBucketRateLimiter(
                        redisTemplate,
                        tokenBucketScript,
                        properties
                );

        RateLimitResult result =
                limiter.tryConsume("user_1", 2);

        assertThat(result.allowed()).isTrue();
        assertThat(result.remainingCredits()).isEqualTo(198.0);
    }

    @Test
    void deniesRequestWhenScriptReturnsDenied() {

        when(redisTemplate.execute(
                any(RedisScript.class),
                anyList(),
                anyString(),
                anyString(),
                anyString(),
                anyString()
        )).thenReturn(List.of("0", "1.5"));

        TokenBucketRateLimiter limiter =
                new TokenBucketRateLimiter(
                        redisTemplate,
                        tokenBucketScript,
                        properties
                );

        RateLimitResult result =
                limiter.tryConsume("user_1", 20);

        assertThat(result.allowed()).isFalse();
        assertThat(result.remainingCredits()).isEqualTo(1.5);
    }

        @Test
        void acceptsNumericAllowedResultReturnedByRedis() {
                when(redisTemplate.execute(
                                any(RedisScript.class),
                                anyList(),
                                anyString(),
                                anyString(),
                                anyString(),
                                anyString()
                )).thenReturn(List.of(1L, 198.0));

                TokenBucketRateLimiter limiter =
                                new TokenBucketRateLimiter(redisTemplate, tokenBucketScript, properties);

                RateLimitResult result = limiter.tryConsume("user_1", 2);

                assertThat(result.allowed()).isTrue();
                assertThat(result.remainingCredits()).isEqualTo(198.0);
        }

    @Test
    void peekRemainingConsumesNoTokens() {

        when(redisTemplate.execute(
                any(RedisScript.class),
                anyList(),
                anyString(),
                anyString(),
                anyString(),
                anyString()
        )).thenReturn(List.of("1", "150.0"));

        TokenBucketRateLimiter limiter =
                new TokenBucketRateLimiter(
                        redisTemplate,
                        tokenBucketScript,
                        properties
                );

        assertThat(
                limiter.peekRemaining("user_1")
        ).isEqualTo(150.0);
    }
}