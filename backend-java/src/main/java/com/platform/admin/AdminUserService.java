package com.platform.admin;

import com.platform.admin.dto.UpdatePlanRequest;
import com.platform.admin.dto.UserPlanDto;
import com.platform.user.model.User;
import com.platform.user.repository.UserRepository;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

@Service
public class AdminUserService {

    private final UserRepository userRepository;

    public AdminUserService(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    @Transactional
    public UserPlanDto updatePlan(
            String email,
            UpdatePlanRequest request
    ) {
        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "User not found"
                ));

        user.setPlanName(request.plan().name());

        User savedUser = userRepository.save(user);

        return new UserPlanDto(
                savedUser.getEmail(),
                savedUser.getRole().name(),
                savedUser.getPlanName()
        );
    }
}