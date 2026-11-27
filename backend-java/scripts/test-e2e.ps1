param(
    [string]$BaseUrl = "http://localhost:8080",
    [string]$Email = "e2e-$([DateTime]::UtcNow.Ticks)@example.com",
    [string]$Password = "ChangeMe123!",
    [string]$Question = "What are the default size limits for file uploads and total request size for multipart uploads on the OpenAI-compatible API endpoints?"
)

$ErrorActionPreference = "Stop"

if ($Email -notmatch '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$') {
    throw "Email must be a valid email address."
}

function Invoke-JsonRequest {
    param(
        [string]$Method,
        [string]$Uri,
        [object]$Body,
        [hashtable]$Headers = @{}
    )

    $json = $Body | ConvertTo-Json -Depth 20 -Compress
    try {
        return Invoke-RestMethod -Method $Method -Uri $Uri -Headers $Headers -ContentType "application/json" -Body $json
    }
    catch {
        if ($_.Exception.Response) {
            $status = [int]$_.Exception.Response.StatusCode
            $reader = [System.IO.StreamReader]::new($_.Exception.Response.GetResponseStream())
            $errorBody = $reader.ReadToEnd()
            $reader.Dispose()
            throw "HTTP $status calling $Uri : $errorBody"
        }
        throw
    }
}

Write-Host "1/6 Signing up a unique test user"
$null = Invoke-JsonRequest -Method Post -Uri "$BaseUrl/api/auth/signup" -Body @{
    email = $Email
    password = $Password
}

Write-Host "2/6 Logging in and verifying persisted credentials"
$login = Invoke-JsonRequest -Method Post -Uri "$BaseUrl/api/auth/login" -Body @{
    email = $Email
    password = $Password
}
if ([string]::IsNullOrWhiteSpace($login.token)) {
    throw "Login response did not contain a JWT token."
}

$headers = @{ Authorization = "Bearer $($login.token)" }
$correlationId = "interview-$([DateTime]::UtcNow.Ticks)"

Write-Host "3/6 Confirming unauthenticated Research is rejected"
$researchBody = @{ question = $Question } | ConvertTo-Json -Compress
$unauthorizedRejected = $false
try {
    $null = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/agents/research" -ContentType "application/json" -Body $researchBody
}
catch {
    $response = $_.Exception.Response
    if ($null -ne $response -and [int]$response.StatusCode -eq 401) {
        $unauthorizedRejected = $true
    }
    else {
        throw
    }
}
if (-not $unauthorizedRejected) {
    throw "Research accepted a request without a JWT."
}
Write-Host "PASS: unauthenticated Research returned HTTP 401."

Write-Host "4/6 Running authenticated RAG Chat"
$chat = Invoke-JsonRequest -Method Post -Uri "$BaseUrl/api/chat" -Headers $headers -Body @{
    message = $Question
    conversationId = $correlationId
}
if ([string]::IsNullOrWhiteSpace($chat.answer)) {
    throw "Chat response did not contain an answer."
}
if ($null -eq $chat.sources -or $chat.sources.Count -lt 1) {
    throw "Chat response did not contain retrieved sources."
}
Write-Host "PASS: Chat returned an answer and $($chat.sources.Count) source(s)."

Write-Host "5/6 Running authenticated Investigator -> Analyst Research"
$research = Invoke-JsonRequest -Method Post -Uri "$BaseUrl/api/agents/research" -Headers $headers -Body @{
    question = $Question
    correlationId = $correlationId
}
if ($research.correlationId -ne $correlationId) {
    throw "Research response did not preserve the correlation ID."
}
if ($research.status -ne "COMPLETED") {
    $failureDetails = [pscustomobject]@{
        Status = $research.status
        EvidenceGaps = $research.evidenceGaps
        Limitations = $research.limitations
        InvestigatorIterations = $research.investigatorIterations
        InvestigatorToolCalls = $research.investigatorToolCalls
        InvestigatorModelCalls = $research.investigatorModelCalls
        AnalystModelCalls = $research.analystModelCalls
    } | ConvertTo-Json -Compress
    throw "Research did not complete successfully: $failureDetails"
}
if ([string]::IsNullOrWhiteSpace($research.answer)) {
    throw "Research response did not contain an answer."
}
if ($null -eq $research.citations -or $research.citations.Count -lt 1) {
    throw "Completed Research response did not contain citations."
}
if ($research.investigatorToolCalls -lt 1 -or $research.investigatorToolCalls -gt 8) {
    throw "Investigator tool calls were outside the configured safety budget."
}
if ($research.investigatorIterations -lt 1 -or $research.investigatorIterations -gt 2) {
    throw "Investigator iterations were outside the configured safety budget."
}
if ($research.totalDurationMs -le 0) {
    throw "Research response did not report a positive end-to-end duration."
}

Write-Host "6/6 Verifying allowed requests were recorded in PostgreSQL"
$usageCount = docker exec enterprise-postgres psql -U postgres -d enterprise_ai -tAc "SELECT COUNT(*) FROM usage_records WHERE user_id = '$Email' AND allowed = TRUE AND endpoint IN ('/api/chat', '/api/agents/research');"
if ($LASTEXITCODE -ne 0) {
    throw "Could not query PostgreSQL usage records."
}
if ([int]$usageCount.Trim() -lt 2) {
    throw "Expected persisted usage rows for Research and Chat; found $($usageCount.Trim())."
}

[pscustomobject]@{
    Result = "PASS"
    Email = $Email
    Role = $login.role
    ResearchStatus = $research.status
    ResearchToolCalls = $research.investigatorToolCalls
    ResearchIterations = $research.investigatorIterations
    ResearchModelCalls = $research.investigatorModelCalls + $research.analystModelCalls
    ResearchDurationMs = $research.totalDurationMs
    ResearchCitationCount = $research.citations.Count
    ChatSourceCount = $chat.sources.Count
    PersistedUsageRows = [int]$usageCount.Trim()
} | Format-List

Write-Host "JWT and password intentionally omitted from output."
