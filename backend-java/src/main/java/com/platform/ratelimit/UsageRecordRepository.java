package com.platform.ratelimit;

import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;

public interface UsageRecordRepository
        extends JpaRepository<UsageRecord, Long> {

    List<UsageRecord> findByUserId(String userId);

    List<UsageRecord> findByUserIdOrderByOccurredAtDesc(
            String userId,
            Pageable pageable
    );

    /*
     * Result indexes:
     * 0 = total requests
     * 1 = allowed requests
     * 2 = denied requests
     * 3 = credits consumed by allowed requests
     * 4 = credits associated with denied attempts
     */
    @Query("""
        SELECT
            COUNT(u),
            COALESCE(SUM(CASE WHEN u.allowed = true THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = false THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = true THEN u.creditsCost ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = false THEN u.creditsCost ELSE 0 END), 0)
        FROM UsageRecord u
        """)
    Object[] summarizeUsage();

    /*
     * One row per user and endpoint.
     * Includes denied requests but separates their attempted credits.
     */
    @Query("""
        SELECT
            u.userId,
            u.endpoint,
            COUNT(u),
            COALESCE(SUM(CASE WHEN u.allowed = true THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = false THEN 1 ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = true THEN u.creditsCost ELSE 0 END), 0),
            COALESCE(SUM(CASE WHEN u.allowed = false THEN u.creditsCost ELSE 0 END), 0)
        FROM UsageRecord u
        GROUP BY u.userId, u.endpoint
        ORDER BY u.userId, u.endpoint
        """)
    List<Object[]> aggregateByUserAndEndpoint();
}