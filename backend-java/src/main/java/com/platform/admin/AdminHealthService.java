
package com.platform.admin;

import com.platform.admin.dto.SystemHealthDto;
import com.platform.chat.client.dto.AIHealthResponse;
import org.springframework.data.redis.connection.RedisConnection;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import javax.sql.DataSource;
import java.sql.Connection;

@Service
public class AdminHealthService {

    private final DataSource dataSource;
    private final RedisConnectionFactory redisConnectionFactory;
    private final RestClient aiServiceRestClient;

    public AdminHealthService(
            DataSource dataSource,
            RedisConnectionFactory redisConnectionFactory,
            RestClient aiServiceRestClient
    ) {
        this.dataSource = dataSource;
        this.redisConnectionFactory = redisConnectionFactory;
        this.aiServiceRestClient = aiServiceRestClient;
    }

    public SystemHealthDto getHealth() {
        String database = checkDatabase();
        String redis = checkRedis();

        String aiService = "DOWN";
        boolean ragLoaded = false;
        boolean llmConfigured = false;

        try {
            AIHealthResponse response = aiServiceRestClient.get()
                    .uri("/internal/health")
                    .retrieve()
                    .body(AIHealthResponse.class);

            if (response != null && "ok".equalsIgnoreCase(response.status())) {
                aiService = "UP";
                ragLoaded = response.ragLoaded();
                llmConfigured = response.llmConfigured();
            }
        } catch (RestClientException ex) {
            // Report the dependency as DOWN without exposing internal errors.
        }

        boolean allReady =
                "UP".equals(database)
                && "UP".equals(redis)
                && "UP".equals(aiService)
                && ragLoaded
                && llmConfigured;

        return new SystemHealthDto(
                allReady ? "UP" : "DEGRADED",
                database,
                redis,
                aiService,
                ragLoaded,
                llmConfigured
        );
    }

    private String checkDatabase() {
        try (Connection connection = dataSource.getConnection()) {
            return connection.isValid(2) ? "UP" : "DOWN";
        } catch (Exception ex) {
            return "DOWN";
        }
    }

    private String checkRedis() {
        RedisConnection connection = null;

        try {
            connection = redisConnectionFactory.getConnection();
            String result = connection.ping();

            return "PONG".equalsIgnoreCase(result) ? "UP" : "DOWN";
        } catch (Exception ex) {
            return "DOWN";
        } finally {
            if (connection != null) {
                connection.close();
            }
        }
    }
}
