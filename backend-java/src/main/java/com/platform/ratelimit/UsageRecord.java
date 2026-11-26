package com.platform.ratelimit;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;

@Entity
@Table(name = "usage_records")
public class UsageRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String userId;
    private String endpoint;
    private int creditsCost;
    private boolean allowed;
    private double remainingCredits;
    private Instant occurredAt;

    protected UsageRecord() {
    }

    public UsageRecord(String userId, String endpoint, int creditsCost,
                        boolean allowed, double remainingCredits, Instant occurredAt) {
        this.userId = userId;
        this.endpoint = endpoint;
        this.creditsCost = creditsCost;
        this.allowed = allowed;
        this.remainingCredits = remainingCredits;
        this.occurredAt = occurredAt;
    }

    public Long getId() { return id; }
    public String getUserId() { return userId; }
    public String getEndpoint() { return endpoint; }
    public int getCreditsCost() { return creditsCost; }
    public boolean isAllowed() { return allowed; }
    public double getRemainingCredits() { return remainingCredits; }
    public Instant getOccurredAt() { return occurredAt; }
}