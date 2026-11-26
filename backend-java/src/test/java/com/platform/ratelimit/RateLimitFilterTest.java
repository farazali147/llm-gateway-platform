package com.platform.ratelimit;

import com.platform.user.model.Plan;
import com.platform.user.service.PlanResolver;
import tools.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class RateLimitFilterTest {

    @Mock
    private TokenBucketRateLimiter rateLimiter;

    @Mock
    private UsageRecordRepository usageRecordRepository;

    @Mock
    private PlanResolver planResolver;

    @Mock
    private FilterChain filterChain;

    private final RateLimitProperties properties = new RateLimitProperties(
            Map.of(
                    Plan.FREE, 50.0,
                    Plan.PRO, 200.0,
                    Plan.ENTERPRISE, 1000.0
            ),
            200.0 / 86400,
            Map.of("/api/chat", 2)
    );

    private final ObjectMapper objectMapper = new ObjectMapper();

    @AfterEach
    void clearSecurityContext() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void passesThroughUnrateLimitedPaths() throws Exception {
        RateLimitFilter filter = createFilter();

        MockHttpServletRequest request =
                new MockHttpServletRequest("POST", "/api/auth/login");
        MockHttpServletResponse response = new MockHttpServletResponse();

        filter.doFilter(request, response, filterChain);

        verify(filterChain).doFilter(request, response);
        verifyNoInteractions(rateLimiter, planResolver);
    }

    @Test
    void blocksRequestWhenCreditsExhausted() throws Exception {
        authenticateAs("user_1");
        when(planResolver.resolvePlan("user_1")).thenReturn(Plan.FREE);
        when(rateLimiter.tryConsume("user_1", 2, 50.0))
                .thenReturn(new RateLimitResult(false, 0.0));

        RateLimitFilter filter = createFilter();

        MockHttpServletRequest request =
                new MockHttpServletRequest("POST", "/api/chat");
        MockHttpServletResponse response = new MockHttpServletResponse();

        filter.doFilter(request, response, filterChain);

        assertThat(response.getStatus()).isEqualTo(429);
        assertThat(response.getContentAsString())
                .contains("RATE_LIMIT_EXCEEDED");

        verify(planResolver).resolvePlan("user_1");
        verify(rateLimiter).tryConsume("user_1", 2, 50.0);
        verify(usageRecordRepository).save(any());
        verifyNoInteractions(filterChain);
    }

    @Test
    void allowsRequestWhenCreditsAvailable() throws Exception {
        authenticateAs("user_1");
        when(planResolver.resolvePlan("user_1")).thenReturn(Plan.FREE);
        when(rateLimiter.tryConsume("user_1", 2, 50.0))
                .thenReturn(new RateLimitResult(true, 48.0));

        RateLimitFilter filter = createFilter();

        MockHttpServletRequest request =
                new MockHttpServletRequest("POST", "/api/chat");
        MockHttpServletResponse response = new MockHttpServletResponse();

        filter.doFilter(request, response, filterChain);

        verify(filterChain).doFilter(request, response);
        verify(planResolver).resolvePlan("user_1");
        verify(rateLimiter).tryConsume("user_1", 2, 50.0);
        verify(usageRecordRepository).save(any());
    }

    @Test
    void usesCapacityAssociatedWithResolvedPlan() throws Exception {
        authenticateAs("user_1");
        when(planResolver.resolvePlan("user_1")).thenReturn(Plan.PRO);
        when(rateLimiter.tryConsume("user_1", 2, 200.0))
                .thenReturn(new RateLimitResult(true, 198.0));

        RateLimitFilter filter = createFilter();

        MockHttpServletRequest request =
                new MockHttpServletRequest("POST", "/api/chat");
        MockHttpServletResponse response = new MockHttpServletResponse();

        filter.doFilter(request, response, filterChain);

        verify(rateLimiter).tryConsume("user_1", 2, 200.0);
        verify(filterChain).doFilter(request, response);
    }

    private RateLimitFilter createFilter() {
        return new RateLimitFilter(
                properties,
                rateLimiter,
                planResolver,
                usageRecordRepository,
                objectMapper
        );
    }

    private void authenticateAs(String userId) {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(
                        userId,
                        null,
                        List.of()
                )
        );
    }
}
