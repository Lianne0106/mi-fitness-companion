# Register Windows Scheduled Task for periodic health data refresh.
# Run once: powershell -ExecutionPolicy Bypass -File register-task.ps1
#
# This creates a task that runs health-refresh.bat 3 times a day
# (8:07, 14:07, 20:07) so your agent always has fresh data.

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BatPath = Join-Path $ScriptDir "health-refresh.bat"

$action = New-ScheduledTaskAction -Execute $BatPath
$trigger1 = New-ScheduledTaskTrigger -Daily -At "08:07"
$trigger2 = New-ScheduledTaskTrigger -Daily -At "14:07"
$trigger3 = New-ScheduledTaskTrigger -Daily -At "20:07"
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName "Mi-Fitness-Health-Refresh" `
    -Action $action `
    -Trigger $trigger1, $trigger2, $trigger3 `
    -Settings $settings `
    -Force

Write-Host "Task 'Mi-Fitness-Health-Refresh' registered. Runs daily at 08:07, 14:07, 20:07."
Write-Host "Edit in Task Scheduler: taskschd.msc"
