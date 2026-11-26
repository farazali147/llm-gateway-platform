package com.platform.admin;

import com.platform.admin.dto.SystemHealthDto;
import com.platform.admin.dto.UsageSummaryDto;
import com.platform.auth.jwt.JwtAuthFilter;
import com.platform.auth.jwt.JwtService;
import com.platform.config.SecurityConfig;
import com.platform.ratelimit.RateLimitFilter;
import com.platform.ratelimit.RateLimitProperties;
import com.platform.ratelimit.TokenBucketRateLimiter;
import com.platform.ratelimit.UsageRecordRepository;
import com.platform.user.service.PlanResolver;
import com.platform.user.model.Role;
import com.platform.user.model.User;
import tools.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.util.ReflectionTestUtils;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest({AdminController.class, AdminHealthController.class})
@Import({SecurityConfig.class, JwtAuthFilter.class, JwtService.class, AdminSecurityTest.RateLimitTestConfig.class})
@TestPropertySource(properties = "jwt.secret=test-secret-key-that-is-long-enough-for-hs256")
class AdminSecurityTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    @MockitoBean
    private AdminUsageService adminUsageService;

    @MockitoBean
    private AdminUserService adminUserService;

    @MockitoBean
    private AdminHealthService adminHealthService;

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(jwtService, "jwtExpirationMs", 86_400_000L);
        when(adminHealthService.getHealth())
                .thenReturn(new SystemHealthDto("UP", "UP", "UP", "UP", true, true));
        when(adminUsageService.getSummary())
                .thenReturn(new UsageSummaryDto(10, 8, 2, 20, 4));
    }

    @Test
    void employeeTokenIsForbiddenForAdminEndpoint() throws Exception {
        String token = tokenFor("employee@example.com", Role.EMPLOYEE);

        mockMvc.perform(get("/api/admin/health")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isForbidden());
    }

    @Test
    void adminTokenAuthorizesHealthAndUsageSummary() throws Exception {
        String token = tokenFor("admin@example.com", Role.ADMIN);

        mockMvc.perform(get("/api/admin/health")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/admin/usage/summary")
                        .header("Authorization", "Bearer " + token))
                .andExpect(status().isOk());
    }

    @Test
    void missingTokenIsUnauthorized() throws Exception {
        mockMvc.perform(get("/api/admin/health"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void invalidTokenIsUnauthorized() throws Exception {
        mockMvc.perform(get("/api/admin/health")
                        .header("Authorization", "Bearer not-a-jwt"))
                .andExpect(status().isUnauthorized());
    }

    private String tokenFor(String email, Role role) {
        User user = User.builder()
                .email(email)
                .role(role)
                .build();
        return jwtService.generateToken(user);
    }

    @TestConfiguration
    static class RateLimitTestConfig {

        @Bean
        RateLimitFilter rateLimitFilter() {
            return new RateLimitFilter(
                    new RateLimitProperties(java.util.Map.of(), 0, java.util.Map.of()),
                    org.mockito.Mockito.mock(TokenBucketRateLimiter.class),
                    org.mockito.Mockito.mock(PlanResolver.class),
                    org.mockito.Mockito.mock(UsageRecordRepository.class),
                    new ObjectMapper()
            );
        }
    }

}
