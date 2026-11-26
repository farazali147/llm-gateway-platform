-- KEYS[1]  = bucket hash key ("ratelimit:{userId}")
-- ARGV[1]  = capacity (max tokens / burst size)
-- ARGV[2]  = refill_per_second
-- ARGV[3]  = cost of this request
-- ARGV[4]  = now (epoch seconds)
-- returns {allowed (0/1), remaining_tokens}

local bucket = redis.call("HMGET", KEYS[1], "tokens", "ts")
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local cost = tonumber(ARGV[3])
local now = tonumber(ARGV[4])

local tokens = tonumber(bucket[1])
local last_ts = tonumber(bucket[2])

if tokens == nil then
    -- first time we've seen this user: start with a full bucket
    tokens = capacity
    last_ts = now
end

local elapsed = math.max(0, now - last_ts)
tokens = math.min(capacity, tokens + elapsed * refill_rate)

local allowed = 0
if tokens >= cost then
    tokens = tokens - cost
    allowed = 1
end

redis.call("HMSET", KEYS[1], "tokens", tostring(tokens), "ts", tostring(now))
redis.call("EXPIRE", KEYS[1], 172800) -- 48h idle cleanup only, not part of the algorithm

return {allowed, tostring(tokens)}