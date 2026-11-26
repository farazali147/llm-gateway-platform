package com.platform.admin;

import com.platform.admin.dto.UpdatePlanRequest;
import com.platform.admin.dto.UsageSummaryDto;
import com.platform.admin.dto.UserPlanDto;
import com.platform.admin.dto.UserUsageDto;
import com.platform.ratelimit.UsageRecord;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/admin")
@PreAuthorize("hasRole('ADMIN')")
@Validated
public class AdminController {

    private final AdminUsageService adminUsageService;
    private final AdminUserService adminUserService;

    public AdminController(
            AdminUsageService adminUsageService,
            AdminUserService adminUserService
    ) {
        this.adminUsageService = adminUsageService;
        this.adminUserService = adminUserService;
    }

    @GetMapping("/usage/summary")
    public UsageSummaryDto getUsageSummary() {
        return adminUsageService.getSummary();
    }

    @GetMapping("/usage/by-user-endpoint")
    public List<UserUsageDto> getUsageByUserAndEndpoint() {
        return adminUsageService.getUsageByUserAndEndpoint();
    }

    @GetMapping("/usage/users/{email}")
    public List<UsageRecord> getRecentUsage(
            @PathVariable String email,
            @RequestParam(defaultValue = "50")
            @Min(1) @Max(200) int limit
    ) {
        return adminUsageService.getRecentUsage(email, limit);
    }

    @PutMapping("/users/{email}/plan")
    public UserPlanDto updateUserPlan(
            @PathVariable String email,
            @Valid @RequestBody UpdatePlanRequest request
    ) {
        return adminUserService.updatePlan(email, request);
    }
}