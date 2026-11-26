package com.platform.admin;

import com.platform.admin.dto.UsageSummaryDto;
import com.platform.admin.dto.UserUsageDto;
import com.platform.ratelimit.UsageRecord;
import com.platform.ratelimit.UsageRecordRepository;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class AdminUsageService {

    private final UsageRecordRepository usageRecordRepository;

    public AdminUsageService(
            UsageRecordRepository usageRecordRepository
    ) {
        this.usageRecordRepository = usageRecordRepository;
    }

    public UsageSummaryDto getSummary() {
        Object[] result = usageRecordRepository.summarizeUsage();
        Object[] row = result.length == 1 && result[0] instanceof Object[]
                ? (Object[]) result[0]
                : result;

        return new UsageSummaryDto(
                numberAt(row, 0),
                numberAt(row, 1),
                numberAt(row, 2),
                numberAt(row, 3),
                numberAt(row, 4)
        );
    }

    public List<UserUsageDto> getUsageByUserAndEndpoint() {
        return usageRecordRepository.aggregateByUserAndEndpoint()
                .stream()
                .map(row -> new UserUsageDto(
                        (String) row[0],
                        (String) row[1],
                        numberAt(row, 2),
                        numberAt(row, 3),
                        numberAt(row, 4),
                        numberAt(row, 5),
                        numberAt(row, 6)
                ))
                .toList();
    }

    public List<UsageRecord> getRecentUsage(
            String email,
            int requestedLimit
    ) {
        // Bound the response size so an admin cannot request unlimited rows.
        int limit = Math.max(1, Math.min(requestedLimit, 200));

        return usageRecordRepository
                .findByUserIdOrderByOccurredAtDesc(
                        email,
                        PageRequest.of(0, limit)
                );
    }

    private long numberAt(Object[] row, int index) {
        if (row[index] == null) {
            return 0L;
        }

        return ((Number) row[index]).longValue();
    }
}