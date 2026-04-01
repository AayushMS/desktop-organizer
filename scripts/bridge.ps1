param(
    [Parameter(Mandatory=$true)]
    [string]$Action,

    [int64]$Handle = 0,
    [int]$X = 0,
    [int]$Y = 0,
    [int]$Width = 0,
    [int]$Height = 0,
    [string]$State = "",
    [int]$Index = -1,
    [string]$Name = "",
    [int]$DesktopIndex = -1,
    [int]$TabIndex = -1
)

$ErrorActionPreference = "Stop"

Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class Win32 {
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);

    [DllImport("user32.dll")]
    public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);

    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern bool IsIconic(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern bool IsZoomed(IntPtr hWnd);

    [DllImport("user32.dll", SetLastError = true)]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);

    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    public static extern bool IsWindowVisible(IntPtr hWnd);

    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);

    [DllImport("user32.dll")]
    public static extern int GetWindowTextLength(IntPtr hWnd);

    public const int SW_MINIMIZE = 6;
    public const int SW_MAXIMIZE = 3;
    public const int SW_RESTORE = 9;
    public const int SW_SHOW = 5;
}

public struct RECT {
    public int Left, Top, Right, Bottom;
}
"@

function Get-WindowState {
    param([IntPtr]$hWnd)
    if ([Win32]::IsIconic($hWnd)) { return "minimized" }
    if ([Win32]::IsZoomed($hWnd)) { return "maximized" }
    return "normal"
}

function Send-Json {
    param($Data)
    $Data | ConvertTo-Json -Depth 5 -Compress
}

function Send-Error {
    param([string]$Message)
    @{ error = $Message } | ConvertTo-Json -Compress
    exit 1
}

