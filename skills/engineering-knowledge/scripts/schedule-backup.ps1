#requires -Version 5.1
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$Root,
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{64}$')][string]$Pin,
    [DayOfWeek]$Day = 'Friday',
    [ValidatePattern('^([01]\d|2[0-3]):[0-5]\d$')][string]$At = '17:30',
    [ValidatePattern('^[a-zA-Z0-9_-]{1,80}$')][string]$Name = 'EngineeringKnowledgeBackup'
)
$ErrorActionPreference = 'Stop'
$rootPath = (Resolve-Path -LiteralPath $Root).Path
$scriptPath = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'backup.py')).Path
$python = & python -B -X utf8 -c 'import sys; print(sys.executable)'
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python)) { throw 'Python not found' }
$pythonw = Join-Path (Split-Path -Parent $python) 'pythonw.exe'
if (Test-Path -LiteralPath $pythonw -PathType Leaf) { $python = $pythonw }
if ((Get-Content -LiteralPath (Join-Path $rootPath 'backup-state.json') -Raw -Encoding UTF8 | ConvertFrom-Json).pin -cne $Pin) {
    throw 'Backup binding changed. Check the configured destination.'
}
if (Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue) { throw 'Task already exists' }
$arguments = '-B -X utf8 "{0}" run "{1}" --pin {2}' -f $scriptPath,$rootPath,$Pin
$action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $Day -At ([datetime]::ParseExact($At,'HH:mm',[Globalization.CultureInfo]::InvariantCulture))
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
if ($PSCmdlet.ShouldProcess($Name, "Register weekly Markdown backup on $Day at $At")) {
    Register-ScheduledTask -TaskName $Name -Action $action -Trigger $trigger -Settings $settings -Principal $principal | Out-Null
    Get-ScheduledTaskInfo -TaskName $Name | Select-Object TaskName,NextRunTime,LastTaskResult
}
