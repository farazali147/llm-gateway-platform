package com.platform.agent;

import com.platform.agent.dto.ResearchCitation;
import com.platform.agent.dto.ResearchKeyPoint;
import com.platform.agent.dto.ResearchRequest;
import com.platform.agent.dto.ResearchResponse;
import com.platform.chat.client.AIServiceClient;
import com.platform.chat.client.dto.AIAnalystRequest;
import com.platform.chat.client.dto.AIAnalystResponse;
import com.platform.chat.client.dto.AICitation;
import com.platform.chat.client.dto.AIInvestigatorRequest;
import com.platform.chat.client.dto.AIInvestigatorResponse;
import com.platform.chat.client.dto.AIKeyPoint;
import com.platform.chat.exception.AIServiceException;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.UUID;

@Service
public class ResearchService {

    private final AIServiceClient aiServiceClient;

    public ResearchService(AIServiceClient aiServiceClient) {
        this.aiServiceClient = aiServiceClient;
    }

    public ResearchResponse research(ResearchRequest request) {
        String correlationId = request.correlationId() == null || request.correlationId().isBlank()
                ? UUID.randomUUID().toString()
                : request.correlationId();
        long startedAt = System.nanoTime();

        AIInvestigatorResponse investigation = aiServiceClient.investigate(
                new AIInvestigatorRequest(request.question(), correlationId),
                correlationId
        );
        validateInvestigation(investigation, request.question());

        AIAnalystResponse analysis = aiServiceClient.analyze(
                new AIAnalystRequest(request.question(), investigation, correlationId),
                correlationId
        );
        validateAnalysis(analysis, investigation.run_id(), request.question());

        return new ResearchResponse(
                correlationId,
                request.question(),
                analysis.status(),
                analysis.answer(),
                mapKeyPoints(analysis.key_points()),
                mapCitations(analysis.citations()),
                safeList(analysis.evidence_gaps()),
                safeList(analysis.limitations()),
                investigation.run_id(),
                investigation.iterations_used(),
                investigation.tool_calls_used(),
                investigation.model_calls_used(),
                analysis.model_calls_used(),
                null,
                analysis.duration_ms(),
                elapsedMillis(startedAt)
        );
    }

    private void validateInvestigation(AIInvestigatorResponse response, String question) {
        if (response == null || blank(response.run_id()) || blank(response.question())
                || !question.equals(response.question()) || blank(response.status())) {
            throw new AIServiceException("AI investigator returned an unusable response", null);
        }
        if ("FAILED".equals(response.status()) || "BUDGET_EXHAUSTED".equals(response.status())) {
            throw new AIServiceException("AI investigator could not complete the request", null);
        }
    }

    private void validateAnalysis(AIAnalystResponse response, String investigatorRunId, String question) {
        if (response == null || blank(response.run_id()) || blank(response.investigator_run_id())
                || !investigatorRunId.equals(response.investigator_run_id())
                || blank(response.question()) || !question.equals(response.question())
                || blank(response.status()) || response.answer() == null) {
            throw new AIServiceException("AI analyst returned an unusable response", null);
        }
    }

    private List<ResearchKeyPoint> mapKeyPoints(List<AIKeyPoint> points) {
        return safeList(points).stream()
                .map(point -> new ResearchKeyPoint(
                        point.statement(),
                        point.basis(),
                        safeList(point.evidence_ids())
                ))
                .toList();
    }

    private List<ResearchCitation> mapCitations(List<AICitation> citations) {
        return safeList(citations).stream()
                .map(citation -> new ResearchCitation(
                        citation.evidence_id(),
                        citation.doc_id(),
                        citation.chunk_id(),
                        citation.source_type(),
                        citation.title()
                ))
                .toList();
    }

    private <T> List<T> safeList(List<T> values) {
        return values == null ? List.of() : values;
    }

    private boolean blank(String value) {
        return value == null || value.isBlank();
    }

    private long elapsedMillis(long startedAt) {
        return (System.nanoTime() - startedAt) / 1_000_000;
    }
}
