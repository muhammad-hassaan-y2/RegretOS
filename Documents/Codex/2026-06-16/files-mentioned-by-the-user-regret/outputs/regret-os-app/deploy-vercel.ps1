param(
  [string]$Environment = "production"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendEnvPath = Join-Path $root "backend\.env"
$stagingRoot = Join-Path $env:TEMP "regret-os-vercel-deploy"

if (-not (Test-Path $backendEnvPath)) {
  throw "backend\.env was not found. Create it before deploying."
}

function Read-DotEnv($path) {
  $values = @{}
  Get-Content $path | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith("#") -or -not $line.Contains("=")) {
      return
    }
    $key, $value = $line.Split("=", 2)
    $values[$key.Trim()] = $value.Trim()
  }
  return $values
}

function Add-VercelEnv($name, $value, $environment) {
  if ([string]::IsNullOrWhiteSpace($value)) {
    return
  }
  $temp = New-TemporaryFile
  try {
    Set-Content -LiteralPath $temp.FullName -Value $value -NoNewline
    Get-Content -LiteralPath $temp.FullName | npx.cmd vercel env add $name $environment
  }
  finally {
    Remove-Item -LiteralPath $temp.FullName -Force
  }
}

$envValues = Read-DotEnv $backendEnvPath

function New-Secret($bytesLength) {
  $bytes = New-Object byte[] $bytesLength
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  try {
    $rng.GetBytes($bytes)
    return [Convert]::ToBase64String($bytes)
  }
  finally {
    $rng.Dispose()
  }
}

$generatedJwt = New-Secret 48
$generatedCron = New-Secret 32

$envToSet = @{
  "ENVIRONMENT" = "production"
  "NEXT_PUBLIC_API_URL" = "/api/backend"
  "DATABASE_URL" = $envValues["DATABASE_URL"]
  "JWT_SECRET_KEY" = $(if ($envValues["JWT_SECRET_KEY"]) { $envValues["JWT_SECRET_KEY"] } else { $generatedJwt })
  "JWT_ALGORITHM" = "HS256"
  "ACCESS_TOKEN_EXPIRE_MINUTES" = "1440"
  "AUTO_CREATE_TABLES" = "false"
  "AI_PROVIDER" = "gemini"
  "GEMINI_API_KEY" = $envValues["GEMINI_API_KEY"]
  "GEMINI_AGENT_MODEL" = $(if ($envValues["GEMINI_AGENT_MODEL"]) { $envValues["GEMINI_AGENT_MODEL"] } else { "gemini-3.5-flash" })
  "GEMINI_AGENT_FALLBACK_MODEL" = $(if ($envValues["GEMINI_AGENT_FALLBACK_MODEL"]) { $envValues["GEMINI_AGENT_FALLBACK_MODEL"] } else { "gemini-2.5-flash" })
  "GEMINI_EMBEDDING_MODEL" = $(if ($envValues["GEMINI_EMBEDDING_MODEL"]) { $envValues["GEMINI_EMBEDDING_MODEL"] } else { "gemini-embedding-2" })
  "USE_GEMINI_AGENT" = "true"
  "EMBEDDING_MODEL" = $(if ($envValues["EMBEDDING_MODEL"]) { $envValues["EMBEDDING_MODEL"] } else { "gemini-embedding-2" })
  "EMBEDDING_DIMENSIONS" = "1536"
  "SIMILARITY_THRESHOLD" = $(if ($envValues["SIMILARITY_THRESHOLD"]) { $envValues["SIMILARITY_THRESHOLD"] } else { "0.72" })
  "MEMORY_ATTACHMENT_SIMILARITY_THRESHOLD" = $(if ($envValues["MEMORY_ATTACHMENT_SIMILARITY_THRESHOLD"]) { $envValues["MEMORY_ATTACHMENT_SIMILARITY_THRESHOLD"] } else { "0.68" })
  "PAPERCLIP_SIMULATION_BUDGET" = $(if ($envValues["PAPERCLIP_SIMULATION_BUDGET"]) { $envValues["PAPERCLIP_SIMULATION_BUDGET"] } else { "24" })
  "PAPERCLIP_ATTACHMENT_BUDGET" = $(if ($envValues["PAPERCLIP_ATTACHMENT_BUDGET"]) { $envValues["PAPERCLIP_ATTACHMENT_BUDGET"] } else { "8" })
  "CRON_SECRET" = $(if ($envValues["CRON_SECRET"]) { $envValues["CRON_SECRET"] } else { $generatedCron })
  "RATE_LIMIT_PER_MINUTE" = "120"
  "REQUIRE_AI_IN_PRODUCTION" = "true"
  "REQUIRE_OPENAI_IN_PRODUCTION" = "false"
  "REQUIRE_SMTP_IN_PRODUCTION" = "false"
}

if (Test-Path $stagingRoot) {
  Remove-Item -LiteralPath $stagingRoot -Recurse -Force
}

New-Item -ItemType Directory -Path $stagingRoot | Out-Null

$excludeDirs = @(
  ".git",
  ".vercel",
  "node_modules",
  ".next",
  "out",
  ".pytest_cache",
  ".venv",
  "__pycache__",
  "data",
  "tests",
  "evals",
  "regret_os_api.egg-info"
)

$excludeFiles = @(
  ".env",
  ".env.local",
  "*.log",
  "*.pyc"
)

robocopy $root $stagingRoot /E /XD $excludeDirs /XF $excludeFiles | Out-Null
$robocopyExit = $LASTEXITCODE
if ($robocopyExit -ge 8) {
  throw "Failed to create clean Vercel deploy staging copy. Robocopy exit code: $robocopyExit"
}

Push-Location $stagingRoot
try {
  npx.cmd vercel link --yes
  foreach ($item in $envToSet.GetEnumerator()) {
    Add-VercelEnv $item.Key $item.Value $Environment
  }
  npx.cmd vercel deploy --prod --yes
}
finally {
  Pop-Location
}
