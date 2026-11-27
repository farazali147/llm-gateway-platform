package com.platform.chat.client;

import com.platform.chat.client.dto.AIAnalystRequest;
import com.platform.chat.client.dto.AIAnalystResponse;
import com.platform.chat.client.dto.AIInvestigatorRequest;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.client.RestClient;

import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class AIServiceAgentClientTest {

    private HttpServer server;

    @AfterEach
    void stopServer() {
        if (server != null) {
            server.stop(0);
        }
    }

    @Test
    void callsBothAgentEndpointsWithTypedContractsAndCorrelationId() throws Exception {
        server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        server.createContext("/internal/agents/investigator", exchange -> {
            assertThat(exchange.getRequestHeaders().getFirst("X-Internal-Service-Key"))
                    .isEqualTo("test-key");
            assertThat(exchange.getRequestHeaders().getFirst("X-Correlation-Id"))
                    .isEqualTo("corr-1");
            byte[] body = """
                    {"run_id":"run-1","question":"Q","status":"COMPLETED",
                     "summary":"S","findings":[],"evidence":[],"evidence_gaps":[],
                     "iterations_used":1,"tool_calls_used":1,"model_calls_used":1,
                     "trace":[],"limitations":[]}
                    """.replaceAll("\\s+", "").getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.createContext("/internal/agents/analyst", exchange -> {
            byte[] body = """
                    {"run_id":"analysis-1","investigator_run_id":"run-1",
                     "question":"Q","status":"COMPLETED","answer":"A",
                     "key_points":[],"citations":[],"evidence_gaps":[],"limitations":[],
                     "model_calls_used":1,"duration_ms":12,"trace":[]}
                    """.replaceAll("\\s+", "").getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();

        var client = new AIServiceClientImpl(RestClient.builder()
                .baseUrl("http://localhost:" + server.getAddress().getPort())
                .defaultHeader("X-Internal-Service-Key", "test-key")
                .build());

        var investigation = client.investigate(
                new AIInvestigatorRequest("Q", "corr-1"), "corr-1"
        );
        AIAnalystResponse analysis = client.analyze(
                new AIAnalystRequest("Q", investigation, "corr-1"), "corr-1"
        );

        assertThat(investigation.run_id()).isEqualTo("run-1");
        assertThat(analysis.investigator_run_id()).isEqualTo("run-1");
        assertThat(analysis.answer()).isEqualTo("A");
    }

    @Test
    void mapsMalformedAgentResponseToServiceError() throws Exception {
        server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        server.createContext("/internal/agents/investigator", exchange -> {
            byte[] body = "{\"run_id\":".getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();

        var client = new AIServiceClientImpl(RestClient.builder()
                .baseUrl("http://localhost:" + server.getAddress().getPort())
                .defaultHeader("X-Internal-Service-Key", "test-key")
                .build());

        assertThatThrownBy(() -> client.investigate(
                new AIInvestigatorRequest("Q", "corr-1"), "corr-1"
        )).isInstanceOf(com.platform.chat.exception.AIServiceException.class);
    }
}
