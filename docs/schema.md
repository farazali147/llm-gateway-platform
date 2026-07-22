## users

Stores all application users.

| Column | Type | Constraints |
|---------|------|-------------|
| id | BIGSERIAL | Primary Key |
| email | VARCHAR(255) | UNIQUE, NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| role | VARCHAR(20) | NOT NULL (EMPLOYEE, ADMIN) |
| plan_name | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP |

---

## plans

Stores rate limit policies.

| Column | Type | Constraints |
|---------|------|-------------|
| plan_name | VARCHAR(20) | Primary Key |
| chats_per_hour | INT | NOT NULL |
| chats_per_day | INT | NOT NULL |
| uploads_per_day | INT | NOT NULL |
| images_per_day | INT | NOT NULL |

---

## Initial Plans

FREE

- chats/hour: 30
- chats/day: 150
- uploads/day: 2
- images/day: 1

PRO

- chats/hour: 500
- chats/day: 5000
- uploads/day: 100
- images/day: 50