
package com.platform.admin;

import com.platform.admin.dto.SystemHealthDto;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin")
@PreAuthorize("hasRole('ADMIN')")
public class AdminHealthController {

    private final AdminHealthService adminHealthService;

    public AdminHealthController(AdminHealthService adminHealthService) {
        this.adminHealthService = adminHealthService;
    }

    @GetMapping("/health")
    public SystemHealthDto getHealth() {
        return adminHealthService.getHealth();
    }
}
