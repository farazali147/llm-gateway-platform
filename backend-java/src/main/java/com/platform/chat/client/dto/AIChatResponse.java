package com.platform.chat.client.dto;

import java.util.List;

public record AIChatResponse(String answer, List<AISourceDto> sources) {}