try {
    switch ($Action) {
        "list-windows" {
            $windows = @()
            $procs = Get-Process | Where-Object { $_.MainWindowTitle -ne "" -and $_.MainWindowHandle -ne [IntPtr]::Zero }
            foreach ($proc in $procs) {
                $rect = New-Object RECT
                [Win32]::GetWindowRect($proc.MainWindowHandle, [ref]$rect) | Out-Null
                $state = Get-WindowState -hWnd $proc.MainWindowHandle
                $windows += @{
                    processName = $proc.ProcessName
                    title = $proc.MainWindowTitle
                    handle = $proc.MainWindowHandle.ToInt64()
                    x = $rect.Left
                    y = $rect.Top
                    width = $rect.Right - $rect.Left
                    height = $rect.Bottom - $rect.Top
                    state = $state
                }
            }
            Send-Json $windows
        }

        "move-window" {
            if ($Handle -eq 0) { Send-Error "Handle is required" }
            $hwnd = [IntPtr]::new($Handle)
            if ([Win32]::IsIconic($hwnd) -or [Win32]::IsZoomed($hwnd)) {
                [Win32]::ShowWindow($hwnd, [Win32]::SW_RESTORE) | Out-Null
                Start-Sleep -Milliseconds 100
            }
            $result = [Win32]::MoveWindow($hwnd, $X, $Y, $Width, $Height, $true)
            Send-Json @{ success = $result; handle = $Handle }
        }

        "show-window" {
            if ($Handle -eq 0) { Send-Error "Handle is required" }
            $hwnd = [IntPtr]::new($Handle)
            $cmd = switch ($State) {
                "maximize" { [Win32]::SW_MAXIMIZE }
                "minimize" { [Win32]::SW_MINIMIZE }
                "restore"  { [Win32]::SW_RESTORE }
                default    { Send-Error "State must be maximize, minimize, or restore" }
            }
            $result = [Win32]::ShowWindow($hwnd, $cmd)
            Send-Json @{ success = $result }
        }

        "close-window" {
            if ($Handle -eq 0) { Send-Error "Handle is required" }
            $proc = Get-Process | Where-Object { $_.MainWindowHandle.ToInt64() -eq $Handle }
            if ($proc) {
                $proc.CloseMainWindow() | Out-Null
                Send-Json @{ success = $true }
            } else {
                Send-Error "No process found with handle $Handle"
            }
        }

        "set-foreground" {
            if ($Handle -eq 0) { Send-Error "Handle is required" }
            $hwnd = [IntPtr]::new($Handle)
            if ([Win32]::IsIconic($hwnd)) {
                [Win32]::ShowWindow($hwnd, [Win32]::SW_RESTORE) | Out-Null
            }
            $result = [Win32]::SetForegroundWindow($hwnd)
            Send-Json @{ success = $result }
        }

        "get-screen-info" {
            Add-Type -AssemblyName System.Windows.Forms
            $screens = [System.Windows.Forms.Screen]::AllScreens | ForEach-Object {
                @{
                    deviceName = $_.DeviceName
                    width = $_.Bounds.Width
                    height = $_.Bounds.Height
                    x = $_.Bounds.X
                    y = $_.Bounds.Y
                    primary = $_.Primary
                    workingArea = @{
                        x = $_.WorkingArea.X
                        y = $_.WorkingArea.Y
                        width = $_.WorkingArea.Width
                        height = $_.WorkingArea.Height
                    }
                }
            }
            $primary = [System.Windows.Forms.Screen]::PrimaryScreen
            Send-Json @{
                width = $primary.Bounds.Width
                height = $primary.Bounds.Height
                workingWidth = $primary.WorkingArea.Width
                workingHeight = $primary.WorkingArea.Height
                screens = @($screens)
            }
        }

        "list-desktops" {
            $useVD = $false
            try {
                Import-Module VirtualDesktop -ErrorAction Stop
                $useVD = $true
            } catch {}

            $regPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops"
            $desktops = @()
            $index = 0

            if (Test-Path $regPath) {
                foreach ($d in Get-ChildItem $regPath) {
                    $props = Get-ItemProperty $d.PSPath
                    $desktop = @{
                        id = $d.PSChildName
                        index = $index
                        name = if ($props.Name) { $props.Name } else { "" }
                        windows = @()
                    }

                    if ($useVD) {
                        try {
                            $vd = Get-Desktop -Index $index
                            $wins = $vd | Get-DesktopWindow
                            $desktop.windows = @($wins | ForEach-Object { $_.MainWindowHandle.ToInt64() })
                        } catch {}
                    }

                    $desktops += $desktop
                    $index++
                }
            }

            Send-Json $desktops
        }

        "rename-desktop" {
            if ($Index -lt 0) { Send-Error "Index is required" }
            if ($Name -eq "") { Send-Error "Name is required" }

            $regPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops"
            if (-not (Test-Path $regPath)) { Send-Error "Virtual desktop registry path not found" }

            $desktops = @(Get-ChildItem $regPath)
            if ($Index -ge $desktops.Count) { Send-Error "Desktop index $Index out of range (have $($desktops.Count) desktops)" }

            Set-ItemProperty -Path $desktops[$Index].PSPath -Name "Name" -Value $Name
            Send-Json @{ success = $true; index = $Index; name = $Name }
        }

        "create-desktop" {
            $useVD = $false
            try {
                Import-Module VirtualDesktop -ErrorAction Stop
                $useVD = $true
            } catch {}

            if ($useVD) {
                $newDesktop = New-Desktop
                $newIndex = (Get-DesktopCount) - 1
                if ($Name -ne "") {
                    $regPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops"
                    $desktops = @(Get-ChildItem $regPath)
                    if ($newIndex -lt $desktops.Count) {
                        Set-ItemProperty -Path $desktops[$newIndex].PSPath -Name "Name" -Value $Name
                    }
                }
                Send-Json @{ success = $true; index = $newIndex }
            } else {
                Add-Type -AssemblyName System.Windows.Forms
                [System.Windows.Forms.SendKeys]::SendWait("^#{d}")
                Start-Sleep -Milliseconds 500
                Send-Json @{ success = $true; note = "Created via keyboard shortcut; index unknown" }
            }
        }

        "switch-desktop" {
            if ($Index -lt 0) { Send-Error "Index is required" }

            $useVD = $false
            try {
                Import-Module VirtualDesktop -ErrorAction Stop
                $useVD = $true
            } catch {}

            if ($useVD) {
                $desktop = Get-Desktop -Index $Index
                Switch-Desktop -Desktop $desktop
                Send-Json @{ success = $true; index = $Index }
            } else {
                Send-Error "VirtualDesktop module required for switch-desktop. Install with: Install-Module VirtualDesktop -Scope CurrentUser"
            }
        }

        "move-to-desktop" {
            if ($Handle -eq 0) { Send-Error "Handle is required" }
            if ($DesktopIndex -lt 0) { Send-Error "DesktopIndex is required" }

            $useVD = $false
            try {
                Import-Module VirtualDesktop -ErrorAction Stop
                $useVD = $true
            } catch {}

            if ($useVD) {
                $desktop = Get-Desktop -Index $DesktopIndex
                $hwnd = [IntPtr]::new($Handle)
                Move-Window -Desktop $desktop -Hwnd $hwnd
                Send-Json @{ success = $true; handle = $Handle; desktopIndex = $DesktopIndex }
            } else {
                Send-Error "VirtualDesktop module required for move-to-desktop. Install with: Install-Module VirtualDesktop -Scope CurrentUser"
            }
        }

        "list-tabs" {
            Add-Type -AssemblyName UIAutomationClient
            Add-Type -AssemblyName UIAutomationTypes

            $root = [System.Windows.Automation.AutomationElement]::RootElement
            $chromeCondition = New-Object System.Windows.Automation.PropertyCondition(
                [System.Windows.Automation.AutomationElement]::ClassNameProperty, "Chrome_WidgetWin_1"
            )
            $chromeWindows = $root.FindAll(
                [System.Windows.Automation.TreeScope]::Children, $chromeCondition
            )

            $result = @()
            foreach ($win in $chromeWindows) {
                $tabCondition = New-Object System.Windows.Automation.PropertyCondition(
                    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
                    [System.Windows.Automation.ControlType]::TabItem
                )
                $tabs = $win.FindAll(
                    [System.Windows.Automation.TreeScope]::Descendants, $tabCondition
                )

                $tabList = @()
                foreach ($tab in $tabs) {
                    $tabName = $tab.Current.Name
                    $memory = ""
                    if ($tabName -match " - Memory usage - (.+)$") {
                        $memory = $Matches[1]
                        $tabName = $tabName -replace " - Memory usage - .+$", ""
                    }
                    $tabList += @{
                        title = $tabName
                        memoryUsage = $memory
                    }
                }

                $winHandle = 0
                try {
                    $winHandle = $win.Current.NativeWindowHandle
                } catch {}

                $result += @{
                    windowTitle = $win.Current.Name
                    handle = [int64]$winHandle
                    tabs = @($tabList)
                }
            }

            Send-Json $result
        }

        "focus-tab" {
            if ($Handle -eq 0) { Send-Error "WindowHandle is required" }
            if ($TabIndex -lt 0) { Send-Error "TabIndex is required" }

            Add-Type -AssemblyName UIAutomationClient
            Add-Type -AssemblyName UIAutomationTypes

            $hwnd = [IntPtr]::new($Handle)
            $targetWin = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)

            if (-not $targetWin) { Send-Error "Window not found for handle $Handle" }

            [Win32]::SetForegroundWindow($hwnd) | Out-Null

            $tabCondition = New-Object System.Windows.Automation.PropertyCondition(
                [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
                [System.Windows.Automation.ControlType]::TabItem
            )
            $tabs = $targetWin.FindAll(
                [System.Windows.Automation.TreeScope]::Descendants, $tabCondition
            )

            if ($TabIndex -ge $tabs.Count) {
                Send-Error "Tab index $TabIndex out of range (window has $($tabs.Count) tabs)"
            }

            $tab = $tabs[$TabIndex]
            try {
                $selectPattern = $tab.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
                $selectPattern.Select()
                Send-Json @{ success = $true; tab = $tab.Current.Name }
            } catch {
                Send-Error "Could not select tab: $_"
            }
        }

        "install-virtualdesktop" {
            try {
                Install-Module -Name VirtualDesktop -Scope CurrentUser -Force -AllowClobber
                Import-Module VirtualDesktop -ErrorAction Stop
                Send-Json @{ success = $true; version = (Get-Module VirtualDesktop).Version.ToString() }
            } catch {
                Send-Json @{ success = $false; error = $_.Exception.Message }
            }
        }

        default {
            Send-Error "Unknown action: $Action"
        }
    }
} catch {
    Send-Error $_.Exception.Message
}
