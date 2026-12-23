<#
.SYNOPSIS
  Install or update the user skills and agents shipped in user-skills/ into ~/.claude.

.DESCRIPTION
  Copies user-skills\skills\<name> to <home>\.claude\skills\<name> and
  user-skills\agents\*.md to <home>\.claude\agents\ (their LICENSE goes along as
  user-skills-agents-LICENSE, a non-.md name Claude Code ignores), replacing the
  {{SKILLS_DIR}} placeholder with the real skills folder. A skill folder or
  agent file that already exists and differs is backed up first to
  <home>\.claude\backups\user-skills-<timestamp>\ and then replaced. Skills
  and agents that are not in the repo are never touched.
  Machine override: when <home>\.fabstra-local\skills\<name>\ exists and
  contains at least one non-cache file, that folder is installed for skill
  <name> instead of the repo's copy (in ~/.claude and, with -SyncAntigravity,
  ~/.gemini and ~/.agents/skills/), so a machine that tailors a skill keeps its
  copy on every re-run. Empty or cache-only override folders are ignored with a
  warning so they never delete an installed skill. Machines without overrides
  are unaffected.
  Skipped skills: auto-orchestrate is never installed (each machine keeps its
  own router), nor is any skill named one per line in
  <home>\.fabstra-local\skip-skills.txt.
  Windows PowerShell 5.1 compatible.

.PARAMETER DryRun
  Print what would change; write nothing.

.PARAMETER Home
  Install under this folder instead of your user profile (for testing).

.PARAMETER SyncAntigravity
  Also mirror fabstra and user skills into ~/.gemini/config/skills (and shared agent skills into ~/.agents/skills/),
  and junction existing T3 Code Antigravity provider config/skills folders to ~/.gemini/config/skills.

.PARAMETER SyncT3Themes
  Also copy custom T3 Code themes from t3-code\themes\ into ~/.t3/userdata/themes\ (backing up modified files first).

.PARAMETER SyncNeonAgents
  Also install t3-code\neon-AGENTS.template.md into ~/.gemini/AGENTS.md and existing T3 Code Antigravity provider
  folders (backing up modified files first), and include auto-orchestrate unless skipped via skip-skills.txt.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\install-user-skills.ps1 -DryRun
  powershell -ExecutionPolicy Bypass -File scripts\install-user-skills.ps1 -SyncAntigravity -SyncT3Themes
  powershell -ExecutionPolicy Bypass -File scripts\install-user-skills.ps1 -SyncAntigravity -SyncT3Themes -SyncNeonAgents
#>
param(
    [switch]$DryRun,
    [Alias('Home')][string]$TargetHome,
    [switch]$SyncAntigravity,
    [switch]$SyncT3Themes,
    [switch]$SyncNeonAgents
)

$ErrorActionPreference = 'Stop'
$Placeholder = '{{SKILLS_DIR}}'
$CacheDirs = @('__pycache__', '.pytest_cache')

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SrcRoot = Join-Path $RepoRoot 'user-skills'
$SrcSkills = Join-Path $SrcRoot 'skills'
$SrcAgents = Join-Path $SrcRoot 'agents'
if (-not (Test-Path -LiteralPath $SrcSkills -PathType Container)) {
    throw "No user-skills\skills folder at $SrcSkills - run this from a clone of the repo."
}

