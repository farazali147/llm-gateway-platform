package com.platform.chat.config;

import org.junit.jupiter.api.Test;

import java.time.Duration;

import static org.assertj.core.api.Assertions.assertThat;

class AIServicePropertiesTest {

    @Test
    void defaultReadTimeoutExceedsInvestigatorExecutionBudget() {
        AIServiceProperties properties = new AIServiceProperties(
                "http://localhost:8000",
                "test-key",
                null,
                null
        );

        assertThat(properties.readTimeout()).isEqualTo(Duration.ofSeconds(75));
        assertThat(properties.readTimeout()).isGreaterThan(Duration.ofSeconds(60));
    }
}
