package com.platform.chat.exception;

import com.platform.agent.ResearchExceptionHandler;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;

import static org.assertj.core.api.Assertions.assertThat;

class AIServiceExceptionHandlerTest {

    private final AIServiceTimeoutException timeout =
            new AIServiceTimeoutException("timed out", null);
    private final AIServiceUnavailableException unavailable =
            new AIServiceUnavailableException("unavailable", null);

    @Test
    void chatMapsTimeoutToGatewayTimeout() {
        var response = new ChatExceptionHandler().handleTimeout(timeout);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.GATEWAY_TIMEOUT);
        assertThat(response.getBody().code()).isEqualTo("AI_SERVICE_TIMEOUT");
    }

    @Test
    void researchMapsTimeoutToGatewayTimeout() {
        var response = new ResearchExceptionHandler().handleTimeout(timeout);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.GATEWAY_TIMEOUT);
        assertThat(response.getBody().code()).isEqualTo("AI_SERVICE_TIMEOUT");
    }

    @Test
    void chatMapsConnectionFailureToServiceUnavailable() {
        var response = new ChatExceptionHandler().handleUnavailable(unavailable);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
        assertThat(response.getBody().code()).isEqualTo("AI_SERVICE_UNAVAILABLE");
    }

    @Test
    void researchMapsConnectionFailureToServiceUnavailable() {
        var response = new ResearchExceptionHandler().handleUnavailable(unavailable);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE);
        assertThat(response.getBody().code()).isEqualTo("AI_SERVICE_UNAVAILABLE");
    }
}
