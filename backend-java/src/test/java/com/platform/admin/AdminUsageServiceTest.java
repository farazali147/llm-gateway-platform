package com.platform.admin;

import com.platform.admin.dto.UsageSummaryDto;
import com.platform.ratelimit.UsageRecordRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class AdminUsageServiceTest {

    @Mock
    private UsageRecordRepository usageRecordRepository;

    @InjectMocks
    private AdminUsageService adminUsageService;

    @Test
    void mapsWrappedAggregateProjection() {
        Object[] aggregateRow = {10L, 8L, 2L, 20L, 4L};
        when(usageRecordRepository.summarizeUsage())
                .thenReturn(new Object[]{aggregateRow});

        UsageSummaryDto summary = adminUsageService.getSummary();

        assertThat(summary).isEqualTo(new UsageSummaryDto(10, 8, 2, 20, 4));
    }

    @Test
    void mapsNullAggregateValuesToZero() {
        Object[] aggregateRow = {null, null, 2L, null, 4L};
        when(usageRecordRepository.summarizeUsage())
                .thenReturn(new Object[]{aggregateRow});

        UsageSummaryDto summary = adminUsageService.getSummary();

        assertThat(summary).isEqualTo(new UsageSummaryDto(0, 0, 2, 0, 4));
    }
}
