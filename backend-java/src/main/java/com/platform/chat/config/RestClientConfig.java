package com.platform.chat.config;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

@Configuration
@EnableConfigurationProperties(AIServiceProperties.class)
public class RestClientConfig {

    @Bean
    public RestClient aiServiceRestClient(
            RestClient.Builder builder,
            AIServiceProperties properties) {

        SimpleClientHttpRequestFactory requestFactory =
                new SimpleClientHttpRequestFactory();

        requestFactory.setConnectTimeout(
                (int) properties.connectTimeout().toMillis()
        );

        requestFactory.setReadTimeout(
                (int) properties.readTimeout().toMillis()
        );

        return builder
                .baseUrl(properties.baseUrl())
                .requestFactory(requestFactory)
                .defaultHeader(
                        "X-Internal-Service-Key",
                        properties.internalServiceKey()
                )
                .build();
    }
}