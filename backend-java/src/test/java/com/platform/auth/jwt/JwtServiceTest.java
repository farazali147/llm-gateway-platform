package com.platform.auth.jwt;

import com.platform.user.model.Role;
import com.platform.user.model.User;
import io.jsonwebtoken.Claims;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

import static org.assertj.core.api.Assertions.assertThat;

class JwtServiceTest {

    private JwtService jwtService;

    @BeforeEach
    void setUp() {
        jwtService = new JwtService();
        ReflectionTestUtils.setField(jwtService, "jwtSecret", "test-secret-key-that-is-long-enough-for-hs256");
        ReflectionTestUtils.setField(jwtService, "jwtExpirationMs", 86_400_000L);
    }

    @Test
    void generatedTokenContainsIdentityAndRoleClaims() {
        User user = User.builder()
                .id(42L)
                .email("admin@example.com")
                .role(Role.ADMIN)
                .planName("PRO")
                .build();

        String token = jwtService.generateToken(user);
        Claims claims = jwtService.extractAllClaims(token);

        assertThat(jwtService.validateToken(token)).isTrue();
        assertThat(claims.getSubject()).isEqualTo("admin@example.com");
        assertThat(claims.get("role", String.class)).isEqualTo("ROLE_ADMIN");
        assertThat(claims.get("userId", Long.class)).isEqualTo(42L);
    }
}