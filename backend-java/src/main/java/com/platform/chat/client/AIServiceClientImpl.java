package com.platform.chat.client;

import com.platform.chat.client.dto.AIChatRequest;
import com.platform.chat.client.dto.AIChatResponse;
import com.platform.chat.client.dto.AIAnalystRequest;
import com.platform.chat.client.dto.AIAnalystResponse;
import com.platform.chat.client.dto.AIInvestigatorRequest;
import com.platform.chat.client.dto.AIInvestigatorResponse;
import com.platform.chat.exception.AIServiceException;
import com.platform.chat.exception.AIServiceUnavailableException;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.http.converter.HttpMessageConversionException;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.UnknownContentTypeException;

@Component
public class AIServiceClientImpl implements AIServiceClient {

    private final RestClient restClient;

    public AIServiceClientImpl(RestClient aiServiceRestClient) {
        this.restClient = aiServiceRestClient;
    }

    @Override
    public AIChatResponse chat(AIChatRequest request) {
        return post("/internal/chat", request, AIChatResponse.class, null);
    }

    @Override
    public AIInvestigatorResponse investigate(
            AIInvestigatorRequest request,
            String correlationId
    ) {
        return post(
                "/internal/agents/investigator",
                request,
                AIInvestigatorResponse.class,
                correlationId
        );
    }

    @Override
    public AIAnalystResponse analyze(
            AIAnalystRequest request,
            String correlationId
    ) {
        return post(
                "/internal/agents/analyst",
                request,
                AIAnalystResponse.class,
                correlationId
        );
    }

    private <T> T post(
            String path,
            Object request,
            Class<T> responseType,
            String correlationId
    ) {
        try {
            var requestSpec = restClient.post()
                    .uri(path)
                    .body(request);
            if (correlationId != null && !correlationId.isBlank()) {
                requestSpec = requestSpec.header("X-Correlation-Id", correlationId);
            }
            T response = requestSpec.retrieve().body(responseType);
            if (response == null) {
                throw new AIServiceException("AI service returned an empty response", null);
            }
            return response;
        } catch (HttpClientErrorException | HttpServerErrorException e) {
            throw new AIServiceException("AI service returned an error: " + e.getStatusCode(), e);
        } catch (AIServiceException e) {
            throw e;
        } catch (RestClientException e) {
            if (e instanceof UnknownContentTypeException
                    || e.getCause() instanceof HttpMessageConversionException) {
                throw new AIServiceException("AI service returned malformed data", e);
            }
            throw new AIServiceUnavailableException("AI service is unreachable", e);
        }
    }
}