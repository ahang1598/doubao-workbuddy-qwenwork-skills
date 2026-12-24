[CmdletBinding()]
param(
    [string]$ExpertRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
$errors = [System.Collections.Generic.List[string]]::new()
$warnings = [System.Collections.Generic.List[string]]::new()

function Add-Error([string]$Message) { $errors.Add($Message) }
function Add-Warning([string]$Message) { $warnings.Add($Message) }
function Require-File([string]$Path, [string]$Label) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        Add-Error "$Label missing: $Path"
        return $false
    }
    return $true
}

$pluginPath = Join-Path $ExpertRoot '.codebuddy-plugin\plugin.json'
if (-not (Require-File $pluginPath 'plugin.json')) { exit 1 }

try {
    $plugin = Get-Content -Raw -LiteralPath $pluginPath | ConvertFrom-Json
} catch {
    Add-Error "plugin.json is not valid JSON: $($_.Exception.Message)"
    $plugin = $null
}

if ($null -ne $plugin) {
    $required = @('name','version','description','author','agents','expertType','agentName','displayName','profession','displayDescription','avatar','categoryId','defaultInitPrompt','plugin','tags','quickPrompts')
    foreach ($field in $required) {
        if ($null -eq $plugin.$field) { Add-Error "Required field missing: $field" }
    }

    if ($plugin.name -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') { Add-Error 'name must be kebab-case' }
    if ($plugin.version -notmatch '^\d+\.\d+\.\d+$') { Add-Error 'version must use semantic version format' }
    if ($plugin.expertType -ne 'agent') { Add-Error 'expertType must be agent' }
    if ($plugin.plugin -ne $plugin.name) { Add-Error 'plugin must match name' }
    if ($plugin.categoryId -ne '02-Engineering') { Add-Error 'Java expert categoryId should be 02-Engineering' }
    if (@($plugin.tags).Count -ne 3) { Add-Error 'tags must contain exactly 3 items' }
    if (@($plugin.quickPrompts).Count -ne 3) { Add-Error 'quickPrompts must contain exactly 3 items' }
    if ($plugin.defaultInitPrompt.zh -ne $plugin.quickPrompts[0].zh -or $plugin.defaultInitPrompt.en -ne $plugin.quickPrompts[0].en) {
        Add-Error 'defaultInitPrompt must exactly match the first quickPrompts item'
    }

    $zhLength = ([string]$plugin.displayDescription.zh).Length
    if ($zhLength -lt 40 -or $zhLength -gt 50) {
        Add-Error "displayDescription.zh length must be 40-50 characters; actual: $zhLength"
    }

    if ($plugin.author.email -eq 'replace-me@example.com' -or $plugin.author.name -like 'Replace With*') {
        Add-Warning 'Replace placeholder author name/email before public marketplace submission.'
    }

    foreach ($agentRel in @($plugin.agents)) {
        $agentPath = Join-Path $ExpertRoot ($agentRel -replace '^\.\/', '')
        if (Require-File $agentPath 'Agent definition') {
            $agentText = Get-Content -Raw -LiteralPath $agentPath
            foreach ($pattern in @(
                "(?m)^name:\s*$([regex]::Escape($plugin.agentName))\s*$",
                '(?m)^description:\s*.+$',
                '(?m)^displayName:\s*$',
                '(?m)^profession:\s*$'
            )) {
                if ($agentText -notmatch $pattern) { Add-Error "Agent frontmatter check failed: $pattern" }
            }
            if ($plugin.agentName -ne [IO.Path]::GetFileNameWithoutExtension($agentPath)) {
                Add-Error 'agentName must match the Agent filename'
            }
            $frontmatter = [regex]::Match($agentText, '(?s)\A---\s*(.*?)\s*---').Groups[1].Value
            if ($frontmatter -match '(?m)^tools\s*:') {
                Add-Error 'Agent frontmatter must not declare tools; WorkBuddy assigns tools automatically'
            }
        }
    }

    foreach ($skillRel in @($plugin.skills)) {
        $skillRoot = Join-Path $ExpertRoot ($skillRel -replace '^\.\/', '')
        $skillPath = Join-Path $skillRoot 'SKILL.md'
        if (Require-File $skillPath 'Skill definition') {
            $skillText = Get-Content -Raw -LiteralPath $skillPath
            foreach ($field in @('description','description_zh','description_en','version','author')) {
                if ($skillText -notmatch "(?m)^$([regex]::Escape($field)):\s*.+$") {
                    Add-Error "Skill frontmatter field missing or empty: $field"
                }
            }
            $resourceLinks = [regex]::Matches($skillText, '@(?:references|templates)/[A-Za-z0-9._/-]+\.md')
            foreach ($match in $resourceLinks) {
                $resourcePath = Join-Path $skillRoot $match.Value.Substring(1)
                [void](Require-File $resourcePath 'Skill resource')
            }
            if ($skillText -match '(?m)^author:\s*Replace With') {
                Add-Warning 'Replace the Skill author before public marketplace submission.'
            }
        }
    }

    $avatarPath = Join-Path $ExpertRoot $plugin.avatar
    if (Require-File $avatarPath 'Avatar') {
        $avatarInfo = Get-Item -LiteralPath $avatarPath
        if ($avatarInfo.Length -gt 500KB) { Add-Error "Avatar exceeds 500KB: $($avatarInfo.Length) bytes" }
        try {
            Add-Type -AssemblyName System.Drawing
            $image = [System.Drawing.Image]::FromFile($avatarPath)
            try {
                if ($image.Width -ne 512 -or $image.Height -ne 512) {
                    Add-Error "Avatar must be 512x512; actual: $($image.Width)x$($image.Height)"
                }
            } finally {
                $image.Dispose()
            }
        } catch {
            Add-Error "Unable to inspect avatar dimensions: $($_.Exception.Message)"
        }
    }
}

Write-Host "Expert root: $ExpertRoot"
Write-Host "Errors: $($errors.Count)"
foreach ($item in $errors) { Write-Host "  ERROR: $item" -ForegroundColor Red }
Write-Host "Warnings: $($warnings.Count)"
foreach ($item in $warnings) { Write-Host "  WARNING: $item" -ForegroundColor Yellow }

if ($errors.Count -gt 0) { exit 1 }
Write-Host 'VALIDATION=PASS' -ForegroundColor Green
