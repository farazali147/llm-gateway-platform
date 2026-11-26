package com.platform.user.service;

import com.platform.user.model.Plan;
import com.platform.user.model.User;
import com.platform.user.repository.UserRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;

@Service
public class PlanResolver {

    private final UserRepository userRepository;

    public PlanResolver(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    @Transactional(readOnly = true)
    public Plan resolvePlan(String userEmail) {
        if (userEmail == null || userEmail.isBlank()) {
            return Plan.FREE;
        }

        return userRepository.findByEmail(userEmail)
                .map(User::getPlanName)
                .map(this::parsePlan)
                .orElse(Plan.FREE);
    }

    private Plan parsePlan(String planName) {
        if (planName == null || planName.isBlank()) {
            return Plan.FREE;
        }

        try {
            return Plan.valueOf(
                    planName.trim().toUpperCase(Locale.ROOT)
            );
        } catch (IllegalArgumentException exception) {
            // Unknown or legacy plan names receive the least-privileged plan.
            return Plan.FREE;
        }
    }
}