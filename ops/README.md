# Daily alert routing on Windows

The Windows Scheduled Task runs `%USERPROFILE%\ai-patchlab-daily\run-daily.ps1`
outside the checkout. [The launcher patch](daily-orca-handoff.patch) routes
`Action requise` to the local `PatchLab-Securite` bot's Home Chat as an Orca
`handoff`. The handoff wakes the bot for triage and carries the verdict, log
path, and any pending questions. The reminder toast points to the same bot.
Orca 1.4.287 documents this wake behavior in `orca orchestration send --help`.
The [bot recipient code](https://github.com/stablyai/orca/blob/v1.4.287/src/main/runtime/rpc/methods/orchestration/messaging/bot-recipient.ts)
also handles a sender without an Orca session, as used by the Scheduled Task.

## Validate a staging copy

From the repository root in Windows PowerShell, copy the launcher and its
fixture harness to a temporary directory. The patch expects the launcher with
the November 30 verdict toast.

```powershell
$patch = (Resolve-Path 'ops/daily-orca-handoff.patch').Path
$installed = Join-Path $env:USERPROFILE 'ai-patchlab-daily'
$staging = Join-Path $env:TEMP ('patchlab-alert-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $staging | Out-Null
Copy-Item -LiteralPath (Join-Path $installed 'run-daily.ps1'), (Join-Path $installed 'test-daily.ps1') -Destination $staging
git -C $staging -c core.autocrlf=false apply --check $patch
if ($LASTEXITCODE) { throw 'The launcher does not match the patch baseline.' }
git -C $staging -c core.autocrlf=false apply $patch
if ($LASTEXITCODE) { throw 'The patch did not apply.' }

$harness = Join-Path $staging 'test-daily.ps1'
$previousTemp = $env:TEMP
try {
    $env:TEMP = $staging
    foreach ($scenario in 'questions-xml', 'fallback-action', 'pause-start', 'ok', 'limit') {
        powershell.exe -NoProfile -NonInteractive -File $harness -Scenario $scenario
    }
} finally {
    $env:TEMP = $previousTemp
}
```

These fixture scenarios use a Claude stub and `-DryRun`. Each action case
should print one reminder toast and one would-be Orca command with
`--to bot:PatchLab-Securite` and `--type handoff`. The normal and usage-limit cases
should print a short toast and no Orca command.

Deployment requires a separate update of the installed launcher. Merging this
patch into the repository only makes it available for that update.
