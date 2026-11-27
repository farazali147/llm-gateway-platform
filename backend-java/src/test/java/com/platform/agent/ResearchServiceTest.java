package com.platform.agent;

import com.platform.agent.dto.ResearchRequest;
import com.platform.chat.client.AIServiceClient;
import com.platform.chat.client.dto.AIAnalystRequest;
import com.platform.chat.client.dto.AIAnalystResponse;
import com.platform.chat.client.dto.AICitation;
import com.platform.chat.client.dto.AIEvidenceItem;
import com.platform.chat.client.dto.AIFinding;
import com.platform.chat.client.dto.AIInvestigatorRequest;
import com.platform.chat.client.dto.AIInvestigatorResponse;
import com.platform.chat.client.dto.AIKeyPoint;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class ResearchServiceTest {

    @Mock
    private AIServiceClient aiServiceClient;

    @Test
    void callsInvestigatorBeforeAnalystAndMapsTrustedCitations() {
        AIInvestigatorResponse investigation = investigation("run-1", "COMPLETED");
        AIAnalystResponse analysis = new AIAnalystResponse(
                "analysis-1", "run-1", "What happened?", "COMPLETED",
                "A grounded answer",
                List.of(new AIKeyPoint("Point", "directly_supported", List.of("e1"))),
                List.of(new AICitation("e1", "doc-1", "chunk-1", "github", "Source")),
                List.of(), List.of(), 1, 12, List.of()
        );
        when(aiServiceClient.investigate(any(), anyString())).thenReturn(investigation);
        when(aiServiceClient.analyze(any(), anyString())).thenReturn(analysis);

        var response = new ResearchService(aiServiceClient).research(
                new ResearchRequest("What happened?", "corr-1")
        );

        var inOrder = inOrder(aiServiceClient);
        inOrder.verify(aiServiceClient).investigate(any(AIInvestigatorRequest.class), eq("corr-1"));
        ArgumentCaptor<AIAnalystRequest> analystRequest = ArgumentCaptor.forClass(AIAnalystRequest.class);
        inOrder.verify(aiServiceClient).analyze(analystRequest.capture(), eq("corr-1"));
        assertThat(analystRequest.getValue().investigatorReport()).isSameAs(investigation);
        assertThat(response.status()).isEqualTo("COMPLETED");
        assertThat(response.citations().get(0).docId()).isEqualTo("doc-1");
    }

    @Test
    void failedInvestigatorPreventsAnalystCall() {
        when(aiServiceClient.investigate(any(), anyString()))
                .thenReturn(investigation("run-1", "FAILED"));

        assertThatThrownBy(() -> new ResearchService(aiServiceClient).research(
                new ResearchRequest("What happened?", null)
        )).isInstanceOf(RuntimeException.class);

        verify(aiServiceClient, never()).analyze(any(), anyString());
    }

    private AIInvestigatorResponse investigation(String runId, String status) {
        return new AIInvestigatorResponse(
                runId, "What happened?", status, "Summary",
                List.of(new AIFinding("Finding", List.of("e1"), "directly_supported")),
                List.of(new AIEvidenceItem("e1", "doc-1", "chunk-1", "github", "Source", "Snippet")),
                List.of(), 1, 1, 1, List.of(), List.of()
        );
    }
}
