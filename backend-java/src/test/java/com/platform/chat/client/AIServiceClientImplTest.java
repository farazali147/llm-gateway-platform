package com.platform.chat.client;

import com.platform.chat.client.dto.AIChatRequest;
import com.platform.chat.client.dto.AIChatResponse;
import com.platform.chat.exception.AIServiceException;
import com.platform.chat.exception.AIServiceTimeoutException;
import com.platform.chat.exception.AIServiceUnavailableException;

import com.sun.net.httpserver.HttpServer;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;


class AIServiceClientImplTest {

    private HttpServer server;


    private AIServiceClientImpl createClient() throws IOException {

        server = HttpServer.create(
                new InetSocketAddress("localhost", 0),
                0
        );

        server.start();

        int port = server.getAddress().getPort();

        RestClient restClient = RestClient.builder()
                .baseUrl("http://localhost:" + port)
                .defaultHeader(
                        "X-Internal-Service-Key",
                        "test-key"
                )
                .build();

        return new AIServiceClientImpl(restClient);
    }


    @AfterEach
    void stopServer() {

        if (server != null) {
            server.stop(0);
        }
    }


    @Test
    void parsesSuccessfulResponseAndSendsInternalKey()
            throws Exception {

        AIServiceClientImpl client = createClient();

        server.createContext(
                "/internal/chat",
                exchange -> {

                    String key =
                            exchange.getRequestHeaders()
                                    .getFirst(
                                            "X-Internal-Service-Key"
                                    );

                    assertThat(key)
                            .isEqualTo("test-key");

                    String response = """
                            {
                              "answer": "hello",
                              "sources": [
                                {
                                  "docId": "d1",
                                  "sourceType": "github",
                                  "title": "T",
                                  "relevance": 0.9
                                }
                              ]
                            }
                            """;

                    byte[] bytes =
                            response.getBytes(StandardCharsets.UTF_8);

                    exchange.getResponseHeaders()
                            .set(
                                    "Content-Type",
                                    "application/json"
                            );

                    exchange.sendResponseHeaders(
                            200,
                            bytes.length
                    );

                    exchange.getResponseBody()
                            .write(bytes);

                    exchange.close();
                }
        );

        AIChatResponse response =
                client.chat(
                        new AIChatRequest(
                                "u1",
                                "c1",
                                "hi"
                        )
                );

        assertThat(response.answer())
                .isEqualTo("hello");

        assertThat(response.sources())
                .hasSize(1);

        assertThat(response.sources().get(0).docId())
                .isEqualTo("d1");
    }


    @Test
    void mapsServerErrorToAIServiceException()
            throws Exception {

        AIServiceClientImpl client = createClient();

        server.createContext(
                "/internal/chat",
                exchange -> {

                    exchange.sendResponseHeaders(
                            500,
                            -1
                    );

                    exchange.close();
                }
        );

        assertThatThrownBy(
                () -> client.chat(
                        new AIChatRequest(
                                "u1",
                                "c1",
                                "hi"
                        )
                )
        )
        .isInstanceOf(AIServiceException.class);
    }


    @Test
    void mapsConnectionFailureToUnavailableException()
            throws Exception {

        // Use a port that has no server.
        RestClient restClient =
                RestClient.builder()
                        .baseUrl("http://localhost:59999")
                        .build();

        AIServiceClientImpl client =
                new AIServiceClientImpl(restClient);

        assertThatThrownBy(
                () -> client.chat(
                        new AIChatRequest(
                                "u1",
                                "c1",
                                "hi"
                        )
                )
        )
        .isInstanceOf(
                AIServiceUnavailableException.class
        );
    }

    @Test
    void mapsReadTimeoutToTimeoutException() throws Exception {
        server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        server.createContext("/internal/chat", exchange -> {
            try {
                Thread.sleep(250);
                byte[] body = """
                        {"answer":"late","sources":[]}
                        """.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().set("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
            } catch (InterruptedException exception) {
                Thread.currentThread().interrupt();
            } catch (IOException ignored) {
                // The client is expected to close the connection after its read timeout.
            } finally {
                exchange.close();
            }
        });
        server.start();

        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(500);
        requestFactory.setReadTimeout(50);
        AIServiceClientImpl client = new AIServiceClientImpl(
                RestClient.builder()
                        .baseUrl("http://localhost:" + server.getAddress().getPort())
                        .requestFactory(requestFactory)
                        .build()
        );

        assertThatThrownBy(() -> client.chat(new AIChatRequest("u1", "c1", "hi")))
                .isInstanceOf(AIServiceTimeoutException.class);
    }
}