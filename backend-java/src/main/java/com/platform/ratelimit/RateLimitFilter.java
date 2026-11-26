package com.platform.ratelimit;

import com.platform.user.model.Plan;
import com.platform.user.service.PlanResolver;
import tools.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.time.Instant;
import java.util.Map;

@Component
public class RateLimitFilter extends OncePerRequestFilter {

    private final RateLimitProperties properties;
    private final TokenBucketRateLimiter rateLimiter;
    private final PlanResolver planResolver;
    private final UsageRecordRepository usageRecordRepository;
    private final ObjectMapper objectMapper;

    public RateLimitFilter(
            RateLimitProperties properties,
            TokenBucketRateLimiter rateLimiter,
            PlanResolver planResolver,
            UsageRecordRepository usageRecordRepository,
            ObjectMapper objectMapper
    ) {
        this.properties = properties;
        this.rateLimiter = rateLimiter;
        this.planResolver = planResolver;
        this.usageRecordRepository = usageRecordRepository;
        this.objectMapper = objectMapper;
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {

        Integer cost = properties.costFor(request.getRequestURI());

        if (cost == null) {
            filterChain.doFilter(request, response);
            return;
        }

        Authentication authentication =
                SecurityContextHolder.getContext().getAuthentication();

        if (authentication == null || !authentication.isAuthenticated()) {
            // The existing authentication filter remains responsible
            // for rejecting unauthenticated requests.
            filterChain.doFilter(request, response);
            return;
        }

        // Keep using the email-based identity used by JWT authentication
        // and the existing Redis key.
        String userEmail = authentication.getName();

        Plan plan = planResolver.resolvePlan(userEmail);
        double capacity = properties.capacityFor(plan);

        RateLimitResult result = rateLimiter.tryConsume(
                userEmail,
                cost,
                capacity
        );

        usageRecordRepository.save(new UsageRecord(
                userEmail,
                request.getRequestURI(),
                cost,
                result.allowed(),
                result.remainingCredits(),
                Instant.now()
        ));

        if (!result.allowed()) {
            respondWithRateLimitExceeded(response, result);
            return;
        }

        filterChain.doFilter(request, response);
    }

    private void respondWithRateLimitExceeded(
            HttpServletResponse response,
            RateLimitResult result
    ) throws IOException {

        response.setStatus(HttpStatus.TOO_MANY_REQUESTS.value());
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);

        response.getWriter().write(
                objectMapper.writeValueAsString(Map.of(
                        "code", "RATE_LIMIT_EXCEEDED",
                        "message", "AI credit limit exceeded, try again later",
                        "remainingCredits", result.remainingCredits()
                ))
        );
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return "OPTIONS".equalsIgnoreCase(request.getMethod());
    }
}