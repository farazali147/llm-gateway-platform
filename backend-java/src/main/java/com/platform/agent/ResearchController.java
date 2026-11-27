package com.platform.agent;

import com.platform.agent.dto.ResearchRequest;
import com.platform.agent.dto.ResearchResponse;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/agents")
public class ResearchController {

    private final ResearchService researchService;

    public ResearchController(ResearchService researchService) {
        this.researchService = researchService;
    }

    @PostMapping("/research")
    public ResearchResponse research(@Valid @RequestBody ResearchRequest request) {
        return researchService.research(request);
    }
}
