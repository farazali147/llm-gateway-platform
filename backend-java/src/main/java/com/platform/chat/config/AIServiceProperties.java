package com.platform.chat.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.time.Duration;

@ConfigurationProperties(prefix = "ai-service")
public record AIServiceProperties(
        String baseUrl,
        String internalServiceKey,
        Duration connectTimeout,
        Duration readTimeout
) {
    public AIServiceProperties {
        connectTimeout = connectTimeout != null ? connectTimeout : Duration.ofSeconds(3);
        readTimeout = readTimeout != null ? readTimeout : Duration.ofSeconds(75);
    }
}