# Setup Windows Task Scheduler for OSINT Platform Scheduler
# Run as Administrator

$TaskName = "OSINT Platform Scheduler"
$TaskDescription = "Runs the OSINT platform scheduler to collect social media data"
$ExecutablePath = "C:\Users\djstr\osint-platform\run_scheduler.exe"
$WorkingDirectory = "C:\Users\djstr\osint-platform"

# Check if task already exists
$existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if ($existingTask) {
    Write-Output "Task already exists. Removing old task..."
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

# Create trigger: Run every 24 hours at 2 AM
$trigger = New-ScheduledTaskTrigger -Daily -At 2am

# Create action: Run the scheduler executable
$action = New-ScheduledTaskAction `
    -Execute $ExecutablePath `
    -WorkingDirectory $WorkingDirectory `
    -Argument "--skip-preflight"

# Create settings
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable

# Register the task with system account (high privileges)
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

Register-ScheduledTask `
    -TaskName $TaskName `
    -Description $TaskDescription `
    -Trigger $trigger `
    -Action $action `
    -Settings $settings `
    -Principal $principal `
    -Force

Write-Output "Task Scheduler entry created successfully:"
Write-Output "  Task Name: $TaskName"
Write-Output "  Executable: $ExecutablePath"
Write-Output "  Schedule: Daily at 2 AM"
Write-Output "  Working Directory: $WorkingDirectory"

# Verify the task was created
$task = Get-ScheduledTask -TaskName $TaskName
Write-Output "`nTask Details:"
Write-Output "  Status: $($task.State)"
Write-Output "  Trigger: $($task.Triggers[0])"