if ([string]::IsNullOrEmpty($TargetHome)) { $TargetHome = $HOME }
if ([string]::IsNullOrEmpty($TargetHome)) { $TargetHome = [Environment]::GetFolderPath('UserProfile') }
$TargetHome = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($TargetHome)
$TargetHome = [System.IO.Path]::GetFullPath($TargetHome).TrimEnd('\')
$ClaudeDir = Join-Path $TargetHome '.claude'
$DstSkills = Join-Path $ClaudeDir 'skills'
$DstAgents = Join-Path $ClaudeDir 'agents'
$LocalSkills = Join-Path $TargetHome '.fabstra-local\skills'
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
# Skills this installer never writes by default (here or in ~/.gemini): the machine keeps its own copy
# unless -SyncNeonAgents is passed (or skip-skills.txt explicitly lists it).
[string[]]$SkipSkills = if ($SyncNeonAgents) { @() } else { @('auto-orchestrate') }
$AgentsSkillsNames = @(
    'ab-vote', 'anatomy', 'cinetic-studio', 'create-verification-skill',
    'fde-agent-delivery', 'flight-deck', 'harden', 'inspicado',
    'match-reference', 'maxout', 'nano-banana-parallax', 'nanolize',
    'recall', 'scannable', 'unhobble', 'video-notes', 'why', 'zoom-out'
)
$SkipFile = Join-Path $TargetHome '.fabstra-local\skip-skills.txt'
if (Test-Path -LiteralPath $SkipFile -PathType Leaf) {
    foreach ($l in Get-Content -LiteralPath $SkipFile) { $t = $l.Trim(); if ($t -and -not $t.StartsWith('#')) { $SkipSkills += $t } }
}
$BackupRoot = Join-Path $ClaudeDir "backups\user-skills-$Stamp"
$Utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$Sha = [System.Security.Cryptography.SHA256]::Create()
$script:BackedUp = 0

function Get-ExpectedBytes([string]$Path) {
    # File bytes as they should land: the placeholder replaced in UTF-8 text files.
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ([Array]::IndexOf($bytes, [byte]0) -ge 0) { return ,$bytes }
    try { $text = $Utf8Strict.GetString($bytes) } catch { return ,$bytes }
    if ($text.IndexOf($Placeholder) -lt 0) { return ,$bytes }
    return ,$Utf8NoBom.GetBytes($text.Replace($Placeholder, $DstSkills))
}

function Get-Hash([byte[]]$Bytes) {
    return [System.BitConverter]::ToString($Sha.ComputeHash($Bytes))
}

function Get-RelFiles([string]$Root) {
    # Relative paths of every file under $Root, skipping test caches.
    $list = @()
    if (-not (Test-Path -LiteralPath $Root -PathType Container)) { return $list }
    $prefix = $Root.TrimEnd('\').Length + 1
    foreach ($f in Get-ChildItem -LiteralPath $Root -Recurse -File -Force) {
        $rel = $f.FullName.Substring($prefix)
        $parts = $rel.Split('\')
        $skip = $false
        foreach ($p in $parts) { if ($CacheDirs -contains $p) { $skip = $true } }
        if (-not $skip) { $list += $rel }
    }
    return $list
}

function Get-SkillSource([string]$Name, [string]$RepoDir) {
    # This machine's own copy of a repo skill wins over the repo's (see .DESCRIPTION).
    # Ignore empty or cache-only override folders so they never delete an installed skill.
    $local = Join-Path $LocalSkills $Name
    if (Test-Path -LiteralPath $local -PathType Container) {
        if (@(Get-RelFiles $local).Count -gt 0) { return $local }
        Write-Host ("  warn   empty local override ignored for {0} ({1}); using repo copy" -f $Name, $local)
    }
    return $RepoDir
}

function Get-SkillNote([string]$Name, [string]$SourceDir) {
    if ($SourceDir -eq (Join-Path $LocalSkills $Name)) { return ' (local override)' }
    return ''
}

function Backup-Item([string]$Path, [string]$Sub) {
    $dest = Join-Path $BackupRoot $Sub
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    Copy-Item -LiteralPath $Path -Destination $dest -Recurse -Force
    $script:BackedUp++
}

function Write-Bytes([string]$Path, [byte[]]$Bytes) {
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    [System.IO.File]::WriteAllBytes($Path, $Bytes)
}

if ($DryRun) { $mode = 'DRY RUN - nothing is written' } else { $mode = 'install' }
Write-Host "user-skills $mode"
Write-Host "  from   $SrcRoot"
Write-Host "  skills $DstSkills"
Write-Host "  agents $DstAgents"

$counts = @{ new = 0; updated = 0; unchanged = 0 }

foreach ($skill in Get-ChildItem -LiteralPath $SrcSkills -Directory | Sort-Object Name) {
    $name = $skill.Name
    if ($SkipSkills -contains $name) { Write-Host ("  skill  {0,-10} {1}" -f 'skipped', $name); continue }
    $dst = Join-Path $DstSkills $name
    $srcDir = Get-SkillSource $name $skill.FullName
    $note = Get-SkillNote $name $srcDir
    $expected = @{}
    foreach ($rel in Get-RelFiles $srcDir) {
        $expected[$rel] = Get-ExpectedBytes (Join-Path $srcDir $rel)
    }
    $exists = Test-Path -LiteralPath $dst -PathType Container
    $added = 0; $changed = 0; $removed = 0
    if ($exists) {
        $have = Get-RelFiles $dst
        foreach ($rel in $have) {
            if (-not $expected.ContainsKey($rel)) { $removed++ }
        }
        foreach ($rel in $expected.Keys) {
            $p = Join-Path $dst $rel
            if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $added++; continue }
            if ((Get-Hash ([System.IO.File]::ReadAllBytes($p))) -ne (Get-Hash $expected[$rel])) { $changed++ }
        }
    }
    if (-not $exists) {
        $status = 'new'
        $detail = "($($expected.Count) files)"
    } elseif (($added + $changed + $removed) -eq 0) {
        $status = 'unchanged'
        $detail = ''
    } else {
        $status = 'updated'
        $detail = "($changed changed, $added added, $removed removed; backup first)"
    }
    $counts[$status]++
    Write-Host ("  skill  {0,-10} {1}{2} {3}" -f $status, $name, $note, $detail)
    if ($DryRun -or $status -eq 'unchanged') { continue }
    if ($exists) {
        Backup-Item $dst ("skills\" + $name)
        Remove-Item -LiteralPath $dst -Recurse -Force
    }
    foreach ($rel in $expected.Keys) { Write-Bytes (Join-Path $dst $rel) $expected[$rel] }
}

if (Test-Path -LiteralPath $SrcAgents -PathType Container) {
    $agentItems = @()
    foreach ($a in Get-ChildItem -LiteralPath $SrcAgents -File -Filter '*.md' | Sort-Object Name) {
        $agentItems += ,@($a.FullName, $a.Name)
    }
    # The agents' licence travels with them under a non-.md name, so Claude Code never loads it as an agent.
    $lic = Join-Path $SrcAgents 'LICENSE'
    if (Test-Path -LiteralPath $lic -PathType Leaf) { $agentItems += ,@($lic, 'user-skills-agents-LICENSE') }
    foreach ($item in $agentItems) {
        $name = $item[1]
        $dst = Join-Path $DstAgents $name
        $bytes = Get-ExpectedBytes $item[0]
        if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
            $status = 'new'
        } elseif ((Get-Hash ([System.IO.File]::ReadAllBytes($dst))) -eq (Get-Hash $bytes)) {
            $status = 'unchanged'
        } else {
            $status = 'updated'
        }
        $counts[$status]++
        Write-Host ("  agent  {0,-10} {1}" -f $status, $name)
        if ($DryRun -or $status -eq 'unchanged') { continue }
        if ($status -eq 'updated') { Backup-Item $dst ("agents\" + $name) }
        Write-Bytes $dst $bytes
    }
}

function Sync-DirFromMap([string]$Kind, [string]$Name, [string]$DstDir, [hashtable]$Expected, [string]$BackupSub) {
    $exists = Test-Path -LiteralPath $DstDir -PathType Container
    $added = 0; $changed = 0; $removed = 0
    if ($exists) {
        $have = Get-RelFiles $DstDir
        foreach ($rel in $have) {
            if (-not $Expected.ContainsKey($rel)) { $removed++ }
        }
        foreach ($rel in $Expected.Keys) {
            $p = Join-Path $DstDir $rel
            if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $added++; continue }
            if ((Get-Hash ([System.IO.File]::ReadAllBytes($p))) -ne (Get-Hash $Expected[$rel])) { $changed++ }
        }
    }
    if (-not $exists) {
        $status = 'new'
        $detail = "($($Expected.Count) files)"
    } elseif (($added + $changed + $removed) -eq 0) {
        $status = 'unchanged'
        $detail = ''
    } else {
        $status = 'updated'
        $detail = "($changed changed, $added added, $removed removed; backup first)"
    }
    $counts[$status]++
    Write-Host ("  {0,-6} {1,-10} {2} {3}" -f $Kind, $status, $Name, $detail)
    if ($DryRun -or $status -eq 'unchanged') { return }
    if ($exists) {
        Backup-Item $DstDir $BackupSub
        Remove-Item -LiteralPath $DstDir -Recurse -Force
    }
    foreach ($rel in $Expected.Keys) { Write-Bytes (Join-Path $DstDir $rel) $Expected[$rel] }
}

if ($SyncAntigravity) {
    $GeminiSkills = Join-Path $TargetHome '.gemini\config\skills'
    Write-Host "  gemini $GeminiSkills"
    $FabstraSrc = Join-Path $RepoRoot 'skills\fabstra'
    if (Test-Path -LiteralPath $FabstraSrc -PathType Container) {
        $expFab = @{}
        foreach ($rel in Get-RelFiles $FabstraSrc) {
            $expFab[$rel] = Get-ExpectedBytes (Join-Path $FabstraSrc $rel)
        }
        Sync-DirFromMap 'gemini' 'fabstra' (Join-Path $GeminiSkills 'fabstra') $expFab 'gemini-skills\fabstra'
    }
    foreach ($skill in Get-ChildItem -LiteralPath $SrcSkills -Directory | Sort-Object Name) {
        $name = $skill.Name
        if ($SkipSkills -contains $name) { Write-Host ("  gemini {0,-10} {1}" -f 'skipped', $name); continue }
        $srcDir = Get-SkillSource $name $skill.FullName
        $note = Get-SkillNote $name $srcDir
        $exp = @{}
        foreach ($rel in Get-RelFiles $srcDir) {
            $exp[$rel] = Get-ExpectedBytes (Join-Path $srcDir $rel)
        }
        Sync-DirFromMap 'gemini' ($name + $note) (Join-Path $GeminiSkills $name) $exp ("gemini-skills\" + $name)
        if ($AgentsSkillsNames -contains $name) {
            $agentsDst = Join-Path $TargetHome ('.agents\skills\' + $name)
            Sync-DirFromMap 'agents' ($name + $note) $agentsDst $exp ('agents-skills\' + $name)
        }
    }
    $AgRoot = Join-Path $TargetHome '.t3\userdata\providers\antigravity'
    if (Test-Path -LiteralPath $AgRoot -PathType Container) {
        if (-not $DryRun -and -not (Test-Path -LiteralPath $GeminiSkills -PathType Container)) {
            New-Item -ItemType Directory -Force -Path $GeminiSkills | Out-Null
        }
        foreach ($prov in Get-ChildItem -LiteralPath $AgRoot -Directory | Sort-Object Name) {
            $cfg = Join-Path $prov.FullName 'config'
            $link = Join-Path $cfg 'skills'
            $alreadyLinked = $false
            if (Test-Path -LiteralPath $link) {
                $item = Get-Item -LiteralPath $link -Force
                if ($item.LinkType -and ($item.Target -contains $GeminiSkills)) { $alreadyLinked = $true }
            }
            if ($alreadyLinked) {
                Write-Host ("  t3-ag  {0,-10} {1}" -f 'unchanged', $prov.Name)
            } else {
                Write-Host ("  t3-ag  {0,-10} {1} (-> .gemini\config\skills)" -f 'linked', $prov.Name)
                if (-not $DryRun) {
                    if (-not (Test-Path -LiteralPath $cfg)) { New-Item -ItemType Directory -Force -Path $cfg | Out-Null }
                    if (Test-Path -LiteralPath $link) {
                        $existingItem = Get-Item -LiteralPath $link -Force
                        if ($existingItem.LinkType) {
                            $existingItem.Delete()
                        } else {
                            Backup-Item $link ("t3-ag-" + $prov.Name + "\skills")
                            Remove-Item -LiteralPath $link -Recurse -Force
                        }
                    }
                    New-Item -ItemType Junction -Path $link -Target $GeminiSkills | Out-Null
                }
            }
        }
    }
}

if ($SyncT3Themes) {
    $SrcThemes = Join-Path $RepoRoot 't3-code\themes'
    $DstThemes = Join-Path $TargetHome '.t3\userdata\themes'
    if (Test-Path -LiteralPath $SrcThemes -PathType Container) {
        Write-Host "  themes $DstThemes"
        foreach ($tf in Get-ChildItem -LiteralPath $SrcThemes -File -Filter '*.json' | Sort-Object Name) {
            $dst = Join-Path $DstThemes $tf.Name
            $bytes = [System.IO.File]::ReadAllBytes($tf.FullName)
            if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
                $status = 'new'
            } elseif ((Get-Hash ([System.IO.File]::ReadAllBytes($dst))) -eq (Get-Hash $bytes)) {
                $status = 'unchanged'
            } else {
                $status = 'updated'
            }
            $counts[$status]++
            Write-Host ("  theme  {0,-10} {1}" -f $status, $tf.Name)
            if ($DryRun -or $status -eq 'unchanged') { continue }
            if ($status -eq 'updated') { Backup-Item $dst ("t3-themes\" + $tf.Name) }
            Write-Bytes $dst $bytes
        }
    }
}

if ($SyncNeonAgents) {
    $SrcNeonAgents = Join-Path $RepoRoot 't3-code\neon-AGENTS.template.md'
    if (Test-Path -LiteralPath $SrcNeonAgents -PathType Leaf) {
        $neonBytes = Get-ExpectedBytes $SrcNeonAgents
        $neonTargets = @(
            @{ Kind = 'gemini'; Label = '.gemini\AGENTS.md'; Path = (Join-Path $TargetHome '.gemini\AGENTS.md'); Backup = 'gemini\AGENTS.md' }
        )
        $AgRoot = Join-Path $TargetHome '.t3\userdata\providers\antigravity'
        if (Test-Path -LiteralPath $AgRoot -PathType Container) {
            foreach ($prov in Get-ChildItem -LiteralPath $AgRoot -Directory | Sort-Object Name) {
                $neonTargets += @{
                    Kind = 't3-ag'
                    Label = ($prov.Name + '\AGENTS.md')
                    Path = (Join-Path $prov.FullName 'AGENTS.md')
                    Backup = ('t3-ag-' + $prov.Name + '\AGENTS.md')
                }
            }
        }
        Write-Host "  neon   $SrcNeonAgents"
        foreach ($t in $neonTargets) {
            $dst = $t.Path
            if (-not (Test-Path -LiteralPath $dst -PathType Leaf)) {
                $status = 'new'
            } elseif ((Get-Hash ([System.IO.File]::ReadAllBytes($dst))) -eq (Get-Hash $neonBytes)) {
                $status = 'unchanged'
            } else {
                $status = 'updated'
            }
            $counts[$status]++
            Write-Host ("  {0,-6} {1,-10} {2}" -f $t.Kind, $status, $t.Label)
            if ($DryRun -or $status -eq 'unchanged') { continue }
            if ($status -eq 'updated') { Backup-Item $dst $t.Backup }
            Write-Bytes $dst $neonBytes
        }
    }
}

Write-Host ("Summary: {0} new, {1} updated, {2} unchanged." -f $counts['new'], $counts['updated'], $counts['unchanged'])
if ($DryRun) {
    Write-Host 'Dry run: nothing was written.'
} elseif ($script:BackedUp -gt 0) {
    Write-Host "Backup of what was replaced: $BackupRoot"
} else {
    Write-Host 'Nothing existing was replaced, so no backup was needed.'
}
Write-Host 'Skills and agents that are not in the repo were left alone.'
