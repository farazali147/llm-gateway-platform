package com.platform.ratelimit;

import com.platform.user.model.Plan;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.ConstructorBinding;

import java.util.Map;

@ConfigurationProperties(prefix = "rate-limit")
public record RateLimitProperties(
        Map<Plan, Double> planCapacities,
        double refillPerSecond,
        Map<String, Integer> endpointCosts
) {

    @ConstructorBinding
    public RateLimitProperties {
        planCapacities = planCapacities != null
                ? Map.copyOf(planCapacities)
                : Map.of();

        endpointCosts = endpointCosts != null
                ? Map.copyOf(endpointCosts)
                : Map.of();
    }

    /**
     * Compatibility constructor for existing tests or callers
     * that still configure a single capacity.
     */
    public RateLimitProperties(
            double capacity,
            double refillPerSecond,
            Map<String, Integer> endpointCosts
    ) {
        this(
                Map.of(
                        Plan.FREE, capacity,
                        Plan.PRO, capacity,
                        Plan.ENTERPRISE, capacity
                ),
                refillPerSecond,
                endpointCosts
        );
    }

    public double capacityFor(Plan plan) {
        Plan effectivePlan = plan != null ? plan : Plan.FREE;

        Double capacity = planCapacities.get(effectivePlan);

        if (capacity == null || !Double.isFinite(capacity) || capacity <= 0) {
            throw new IllegalStateException(
                    "Missing or invalid rate-limit capacity for plan: "
                            + effectivePlan
            );
        }

        return capacity;
    }

    public double capacity() {
        return capacityFor(Plan.FREE);
    }

    // Exact endpoint matching is intentional for this project.
    public Integer costFor(String path) {
        return endpointCosts.get(path);
    }
}
