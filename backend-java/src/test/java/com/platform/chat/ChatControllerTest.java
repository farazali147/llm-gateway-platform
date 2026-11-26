package com.platform.chat;

import com.platform.auth.AuthController;
import com.platform.auth.AuthService;
import com.platform.auth.jwt.JwtService;
import com.platform.chat.dto.ChatRequest;
import com.platform.chat.dto.ChatResponse;
import com.platform.chat.dto.SourceDto;
import com.platform.config.SecurityConfig;
import com.platform.ratelimit.RateLimitProperties;
import com.platform.ratelimit.RateLimitResult;
import com.platform.ratelimit.TokenBucketRateLimiter;
import com.platform.ratelimit.UsageRecordRepository;
import com.platform.user.model.Plan;
import com.platform.user.service.PlanResolver;
import tools.jackson.databind.ObjectMapper;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest({ChatController.class, AuthController.class})
@Import({ChatControllerTest.RateLimitTestConfig.class, SecurityConfig.class})
class ChatControllerTest {

    @Autowired
    private MockMvc mockMvc;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @MockitoBean
    private ChatService chatService;

    @MockitoBean
    private AuthService authService;

    @MockitoBean
    private JwtService jwtService;

    @MockitoBean
    private TokenBucketRateLimiter rateLimiter;

    @MockitoBean
    private UsageRecordRepository usageRecordRepository;

    @MockitoBean
    private PlanResolver planResolver;

    @TestConfiguration
    static class RateLimitTestConfig {

        @Bean
        RateLimitProperties rateLimitProperties() {
            return new RateLimitProperties(
                    Map.of(
                            Plan.FREE, 50.0,
                            Plan.PRO, 200.0,
                            Plan.ENTERPRISE, 1000.0
                    ),
                    200.0 / 86400,
                    Map.of("/api/chat", 2)
            );
        }
    }

    @Test
    @WithMockUser(username = "user_1")
    void returnsAnswerForAuthenticatedUser() throws Exception {
        when(planResolver.resolvePlan("user_1"))
                .thenReturn(Plan.FREE);

        when(rateLimiter.tryConsume("user_1", 2, 50.0))
                .thenReturn(new RateLimitResult(true, 48.0));

        when(chatService.handleChat(eq("user_1"), any(ChatRequest.class)))
                .thenReturn(
                        new ChatResponse(
                                "req_1",
                                "conv_1",
                                "msg_1",
                                "answer",
                                List.of(
                                        new SourceDto(
                                                "d1",
                                                "github",
                                                "T",
                                                0.9
                                        )
                                )
                        )
                );

        mockMvc.perform(
                        post("/api/chat")
                                .with(csrf())
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        objectMapper.writeValueAsString(
                                                new ChatRequest("hi", null)
                                        )
                                )
                )
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.answer").value("answer"))
                .andExpect(jsonPath("$.sources[0].docId").value("d1"));
    }

    @Test
    void rejectsUnauthenticatedRequest() throws Exception {
        mockMvc.perform(
                        post("/api/chat")
                                .with(csrf())
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        objectMapper.writeValueAsString(
                                                new ChatRequest("hi", null)
                                        )
                                )
                )
                .andExpect(status().isUnauthorized());
    }

    @Test
    @WithMockUser(username = "user_1")
    void rejectsBlankMessage() throws Exception {
        when(planResolver.resolvePlan("user_1"))
                .thenReturn(Plan.FREE);

        when(rateLimiter.tryConsume("user_1", 2, 50.0))
                .thenReturn(new RateLimitResult(true, 48.0));

        mockMvc.perform(
                        post("/api/chat")
                                .with(csrf())
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        objectMapper.writeValueAsString(
                                                new ChatRequest("", null)
                                        )
                                )
                )
                .andExpect(status().isBadRequest());
    }

    @Test
    void signupIsPublic() throws Exception {
        when(authService.signup(any()))
                .thenReturn(
                        new com.platform.auth.dto.AuthResponse(
                                "token",
                                "user@example.com",
                                "EMPLOYEE"
                        )
                );

        mockMvc.perform(
                        post("/api/auth/signup")
                                .with(csrf())
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        "{\"email\":\"user@example.com\",\"password\":\"secret\"}"
                                )
                )
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.token").value("token"));
    }

    @Test
    void loginIsPublic() throws Exception {
        when(authService.login(any()))
                .thenReturn(
                        new com.platform.auth.dto.AuthResponse(
                                "token",
                                "user@example.com",
                                "EMPLOYEE"
                        )
                );

        mockMvc.perform(
                        post("/api/auth/login")
                                .with(csrf())
                                .contentType(MediaType.APPLICATION_JSON)
                                .content(
                                        "{\"email\":\"user@example.com\",\"password\":\"secret\"}"
                                )
                )
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.token").value("token"));
    }

    @Test
    @WithMockUser(username = "employee", roles = "EMPLOYEE")
    void employeeCannotAccessAdminArea() throws Exception {
        mockMvc.perform(post("/api/admin/test").with(csrf()))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "admin", roles = "ADMIN")
    void adminPassesAdminAuthorizationRule() throws Exception {
        mockMvc.perform(post("/api/admin/test").with(csrf()))
                .andExpect(status().isNotFound());
    }
}