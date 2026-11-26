package com.platform.auth;

import com.platform.auth.dto.AuthResponse;
import com.platform.auth.dto.LoginRequest;
import com.platform.auth.dto.SignupRequest;
import com.platform.auth.jwt.JwtService;
import com.platform.user.model.Role;
import com.platform.user.model.User;
import com.platform.user.repository.UserRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private JwtService jwtService;

    private final PasswordEncoder passwordEncoder = new BCryptPasswordEncoder();

    @Test
    void signupHashesPasswordAndDefaultsToEmployee() {
        when(userRepository.findByEmail("user@example.com")).thenReturn(Optional.empty());
        when(userRepository.save(any(User.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(jwtService.generateToken(any(User.class))).thenReturn("token");

        AuthResponse response = service().signup(new SignupRequest("User@Example.com", "secret"));

        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userRepository).save(captor.capture());
        User saved = captor.getValue();
        assertThat(saved.getEmail()).isEqualTo("user@example.com");
        assertThat(saved.getRole()).isEqualTo(Role.EMPLOYEE);
        assertThat(saved.getPasswordHash()).isNotEqualTo("secret");
        assertThat(passwordEncoder.matches("secret", saved.getPasswordHash())).isTrue();
        assertThat(response.token()).isEqualTo("token");
    }

    @Test
    void signupRejectsDuplicateEmail() {
        User existing = User.builder().email("user@example.com").build();
        when(userRepository.findByEmail("user@example.com")).thenReturn(Optional.of(existing));

        assertThatThrownBy(() -> service().signup(new SignupRequest("user@example.com", "secret")))
                .isInstanceOf(DuplicateEmailException.class);
    }

    @Test
    void loginReturnsJwtForValidPassword() {
        User user = User.builder()
                .email("user@example.com")
                .passwordHash(passwordEncoder.encode("secret"))
                .role(Role.EMPLOYEE)
                .planName("FREE")
                .build();
        when(userRepository.findByEmail("user@example.com")).thenReturn(Optional.of(user));
        when(jwtService.generateToken(user)).thenReturn("token");

        AuthResponse response = service().login(new LoginRequest("user@example.com", "secret"));

        assertThat(response.token()).isEqualTo("token");
        assertThat(response.email()).isEqualTo("user@example.com");
        assertThat(response.role()).isEqualTo("EMPLOYEE");
    }

    @Test
    void loginDoesNotRevealInvalidCredentialReason() {
        when(userRepository.findByEmail("user@example.com")).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service().login(new LoginRequest("user@example.com", "wrong")))
                .isInstanceOf(InvalidCredentialsException.class);
    }

    private AuthService service() {
        return new AuthService(userRepository, passwordEncoder, jwtService);
    }
}