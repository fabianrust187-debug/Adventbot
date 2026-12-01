$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Run install.ps1 first' }
$Name = 'AdventBot-2026-Daily'
$Action = New-ScheduledTaskAction -Execute $Python -Argument ('"' + (Join-Path $Root 'adventbot.py') + '"') -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -Daily -At '06:00'
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
$Principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType S4U -RunLevel Limited
Register-ScheduledTask -TaskName $Name -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description 'AdventBot local checklist; no network submission' -Force
Write-Host 'Task registered for 06:00 VPS local time. Verify timezone and run once manually.'
