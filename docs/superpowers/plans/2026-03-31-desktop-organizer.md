# Desktop Organizer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI tool + Claude Code skill that manages Windows 11 windows, virtual desktops, Chrome tabs, and workspace profiles from WSL2 via a PowerShell bridge.

**Architecture:** Python CLI (Click) orchestrates all logic -- fuzzy matching, profiles, config. It delegates Win32/UI Automation calls to a single PowerShell script (`bridge.ps1`) invoked via `powershell.exe` subprocess. A Claude Code skill translates natural language into CLI commands.

**Tech Stack:** Python 3.12, Click, rapidfuzz, pytest; PowerShell 5.1 (Win32 P/Invoke, UI Automation, VirtualDesktop module); JSON for config/profiles.

**Spec:** `docs/superpowers/specs/2026-03-31-desktop-organizer-design.md`

---

## File Structure

```
desktop-organizer/
├── src/
│   └── desktop_organizer/
│       ├── __init__.py          # Package version
│       ├── cli.py               # Click CLI entry point with all command groups
│       ├── bridge.py            # Subprocess wrapper: calls bridge.ps1, parses JSON
│       ├── config.py            # Load/create ~/.config/desktop-organizer/config.json
│       ├── matcher.py           # Fuzzy app name matching against running windows
│       ├── windows.py           # Window list/move/resize/snap/focus/close
│       ├── desktops.py          # Virtual desktop list/rename/create/switch/move
│       ├── tabs.py              # Chrome tab list/find/focus
│       └── profiles.py          # Profile save/load/list/delete/suggest
├── scripts/
│   └── bridge.ps1               # PowerShell bridge: all Win32/UI Automation/VD calls
├── skill/
│   └── windows-manager.md       # Claude Code skill definition
├── tests/
│   ├── conftest.py              # Shared fixtures (mock bridge, tmp config)
│   ├── test_bridge.py           # Bridge subprocess calling tests
│   ├── test_config.py           # Config loading tests
│   ├── test_matcher.py          # Fuzzy matching tests
│   ├── test_windows.py          # Window operations tests
│   ├── test_desktops.py         # Desktop operations tests
│   ├── test_tabs.py             # Tab operations tests
│   ├── test_profiles.py         # Profile management tests
│   └── test_cli.py              # CLI integration tests
├── pyproject.toml               # Project metadata, dependencies, entry point
└── README.md
```

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/desktop_organizer/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68.0", "setuptools-scm"]
build-backend = "setuptools.backends._legacy:_Backend"

[project]
name = "desktop-organizer"
version = "0.1.0"
description = "Agentic Windows 11 window management from WSL2"
requires-python = ">=3.12"
dependencies = [
    "click>=8.0",
    "rapidfuzz>=3.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
]

[project.scripts]
desktop-organizer = "desktop_organizer.cli:cli"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Create package init**

```python
# src/desktop_organizer/__init__.py
__version__ = "0.1.0"
```

- [ ] **Step 3: Create test conftest with shared fixtures**

```python
# tests/conftest.py
import json
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path


@pytest.fixture
def mock_bridge_result():
    """Factory fixture: returns a function that mocks bridge.run() to return given data."""
    def _make(return_data):
        mock = MagicMock()
        mock.return_value = return_data
        return mock
    return _make


@pytest.fixture
def sample_windows():
    """Sample window list as returned by bridge list-windows."""
    return [
        {
            "processName": "chrome",
            "title": "Claude - Google Chrome",
            "handle": 721696,
            "x": 0,
            "y": 0,
            "width": 1536,
            "height": 960,
            "state": "maximized",
        },
        {
            "processName": "Code",
            "title": "main.py - project [WSL: Ubuntu-24.04] - Visual Studio Code",
            "handle": 123456,
            "x": 0,
            "y": 0,
            "width": 768,
            "height": 960,
            "state": "normal",
        },
        {
            "processName": "Spotify",
            "title": "Spotify Premium",
            "handle": 789012,
            "x": 768,
            "y": 0,
            "width": 768,
            "height": 960,
            "state": "normal",
        },
    ]


@pytest.fixture
def sample_desktops():
    """Sample desktop list as returned by bridge list-desktops."""
    return [
        {
            "id": "{1622FC85-B507-4A9C-A02A-8AACD36D8E31}",
            "index": 0,
            "name": "Main",
            "windows": [721696, 123456],
        },
        {
            "id": "{3BB356CE-5E05-4054-B1FB-13F2926BD965}",
            "index": 1,
            "name": "Music",
            "windows": [789012],
        },
    ]


@pytest.fixture
def sample_tabs():
    """Sample tab list as returned by bridge list-tabs."""
    return [
        {
            "windowTitle": "Claude - Google Chrome",
            "handle": 721696,
            "tabs": [
                {"title": "Claude", "memoryUsage": "188 MB"},
                {"title": "GitHub - anthropics/claude-code", "memoryUsage": "126 MB"},
                {"title": "New Tab", "memoryUsage": ""},
            ],
        },
        {
            "windowTitle": "Islington College - Google Chrome",
            "handle": 654321,
            "tabs": [
                {"title": "Inbox (74) - Islington College Mail", "memoryUsage": "286 MB"},
            ],
        },
    ]


@pytest.fixture
def tmp_config_dir(tmp_path):
    """Temporary config directory for tests."""
    config_dir = tmp_path / ".config" / "desktop-organizer"
    config_dir.mkdir(parents=True)
    profiles_dir = config_dir / "profiles"
    profiles_dir.mkdir()
    return config_dir
```

- [ ] **Step 4: Install dependencies and verify**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && pip install -e ".[dev]" && pip install rapidfuzz`
Expected: Successful install, `desktop-organizer --help` produces Click help (will fail until CLI is built, that's fine).

- [ ] **Step 5: Initialize git and commit**

```bash
cd /home/aayushms/work/pet_projects/desktop-organizer
git init
git add pyproject.toml src/desktop_organizer/__init__.py tests/conftest.py
git commit -m "feat: project scaffolding with pyproject.toml and test fixtures"
```

---

### Task 2: PowerShell Bridge Script

**Files:**
- Create: `scripts/bridge.ps1`

This is the foundation. All Windows API calls go through this single script. It accepts an `-Action` parameter and returns JSON.

- [ ] **Step 1: Create bridge.ps1 with Win32 type definitions and list-windows action**

```powershell
# scripts/bridge.ps1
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

# Load Win32 API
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
            # Restore first if minimized/maximized so MoveWindow works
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
            # Restore if minimized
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
            # Try VirtualDesktop module first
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
                    # Rename via registry
                    $regPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops"
                    $desktops = @(Get-ChildItem $regPath)
                    if ($newIndex -lt $desktops.Count) {
                        Set-ItemProperty -Path $desktops[$newIndex].PSPath -Name "Name" -Value $Name
                    }
                }
                Send-Json @{ success = $true; index = $newIndex }
            } else {
                # Fallback: keyboard simulation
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

                # Get the window handle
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

            $root = [System.Windows.Automation.AutomationElement]::RootElement

            # Find the specific Chrome window
            $hwnd = [IntPtr]::new($Handle)
            $targetWin = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)

            if (-not $targetWin) { Send-Error "Window not found for handle $Handle" }

            # Bring window to foreground first
            [Win32]::SetForegroundWindow($hwnd) | Out-Null

            # Find tabs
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
```

- [ ] **Step 2: Test bridge.ps1 manually with list-windows**

Run: `powershell.exe -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action list-windows`
Expected: JSON array of window objects with processName, title, handle, x, y, width, height, state.

- [ ] **Step 3: Test bridge.ps1 with get-screen-info**

Run: `powershell.exe -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action get-screen-info`
Expected: JSON with width=1536, height=960, screens array.

- [ ] **Step 4: Test bridge.ps1 with list-tabs**

Run: `powershell.exe -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action list-tabs`
Expected: JSON array of Chrome windows with tab arrays.

- [ ] **Step 5: Test bridge.ps1 with list-desktops**

Run: `powershell.exe -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action list-desktops`
Expected: JSON array of 5 desktops with ids and indices.

- [ ] **Step 6: Commit**

```bash
git add scripts/bridge.ps1
git commit -m "feat: PowerShell bridge with window, desktop, tab, and screen actions"
```

---

### Task 3: Python Bridge Caller

**Files:**
- Create: `src/desktop_organizer/bridge.py`
- Create: `tests/test_bridge.py`

- [ ] **Step 1: Write failing tests for bridge module**

```python
# tests/test_bridge.py
import json
import pytest
from unittest.mock import patch, MagicMock
from desktop_organizer.bridge import Bridge, BridgeError


class TestBridge:
    def test_run_returns_parsed_json(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = '[{"processName": "chrome", "title": "Test"}]'
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            result = bridge.run("list-windows")
            assert result == [{"processName": "chrome", "title": "Test"}]
            mock_run.assert_called_once()
            args = mock_run.call_args[0][0]
            assert "bridge.ps1" in args[2]
            assert "-Action" in args
            assert "list-windows" in args

    def test_run_with_kwargs_passes_params(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = '{"success": true}'
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            result = bridge.run("move-window", Handle=12345, X=0, Y=0, Width=768, Height=960)
            assert result == {"success": True}
            args = mock_run.call_args[0][0]
            assert "-Handle" in args
            assert "12345" in args

    def test_run_raises_on_error_json(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = '{"error": "Handle is required"}'
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(BridgeError, match="Handle is required"):
                bridge.run("move-window")

    def test_run_raises_on_non_json_error(self):
        bridge = Bridge()
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Some PowerShell error"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(BridgeError, match="Some PowerShell error"):
                bridge.run("bad-action")

    def test_bridge_finds_script_path(self):
        bridge = Bridge()
        assert bridge.script_path.endswith("bridge.ps1")

    def test_run_raises_on_timeout(self):
        bridge = Bridge()
        import subprocess
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 30)):
            with pytest.raises(BridgeError, match="timed out"):
                bridge.run("list-windows")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_bridge.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.bridge'`

- [ ] **Step 3: Implement bridge module**

```python
# src/desktop_organizer/bridge.py
import json
import subprocess
from pathlib import Path


class BridgeError(Exception):
    """Raised when a PowerShell bridge call fails."""
    pass


class Bridge:
    def __init__(self, script_path: str | None = None):
        if script_path:
            self.script_path = script_path
        else:
            self.script_path = str(
                Path(__file__).parent.parent.parent / "scripts" / "bridge.ps1"
            )

    def run(self, action: str, **kwargs) -> dict | list:
        """Call bridge.ps1 with the given action and keyword params. Returns parsed JSON."""
        cmd = [
            "powershell.exe",
            "-NoProfile",
            "-File",
            self.script_path,
            "-Action",
            action,
        ]
        for key, value in kwargs.items():
            cmd.append(f"-{key}")
            cmd.append(str(value))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            raise BridgeError(f"Bridge call '{action}' timed out after 30 seconds")

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()

        if result.returncode != 0:
            # Try to parse error JSON from stdout
            if stdout:
                try:
                    data = json.loads(stdout)
                    if isinstance(data, dict) and "error" in data:
                        raise BridgeError(data["error"])
                except json.JSONDecodeError:
                    pass
            raise BridgeError(stderr or stdout or f"Bridge call '{action}' failed with code {result.returncode}")

        if not stdout:
            return {}

        try:
            return json.loads(stdout)
        except json.JSONDecodeError as e:
            raise BridgeError(f"Failed to parse bridge output: {e}\nOutput: {stdout[:200]}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_bridge.py -v`
Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/bridge.py tests/test_bridge.py
git commit -m "feat: Python bridge caller with subprocess wrapper and error handling"
```

---

### Task 4: Config Module

**Files:**
- Create: `src/desktop_organizer/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_config.py
import json
import pytest
from pathlib import Path
from desktop_organizer.config import Config, DEFAULT_SNAP_ZONES


class TestConfig:
    def test_default_config_has_snap_zones(self):
        config = Config.__new__(Config)
        config._data = {}
        config._config_dir = Path("/tmp/fake")
        zones = config.snap_zones
        assert "left" in zones
        assert "right" in zones
        assert zones["left"]["width"] == 0.5

    def test_load_creates_default_if_missing(self, tmp_config_dir):
        config = Config(config_dir=tmp_config_dir)
        assert config.snap_zones == DEFAULT_SNAP_ZONES
        assert config.fuzzy_threshold == 60
        # File should have been created
        assert (tmp_config_dir / "config.json").exists()

    def test_load_reads_existing_config(self, tmp_config_dir):
        config_file = tmp_config_dir / "config.json"
        config_file.write_text(json.dumps({
            "fuzzy_threshold": 80,
            "app_launch_commands": {"chrome": "start chrome"},
        }))
        config = Config(config_dir=tmp_config_dir)
        assert config.fuzzy_threshold == 80
        assert config.app_launch_commands == {"chrome": "start chrome"}
        # snap_zones should still be default since not in file
        assert config.snap_zones == DEFAULT_SNAP_ZONES

    def test_profiles_dir(self, tmp_config_dir):
        config = Config(config_dir=tmp_config_dir)
        assert config.profiles_dir == tmp_config_dir / "profiles"
        assert config.profiles_dir.exists()

    def test_get_launch_command(self, tmp_config_dir):
        config_file = tmp_config_dir / "config.json"
        config_file.write_text(json.dumps({
            "app_launch_commands": {"chrome": "start chrome", "spotify": "start spotify:"},
        }))
        config = Config(config_dir=tmp_config_dir)
        assert config.get_launch_command("chrome") == "start chrome"
        assert config.get_launch_command("unknown") is None

    def test_snap_zone_values(self):
        assert DEFAULT_SNAP_ZONES["left"] == {"x": 0, "y": 0, "width": 0.5, "height": 1.0}
        assert DEFAULT_SNAP_ZONES["right"] == {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0}
        assert DEFAULT_SNAP_ZONES["top-left"] == {"x": 0, "y": 0, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["top-right"] == {"x": 0.5, "y": 0, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["bottom-left"] == {"x": 0, "y": 0.5, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["bottom-right"] == {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5}
        assert DEFAULT_SNAP_ZONES["center"] == {"x": 0.15, "y": 0.1, "width": 0.7, "height": 0.8}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_config.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.config'`

- [ ] **Step 3: Implement config module**

```python
# src/desktop_organizer/config.py
import json
from pathlib import Path

DEFAULT_SNAP_ZONES = {
    "left": {"x": 0, "y": 0, "width": 0.5, "height": 1.0},
    "right": {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0},
    "top-left": {"x": 0, "y": 0, "width": 0.5, "height": 0.5},
    "top-right": {"x": 0.5, "y": 0, "width": 0.5, "height": 0.5},
    "bottom-left": {"x": 0, "y": 0.5, "width": 0.5, "height": 0.5},
    "bottom-right": {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5},
    "center": {"x": 0.15, "y": 0.1, "width": 0.7, "height": 0.8},
}

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "desktop-organizer"


class Config:
    def __init__(self, config_dir: Path | None = None):
        self._config_dir = config_dir or DEFAULT_CONFIG_DIR
        self._config_dir.mkdir(parents=True, exist_ok=True)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

        config_file = self._config_dir / "config.json"
        if config_file.exists():
            self._data = json.loads(config_file.read_text())
        else:
            self._data = {}
            config_file.write_text(json.dumps(self._default_data(), indent=2))

    def _default_data(self) -> dict:
        return {
            "snap_zones": DEFAULT_SNAP_ZONES,
            "app_launch_commands": {},
            "fuzzy_threshold": 60,
        }

    @property
    def snap_zones(self) -> dict:
        return self._data.get("snap_zones", DEFAULT_SNAP_ZONES)

    @property
    def fuzzy_threshold(self) -> int:
        return self._data.get("fuzzy_threshold", 60)

    @property
    def app_launch_commands(self) -> dict:
        return self._data.get("app_launch_commands", {})

    @property
    def profiles_dir(self) -> Path:
        return self._config_dir / "profiles"

    def get_launch_command(self, app_name: str) -> str | None:
        return self.app_launch_commands.get(app_name)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_config.py -v`
Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/config.py tests/test_config.py
git commit -m "feat: config module with snap zones, launch commands, and fuzzy threshold"
```

---

### Task 5: Fuzzy App Matcher

**Files:**
- Create: `src/desktop_organizer/matcher.py`
- Create: `tests/test_matcher.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_matcher.py
import pytest
from desktop_organizer.matcher import AppMatcher


class TestAppMatcher:
    def setup_method(self):
        self.windows = [
            {"processName": "chrome", "title": "Claude - Google Chrome", "handle": 100},
            {"processName": "chrome", "title": "Islington College - Google Chrome", "handle": 200},
            {"processName": "Code", "title": "main.py - project - Visual Studio Code", "handle": 300},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 400},
            {"processName": "WindowsTerminal", "title": "Ubuntu", "handle": 500},
            {"processName": "claude", "title": "Claude", "handle": 600},
        ]
        self.matcher = AppMatcher(self.windows, threshold=60)

    def test_exact_process_name_match(self):
        matches = self.matcher.match("chrome")
        assert len(matches) == 2
        assert all(w["processName"] == "chrome" for w in matches)

    def test_fuzzy_match_by_title(self):
        matches = self.matcher.match("spotify")
        assert len(matches) == 1
        assert matches[0]["handle"] == 400

    def test_fuzzy_match_vscode(self):
        matches = self.matcher.match("code")
        assert any(w["handle"] == 300 for w in matches)

    def test_match_with_title_filter(self):
        matches = self.matcher.match("chrome islington")
        assert len(matches) == 1
        assert matches[0]["handle"] == 200

    def test_match_with_title_filter_claude(self):
        matches = self.matcher.match("chrome claude")
        assert len(matches) == 1
        assert matches[0]["handle"] == 100

    def test_no_match_returns_empty(self):
        matches = self.matcher.match("nonexistent")
        assert matches == []

    def test_case_insensitive(self):
        matches = self.matcher.match("CHROME")
        assert len(matches) == 2

    def test_partial_match(self):
        matches = self.matcher.match("spot")
        assert len(matches) == 1
        assert matches[0]["handle"] == 400

    def test_terminal_match(self):
        matches = self.matcher.match("terminal")
        assert len(matches) == 1
        assert matches[0]["handle"] == 500

    def test_best_match_returns_single(self):
        match = self.matcher.best_match("spotify")
        assert match is not None
        assert match["handle"] == 400

    def test_best_match_returns_none_for_no_match(self):
        match = self.matcher.best_match("nonexistent")
        assert match is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_matcher.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.matcher'`

- [ ] **Step 3: Implement matcher module**

```python
# src/desktop_organizer/matcher.py
from rapidfuzz import fuzz, process


class AppMatcher:
    def __init__(self, windows: list[dict], threshold: int = 60):
        self.windows = windows
        self.threshold = threshold

    def match(self, query: str) -> list[dict]:
        """Match windows by query. Supports 'app_name' or 'app_name title_substring'."""
        query = query.strip()
        parts = query.split(maxsplit=1)
        app_query = parts[0]
        title_filter = parts[1] if len(parts) > 1 else None

        # First try: exact process name match (case-insensitive)
        exact = [w for w in self.windows if w["processName"].lower() == app_query.lower()]

        if not exact:
            # Fuzzy match against process name and title
            candidates = {}
            for w in self.windows:
                # Score against process name and title, take the best
                name_score = fuzz.partial_ratio(app_query.lower(), w["processName"].lower())
                title_score = fuzz.partial_ratio(app_query.lower(), w["title"].lower())
                best_score = max(name_score, title_score)
                if best_score >= self.threshold:
                    handle = w["handle"]
                    if handle not in candidates or candidates[handle][1] < best_score:
                        candidates[handle] = (w, best_score)

            exact = [w for w, _score in sorted(candidates.values(), key=lambda x: -x[1])]

        if title_filter and exact:
            # Filter by title substring
            filtered = [
                w for w in exact
                if fuzz.partial_ratio(title_filter.lower(), w["title"].lower()) >= self.threshold
            ]
            return filtered

        return exact

    def best_match(self, query: str) -> dict | None:
        """Return the single best matching window, or None."""
        matches = self.match(query)
        return matches[0] if matches else None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_matcher.py -v`
Expected: All 11 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/matcher.py tests/test_matcher.py
git commit -m "feat: fuzzy app matcher with process name, title, and substring filtering"
```

---

### Task 6: Window Management Module

**Files:**
- Create: `src/desktop_organizer/windows.py`
- Create: `tests/test_windows.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_windows.py
import pytest
from unittest.mock import MagicMock, patch
from desktop_organizer.windows import WindowManager


class TestWindowManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.screen_info = {
            "width": 1536,
            "height": 960,
            "workingWidth": 1536,
            "workingHeight": 920,
            "screens": [],
        }
        self.bridge.run.side_effect = self._bridge_dispatch
        self._bridge_returns = {
            "get-screen-info": self.screen_info,
        }

    def _bridge_dispatch(self, action, **kwargs):
        if action in self._bridge_returns:
            return self._bridge_returns[action]
        return {"success": True}

    def test_list_windows(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        result = wm.list()
        assert len(result) == 3
        assert result[0]["processName"] == "chrome"

    def test_snap_left(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "left")
        # Should have called move-window with left half dimensions
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) >= 1
        kwargs = move_call[0][1]
        assert kwargs["X"] == 0
        assert kwargs["Y"] == 0
        assert kwargs["Width"] == 768  # half of 1536
        assert kwargs["Height"] == 920  # working height

    def test_snap_right(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "right")
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        kwargs = move_call[0][1]
        assert kwargs["X"] == 768
        assert kwargs["Width"] == 768

    def test_snap_maximized(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("spotify", "maximized")
        show_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "show-window"]
        assert len(show_call) == 1
        assert show_call[0][1]["State"] == "maximize"

    def test_snap_minimized(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("spotify", "minimized")
        show_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "show-window"]
        assert len(show_call) == 1
        assert show_call[0][1]["State"] == "minimize"

    def test_move_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.move("spotify", 100, 200)
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) == 1
        kwargs = move_call[0][1]
        assert kwargs["X"] == 100
        assert kwargs["Y"] == 200

    def test_resize_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.resize("spotify", 800, 600)
        move_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        assert len(move_call) == 1
        kwargs = move_call[0][1]
        assert kwargs["Width"] == 800
        assert kwargs["Height"] == 600

    def test_focus_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.focus("spotify")
        fg_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "set-foreground"]
        assert len(fg_call) == 1
        assert fg_call[0][1]["Handle"] == 789012

    def test_close_window(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.close("spotify")
        close_call = [c for c in self.bridge.run.call_args_list if c[0][0] == "close-window"]
        assert len(close_call) == 1
        assert close_call[0][1]["Handle"] == 789012

    def test_snap_no_match_raises(self, sample_windows):
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        with pytest.raises(ValueError, match="No windows matching"):
            wm.snap("nonexistent", "left")

    def test_snap_multiple_chrome_windows(self, sample_windows):
        # Add a second chrome window
        sample_windows.append({
            "processName": "chrome",
            "title": "GitHub - Google Chrome",
            "handle": 999999,
            "x": 0, "y": 0, "width": 768, "height": 960,
            "state": "normal",
        })
        self._bridge_returns["list-windows"] = sample_windows
        wm = WindowManager(self.bridge)
        wm.snap("chrome", "left")
        move_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "move-window"]
        # Should move both chrome windows
        assert len(move_calls) == 2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_windows.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.windows'`

- [ ] **Step 3: Implement windows module**

```python
# src/desktop_organizer/windows.py
from desktop_organizer.bridge import Bridge
from desktop_organizer.config import Config, DEFAULT_SNAP_ZONES
from desktop_organizer.matcher import AppMatcher


class WindowManager:
    def __init__(self, bridge: Bridge, config: Config | None = None):
        self.bridge = bridge
        self.config = config
        self._screen_info = None

    @property
    def screen_info(self) -> dict:
        if self._screen_info is None:
            self._screen_info = self.bridge.run("get-screen-info")
        return self._screen_info

    def list(self) -> list[dict]:
        return self.bridge.run("list-windows")

    def _match(self, query: str) -> list[dict]:
        windows = self.list()
        threshold = self.config.fuzzy_threshold if self.config else 60
        matcher = AppMatcher(windows, threshold=threshold)
        matches = matcher.match(query)
        if not matches:
            raise ValueError(f"No windows matching '{query}'")
        return matches

    def snap(self, query: str, position: str) -> list[dict]:
        matches = self._match(query)
        snap_zones = self.config.snap_zones if self.config else DEFAULT_SNAP_ZONES

        if position == "maximized":
            for w in matches:
                self.bridge.run("show-window", Handle=w["handle"], State="maximize")
            return matches

        if position == "minimized":
            for w in matches:
                self.bridge.run("show-window", Handle=w["handle"], State="minimize")
            return matches

        zone = snap_zones.get(position)
        if not zone:
            raise ValueError(f"Unknown snap position '{position}'. Options: {', '.join(snap_zones.keys())}, maximized, minimized")

        sw = self.screen_info["workingWidth"]
        sh = self.screen_info["workingHeight"]
        x = int(zone["x"] * sw)
        y = int(zone["y"] * sh)
        width = int(zone["width"] * sw)
        height = int(zone["height"] * sh)

        for w in matches:
            self.bridge.run("move-window", Handle=w["handle"], X=x, Y=y, Width=width, Height=height)
        return matches

    def move(self, query: str, x: int, y: int) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run(
                "move-window",
                Handle=w["handle"],
                X=x,
                Y=y,
                Width=w["width"],
                Height=w["height"],
            )
        return matches

    def resize(self, query: str, width: int, height: int) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run(
                "move-window",
                Handle=w["handle"],
                X=w["x"],
                Y=w["y"],
                Width=width,
                Height=height,
            )
        return matches

    def focus(self, query: str) -> dict:
        matches = self._match(query)
        w = matches[0]
        self.bridge.run("set-foreground", Handle=w["handle"])
        return w

    def close(self, query: str) -> list[dict]:
        matches = self._match(query)
        for w in matches:
            self.bridge.run("close-window", Handle=w["handle"])
        return matches
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_windows.py -v`
Expected: All 12 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/windows.py tests/test_windows.py
git commit -m "feat: window manager with list, snap, move, resize, focus, close"
```

---

### Task 7: Virtual Desktop Management Module

**Files:**
- Create: `src/desktop_organizer/desktops.py`
- Create: `tests/test_desktops.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_desktops.py
import pytest
from unittest.mock import MagicMock
from desktop_organizer.desktops import DesktopManager


class TestDesktopManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_windows = [
            {"processName": "chrome", "title": "Google Chrome", "handle": 100, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 200, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
        ]
        self.sample_desktops = [
            {"id": "{AAA}", "index": 0, "name": "Main", "windows": [100]},
            {"id": "{BBB}", "index": 1, "name": "", "windows": [200]},
        ]
        self._bridge_returns = {
            "list-desktops": self.sample_desktops,
            "list-windows": self.sample_windows,
        }
        self.bridge.run.side_effect = self._dispatch

    def _dispatch(self, action, **kwargs):
        if action in self._bridge_returns:
            return self._bridge_returns[action]
        return {"success": True}

    def test_list_desktops(self):
        dm = DesktopManager(self.bridge)
        result = dm.list()
        assert len(result) == 2
        assert result[0]["name"] == "Main"

    def test_rename_desktop_by_index(self):
        dm = DesktopManager(self.bridge)
        dm.rename(0, "Work")
        self.bridge.run.assert_any_call("rename-desktop", Index=0, Name="Work")

    def test_rename_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.rename("Main", "Work")
        self.bridge.run.assert_any_call("rename-desktop", Index=0, Name="Work")

    def test_rename_unknown_name_raises(self):
        dm = DesktopManager(self.bridge)
        with pytest.raises(ValueError, match="No desktop named"):
            dm.rename("Nonexistent", "Work")

    def test_create_desktop(self):
        dm = DesktopManager(self.bridge)
        dm.create("New Desktop")
        self.bridge.run.assert_any_call("create-desktop", Name="New Desktop")

    def test_switch_desktop_by_index(self):
        dm = DesktopManager(self.bridge)
        dm.switch(1)
        self.bridge.run.assert_any_call("switch-desktop", Index=1)

    def test_switch_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.switch("Main")
        self.bridge.run.assert_any_call("switch-desktop", Index=0)

    def test_move_window_to_desktop(self):
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", 1)
        self.bridge.run.assert_any_call("move-to-desktop", Handle=100, DesktopIndex=1)

    def test_move_window_to_desktop_by_name(self):
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", "Main")
        self.bridge.run.assert_any_call("move-to-desktop", Handle=100, DesktopIndex=0)

    def test_move_creates_desktop_if_needed(self):
        self.sample_desktops_copy = list(self.sample_desktops)
        dm = DesktopManager(self.bridge)
        dm.move_window("chrome", 5)
        # Should call create-desktop for missing desktops
        create_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "create-desktop"]
        assert len(create_calls) > 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_desktops.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.desktops'`

- [ ] **Step 3: Implement desktops module**

```python
# src/desktop_organizer/desktops.py
from desktop_organizer.bridge import Bridge
from desktop_organizer.matcher import AppMatcher


class DesktopManager:
    def __init__(self, bridge: Bridge, threshold: int = 60):
        self.bridge = bridge
        self.threshold = threshold

    def list(self) -> list[dict]:
        return self.bridge.run("list-desktops")

    def _resolve_desktop_index(self, name_or_index) -> int:
        if isinstance(name_or_index, int):
            return name_or_index
        # Resolve by name
        desktops = self.list()
        for d in desktops:
            if d["name"].lower() == str(name_or_index).lower():
                return d["index"]
        raise ValueError(f"No desktop named '{name_or_index}'")

    def rename(self, name_or_index, new_name: str) -> dict:
        index = self._resolve_desktop_index(name_or_index)
        return self.bridge.run("rename-desktop", Index=index, Name=new_name)

    def create(self, name: str = "") -> dict:
        return self.bridge.run("create-desktop", Name=name)

    def switch(self, name_or_index) -> dict:
        index = self._resolve_desktop_index(name_or_index)
        return self.bridge.run("switch-desktop", Index=index)

    def move_window(self, app_query: str, desktop_name_or_index) -> dict:
        # Resolve the target desktop
        if isinstance(desktop_name_or_index, int):
            target_index = desktop_name_or_index
        else:
            target_index = self._resolve_desktop_index(desktop_name_or_index)

        # Ensure the desktop exists
        desktops = self.list()
        while target_index >= len(desktops):
            self.bridge.run("create-desktop", Name="")
            desktops = self.list()

        # Find the window
        windows = self.bridge.run("list-windows")
        matcher = AppMatcher(windows, threshold=self.threshold)
        match = matcher.best_match(app_query)
        if not match:
            raise ValueError(f"No windows matching '{app_query}'")

        return self.bridge.run("move-to-desktop", Handle=match["handle"], DesktopIndex=target_index)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_desktops.py -v`
Expected: All 10 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/desktops.py tests/test_desktops.py
git commit -m "feat: desktop manager with list, rename, create, switch, move-window"
```

---

### Task 8: Chrome Tab Introspection Module

**Files:**
- Create: `src/desktop_organizer/tabs.py`
- Create: `tests/test_tabs.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_tabs.py
import pytest
from unittest.mock import MagicMock
from desktop_organizer.tabs import TabManager


class TestTabManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_tabs = [
            {
                "windowTitle": "Claude - Google Chrome",
                "handle": 100,
                "tabs": [
                    {"title": "Claude", "memoryUsage": "188 MB"},
                    {"title": "GitHub - anthropics/claude-code", "memoryUsage": "126 MB"},
                    {"title": "New Tab", "memoryUsage": ""},
                ],
            },
            {
                "windowTitle": "Islington College - Google Chrome",
                "handle": 200,
                "tabs": [
                    {"title": "Inbox (74) - Islington College Mail", "memoryUsage": "286 MB"},
                    {"title": "Classrooms - mySecondTeacher", "memoryUsage": "100 MB"},
                ],
            },
        ]
        self.bridge.run.return_value = self.sample_tabs

    def test_list_returns_all_tabs(self):
        tm = TabManager(self.bridge)
        result = tm.list()
        assert len(result) == 2
        assert len(result[0]["tabs"]) == 3
        assert len(result[1]["tabs"]) == 2

    def test_find_by_title(self):
        tm = TabManager(self.bridge)
        results = tm.find("claude")
        assert len(results) == 1
        assert results[0]["tab"]["title"] == "Claude"
        assert results[0]["window_handle"] == 100

    def test_find_github(self):
        tm = TabManager(self.bridge)
        results = tm.find("github")
        assert len(results) == 1
        assert "anthropics" in results[0]["tab"]["title"]

    def test_find_multiple_results(self):
        tm = TabManager(self.bridge)
        results = tm.find("islington")
        assert len(results) >= 1

    def test_find_no_results(self):
        tm = TabManager(self.bridge)
        results = tm.find("nonexistent_xyz_12345")
        assert results == []

    def test_find_case_insensitive(self):
        tm = TabManager(self.bridge)
        results = tm.find("CLAUDE")
        assert len(results) == 1

    def test_focus_tab(self):
        tm = TabManager(self.bridge)
        # Reset to track calls
        self.bridge.run.side_effect = [self.sample_tabs, {"success": True}]
        tm.focus("github")
        calls = self.bridge.run.call_args_list
        assert calls[1][0][0] == "focus-tab"
        assert calls[1][1]["WindowHandle"] == 100
        assert calls[1][1]["TabIndex"] == 1  # GitHub is index 1

    def test_focus_no_match_raises(self):
        tm = TabManager(self.bridge)
        self.bridge.run.side_effect = [self.sample_tabs]
        with pytest.raises(ValueError, match="No tabs matching"):
            tm.focus("nonexistent_xyz_12345")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_tabs.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.tabs'`

- [ ] **Step 3: Implement tabs module**

```python
# src/desktop_organizer/tabs.py
from rapidfuzz import fuzz
from desktop_organizer.bridge import Bridge


class TabManager:
    def __init__(self, bridge: Bridge, threshold: int = 60):
        self.bridge = bridge
        self.threshold = threshold

    def list(self) -> list[dict]:
        return self.bridge.run("list-tabs")

    def find(self, query: str) -> list[dict]:
        """Fuzzy search across all tab titles. Returns list of {tab, window_handle, window_title, tab_index}."""
        all_tabs = self.list()
        results = []

        for window in all_tabs:
            for i, tab in enumerate(window["tabs"]):
                score = fuzz.partial_ratio(query.lower(), tab["title"].lower())
                if score >= self.threshold:
                    results.append({
                        "tab": tab,
                        "window_handle": window["handle"],
                        "window_title": window["windowTitle"],
                        "tab_index": i,
                        "score": score,
                    })

        results.sort(key=lambda x: -x["score"])
        return results

    def focus(self, query: str) -> dict:
        """Find and activate a tab by query. Returns the matched tab info."""
        results = self.find(query)
        if not results:
            raise ValueError(f"No tabs matching '{query}'")

        best = results[0]
        self.bridge.run(
            "focus-tab",
            WindowHandle=best["window_handle"],
            TabIndex=best["tab_index"],
        )
        return best
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_tabs.py -v`
Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/tabs.py tests/test_tabs.py
git commit -m "feat: Chrome tab manager with list, fuzzy find, and focus"
```

---

### Task 9: Workspace Profiles Module

**Files:**
- Create: `src/desktop_organizer/profiles.py`
- Create: `tests/test_profiles.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_profiles.py
import json
import pytest
from unittest.mock import MagicMock
from pathlib import Path
from desktop_organizer.profiles import ProfileManager


class TestProfileManager:
    def setup_method(self):
        self.bridge = MagicMock()
        self.sample_windows = [
            {"processName": "Code", "title": "Visual Studio Code", "handle": 100, "x": 0, "y": 0, "width": 1536, "height": 960, "state": "maximized"},
            {"processName": "chrome", "title": "Google Chrome", "handle": 200, "x": 0, "y": 0, "width": 768, "height": 960, "state": "normal"},
            {"processName": "Spotify", "title": "Spotify Premium", "handle": 300, "x": 768, "y": 0, "width": 768, "height": 960, "state": "normal"},
        ]
        self.sample_desktops = [
            {"id": "{AAA}", "index": 0, "name": "Code", "windows": [100, 200]},
            {"id": "{BBB}", "index": 1, "name": "Music", "windows": [300]},
        ]
        self._bridge_returns = {
            "list-windows": self.sample_windows,
            "list-desktops": self.sample_desktops,
            "get-screen-info": {"width": 1536, "height": 960, "workingWidth": 1536, "workingHeight": 920, "screens": []},
        }
        self.bridge.run.side_effect = lambda action, **kw: self._bridge_returns.get(action, {"success": True})

    def test_save_creates_profile_file(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        profile_file = tmp_config_dir / "profiles" / "coding.json"
        assert profile_file.exists()
        data = json.loads(profile_file.read_text())
        assert data["name"] == "coding"
        assert len(data["desktops"]) == 2
        assert len(data["windows"]) == 3

    def test_save_captures_desktop_names(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        data = json.loads((tmp_config_dir / "profiles" / "coding.json").read_text())
        assert data["desktops"][0]["name"] == "Code"
        assert data["desktops"][1]["name"] == "Music"

    def test_save_captures_window_state(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        pm.save("coding")
        data = json.loads((tmp_config_dir / "profiles" / "coding.json").read_text())
        code_win = next(w for w in data["windows"] if w["app"] == "Code")
        assert code_win["state"] == "maximized"

    def test_list_profiles(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        (profiles_dir / "coding.json").write_text(json.dumps({"name": "coding", "desktops": [], "windows": []}))
        (profiles_dir / "meeting.json").write_text(json.dumps({"name": "meeting", "desktops": [], "windows": []}))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        names = pm.list()
        assert sorted(names) == ["coding", "meeting"]

    def test_list_empty(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        assert pm.list() == []

    def test_delete_profile(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        (profiles_dir / "coding.json").write_text(json.dumps({"name": "coding"}))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        pm.delete("coding")
        assert not (profiles_dir / "coding.json").exists()

    def test_delete_nonexistent_raises(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        with pytest.raises(ValueError, match="No profile named"):
            pm.delete("nonexistent")

    def test_load_returns_profile_data(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        profile_data = {
            "name": "coding",
            "desktops": [{"index": 0, "name": "Code"}],
            "windows": [
                {"app": "Code", "title_match": "Visual Studio Code", "desktop": 0, "state": "maximized", "x": 0, "y": 0, "width": 1536, "height": 960},
            ],
        }
        (profiles_dir / "coding.json").write_text(json.dumps(profile_data))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        result = pm.load("coding")
        assert result["name"] == "coding"

    def test_load_nonexistent_raises(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        with pytest.raises(ValueError, match="No profile named"):
            pm.load("nonexistent")

    def test_suggest_with_coding_apps(self, tmp_config_dir):
        pm = ProfileManager(self.bridge, profiles_dir=tmp_config_dir / "profiles")
        suggestion = pm.suggest()
        # With Code + Chrome + Spotify, should suggest something
        assert isinstance(suggestion, dict)
        assert "name" in suggestion
        assert "apps" in suggestion

    def test_load_renames_desktops(self, tmp_config_dir):
        profiles_dir = tmp_config_dir / "profiles"
        profile_data = {
            "name": "coding",
            "desktops": [{"index": 0, "name": "Work"}, {"index": 1, "name": "Fun"}],
            "windows": [],
        }
        (profiles_dir / "coding.json").write_text(json.dumps(profile_data))
        pm = ProfileManager(self.bridge, profiles_dir=profiles_dir)
        pm.load("coding")
        rename_calls = [c for c in self.bridge.run.call_args_list if c[0][0] == "rename-desktop"]
        assert len(rename_calls) == 2
        assert rename_calls[0][1]["Name"] == "Work"
        assert rename_calls[1][1]["Name"] == "Fun"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_profiles.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.profiles'`

- [ ] **Step 3: Implement profiles module**

```python
# src/desktop_organizer/profiles.py
import json
from datetime import datetime, timezone
from pathlib import Path
from desktop_organizer.bridge import Bridge
from desktop_organizer.matcher import AppMatcher

# App categories for profile suggestion
APP_CATEGORIES = {
    "coding": ["Code", "WindowsTerminal", "cmd", "powershell", "idea", "pycharm", "webstorm"],
    "browsing": ["chrome", "msedge", "firefox"],
    "communication": ["Teams", "Slack", "Discord", "Zoom"],
    "media": ["Spotify", "vlc", "mpv"],
    "office": ["WINWORD", "EXCEL", "POWERPNT", "OUTLOOK"],
    "design": ["figma", "Photoshop", "Illustrator"],
}


class ProfileManager:
    def __init__(self, bridge: Bridge, profiles_dir: Path | None = None, threshold: int = 60):
        self.bridge = bridge
        self.profiles_dir = profiles_dir or (Path.home() / ".config" / "desktop-organizer" / "profiles")
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self.threshold = threshold

    def save(self, name: str) -> dict:
        windows = self.bridge.run("list-windows")
        desktops = self.bridge.run("list-desktops")

        profile = {
            "name": name,
            "created": datetime.now(timezone.utc).isoformat(),
            "desktops": [
                {"index": d["index"], "name": d["name"]}
                for d in desktops
            ],
            "windows": [
                {
                    "app": w["processName"],
                    "title_match": w["title"],
                    "desktop": self._find_window_desktop(w["handle"], desktops),
                    "state": w["state"],
                    "x": w["x"],
                    "y": w["y"],
                    "width": w["width"],
                    "height": w["height"],
                }
                for w in windows
            ],
        }

        profile_file = self.profiles_dir / f"{name}.json"
        profile_file.write_text(json.dumps(profile, indent=2))
        return profile

    def _find_window_desktop(self, handle: int, desktops: list[dict]) -> int:
        for d in desktops:
            if handle in d.get("windows", []):
                return d["index"]
        return 0

    def load(self, name: str) -> dict:
        profile_file = self.profiles_dir / f"{name}.json"
        if not profile_file.exists():
            raise ValueError(f"No profile named '{name}'")

        profile = json.loads(profile_file.read_text())

        # Rename desktops
        for d in profile.get("desktops", []):
            if d.get("name"):
                self.bridge.run("rename-desktop", Index=d["index"], Name=d["name"])

        # Get current windows for matching
        current_windows = self.bridge.run("list-windows")
        matcher = AppMatcher(current_windows, threshold=self.threshold)
        missing_apps = []

        for pw in profile.get("windows", []):
            match = matcher.best_match(pw["app"])
            if not match:
                missing_apps.append(pw["app"])
                continue

            # Move to desktop if specified
            if "desktop" in pw:
                self.bridge.run("move-to-desktop", Handle=match["handle"], DesktopIndex=pw["desktop"])

            # Apply window state
            if pw.get("state") == "maximized":
                self.bridge.run("show-window", Handle=match["handle"], State="maximize")
            elif pw.get("state") == "minimized":
                self.bridge.run("show-window", Handle=match["handle"], State="minimize")
            else:
                self.bridge.run(
                    "move-window",
                    Handle=match["handle"],
                    X=pw.get("x", 0),
                    Y=pw.get("y", 0),
                    Width=pw.get("width", 800),
                    Height=pw.get("height", 600),
                )

        profile["missing_apps"] = missing_apps
        return profile

    def list(self) -> list[str]:
        return sorted([
            f.stem for f in self.profiles_dir.glob("*.json")
        ])

    def delete(self, name: str) -> None:
        profile_file = self.profiles_dir / f"{name}.json"
        if not profile_file.exists():
            raise ValueError(f"No profile named '{name}'")
        profile_file.unlink()

    def suggest(self) -> dict:
        windows = self.bridge.run("list-windows")
        app_names = [w["processName"].lower() for w in windows]

        # Count apps per category
        category_counts = {}
        for category, apps in APP_CATEGORIES.items():
            count = sum(1 for a in app_names if any(a == app.lower() for app in apps))
            if count > 0:
                category_counts[category] = count

        # Pick the dominant category
        if category_counts:
            dominant = max(category_counts, key=category_counts.get)
        else:
            dominant = "general"

        return {
            "name": dominant,
            "apps": [w["processName"] for w in windows],
            "categories": category_counts,
        }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_profiles.py -v`
Expected: All 12 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/profiles.py tests/test_profiles.py
git commit -m "feat: profile manager with save, load, list, delete, and suggest"
```

---

### Task 10: CLI Entry Point

**Files:**
- Create: `src/desktop_organizer/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_cli.py
import json
import pytest
from unittest.mock import MagicMock, patch
from click.testing import CliRunner
from desktop_organizer.cli import cli


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_all():
    """Mock the Bridge so CLI tests don't call PowerShell."""
    sample_windows = [
        {"processName": "chrome", "title": "Google Chrome", "handle": 100, "x": 0, "y": 0, "width": 1536, "height": 960, "state": "maximized"},
        {"processName": "Spotify", "title": "Spotify Premium", "handle": 200, "x": 768, "y": 0, "width": 768, "height": 960, "state": "normal"},
    ]
    sample_desktops = [
        {"id": "{AAA}", "index": 0, "name": "Main", "windows": [100]},
        {"id": "{BBB}", "index": 1, "name": "", "windows": [200]},
    ]
    sample_tabs = [
        {"windowTitle": "Google Chrome", "handle": 100, "tabs": [
            {"title": "Claude", "memoryUsage": "188 MB"},
            {"title": "GitHub", "memoryUsage": "126 MB"},
        ]},
    ]
    screen_info = {"width": 1536, "height": 960, "workingWidth": 1536, "workingHeight": 920, "screens": []}

    def dispatch(action, **kwargs):
        returns = {
            "list-windows": sample_windows,
            "list-desktops": sample_desktops,
            "list-tabs": sample_tabs,
            "get-screen-info": screen_info,
        }
        return returns.get(action, {"success": True})

    with patch("desktop_organizer.cli.Bridge") as MockBridge:
        instance = MockBridge.return_value
        instance.run.side_effect = dispatch
        yield instance


class TestCLIList:
    def test_list_windows(self, runner, mock_all):
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "chrome" in result.output
        assert "Spotify" in result.output

    def test_list_json_output(self, runner, mock_all):
        result = runner.invoke(cli, ["list", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 2


class TestCLISnap:
    def test_snap_left(self, runner, mock_all):
        result = runner.invoke(cli, ["snap", "chrome", "left"])
        assert result.exit_code == 0
        assert "chrome" in result.output.lower() or "Chrome" in result.output

    def test_snap_unknown_position(self, runner, mock_all):
        result = runner.invoke(cli, ["snap", "chrome", "diagonal"])
        assert result.exit_code != 0 or "Unknown" in result.output or "error" in result.output.lower()


class TestCLIDesktops:
    def test_desktops_list(self, runner, mock_all):
        result = runner.invoke(cli, ["desktops", "list"])
        assert result.exit_code == 0
        assert "Main" in result.output

    def test_desktops_rename(self, runner, mock_all):
        result = runner.invoke(cli, ["desktops", "rename", "0", "Work"])
        assert result.exit_code == 0


class TestCLITabs:
    def test_tabs_list(self, runner, mock_all):
        result = runner.invoke(cli, ["tabs", "list"])
        assert result.exit_code == 0
        assert "Claude" in result.output

    def test_tabs_find(self, runner, mock_all):
        result = runner.invoke(cli, ["tabs", "find", "claude"])
        assert result.exit_code == 0
        assert "Claude" in result.output


class TestCLIProfile:
    def test_profile_list_empty(self, runner, mock_all, tmp_path):
        with patch("desktop_organizer.cli.Config") as MockConfig:
            MockConfig.return_value.profiles_dir = tmp_path
            MockConfig.return_value.fuzzy_threshold = 60
            MockConfig.return_value.snap_zones = {}
            result = runner.invoke(cli, ["profile", "list"])
            assert result.exit_code == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_cli.py -v`
Expected: FAIL -- `ModuleNotFoundError: No module named 'desktop_organizer.cli'`

- [ ] **Step 3: Implement CLI**

```python
# src/desktop_organizer/cli.py
import json
import click
from desktop_organizer.bridge import Bridge, BridgeError
from desktop_organizer.config import Config
from desktop_organizer.windows import WindowManager
from desktop_organizer.desktops import DesktopManager
from desktop_organizer.tabs import TabManager
from desktop_organizer.profiles import ProfileManager


@click.group()
@click.pass_context
def cli(ctx):
    """Desktop Organizer - Agentic Windows 11 window management from WSL2."""
    ctx.ensure_object(dict)
    ctx.obj["bridge"] = Bridge()
    ctx.obj["config"] = Config()


# --- Window commands ---

@cli.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.pass_context
def list_windows(ctx, as_json):
    """List all windows."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    windows = wm.list()
    if as_json:
        click.echo(json.dumps(windows, indent=2))
    else:
        for w in windows:
            state = f" [{w['state']}]" if w["state"] != "normal" else ""
            click.echo(f"  {w['processName']:20s} {w['title'][:60]:60s} {w['width']}x{w['height']}{state}")


@cli.command()
@click.argument("app")
@click.argument("position")
@click.pass_context
def snap(ctx, app, position):
    """Snap a window to a position (left, right, top-left, top-right, bottom-left, bottom-right, center, maximized, minimized)."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    try:
        matches = wm.snap(app, position)
        for m in matches:
            click.echo(f"Snapped {m['processName']} ({m['title'][:40]}) to {position}")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@cli.command()
@click.argument("app")
@click.argument("x", type=int)
@click.argument("y", type=int)
@click.pass_context
def move(ctx, app, x, y):
    """Move a window to position (x, y)."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    try:
        matches = wm.move(app, x, y)
        for m in matches:
            click.echo(f"Moved {m['processName']} to ({x}, {y})")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@cli.command()
@click.argument("app")
@click.argument("width", type=int)
@click.argument("height", type=int)
@click.pass_context
def resize(ctx, app, width, height):
    """Resize a window."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    try:
        matches = wm.resize(app, width, height)
        for m in matches:
            click.echo(f"Resized {m['processName']} to {width}x{height}")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@cli.command()
@click.argument("app")
@click.pass_context
def focus(ctx, app):
    """Bring a window to the foreground."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    try:
        w = wm.focus(app)
        click.echo(f"Focused {w['processName']} ({w['title'][:40]})")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@cli.command("close")
@click.argument("app")
@click.pass_context
def close_window(ctx, app):
    """Close a window."""
    wm = WindowManager(ctx.obj["bridge"], ctx.obj["config"])
    try:
        matches = wm.close(app)
        for m in matches:
            click.echo(f"Closed {m['processName']} ({m['title'][:40]})")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


# --- Desktop commands ---

@cli.group()
def desktops():
    """Manage virtual desktops."""
    pass


@desktops.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.pass_context
def desktops_list(ctx, as_json):
    """List all virtual desktops."""
    dm = DesktopManager(ctx.obj["bridge"])
    dlist = dm.list()
    if as_json:
        click.echo(json.dumps(dlist, indent=2))
    else:
        for d in dlist:
            name = d["name"] or "(unnamed)"
            win_count = len(d.get("windows", []))
            click.echo(f"  Desktop {d['index']}: {name} ({win_count} windows)")


@desktops.command("rename")
@click.argument("index_or_name")
@click.argument("new_name")
@click.pass_context
def desktops_rename(ctx, index_or_name, new_name):
    """Rename a desktop."""
    dm = DesktopManager(ctx.obj["bridge"])
    try:
        idx = int(index_or_name)
    except ValueError:
        idx = index_or_name
    try:
        dm.rename(idx, new_name)
        click.echo(f"Renamed desktop {index_or_name} to '{new_name}'")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@desktops.command("create")
@click.argument("name", default="")
@click.pass_context
def desktops_create(ctx, name):
    """Create a new desktop."""
    dm = DesktopManager(ctx.obj["bridge"])
    try:
        dm.create(name)
        click.echo(f"Created desktop{' ' + name if name else ''}")
    except BridgeError as e:
        raise click.ClickException(str(e))


@desktops.command("switch")
@click.argument("name_or_index")
@click.pass_context
def desktops_switch(ctx, name_or_index):
    """Switch to a desktop."""
    dm = DesktopManager(ctx.obj["bridge"])
    try:
        idx = int(name_or_index)
    except ValueError:
        idx = name_or_index
    try:
        dm.switch(idx)
        click.echo(f"Switched to desktop {name_or_index}")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@desktops.command("move")
@click.argument("app")
@click.argument("desktop")
@click.pass_context
def desktops_move(ctx, app, desktop):
    """Move a window to a desktop."""
    dm = DesktopManager(ctx.obj["bridge"], threshold=ctx.obj["config"].fuzzy_threshold)
    try:
        idx = int(desktop)
    except ValueError:
        idx = desktop
    try:
        dm.move_window(app, idx)
        click.echo(f"Moved {app} to desktop {desktop}")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


# --- Tab commands ---

@cli.group()
def tabs():
    """Chrome tab introspection."""
    pass


@tabs.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.pass_context
def tabs_list(ctx, as_json):
    """List all Chrome tabs."""
    tm = TabManager(ctx.obj["bridge"])
    tab_data = tm.list()
    if as_json:
        click.echo(json.dumps(tab_data, indent=2))
    else:
        for window in tab_data:
            click.echo(f"\n  {window['windowTitle']}")
            for i, tab in enumerate(window["tabs"]):
                mem = f" ({tab['memoryUsage']})" if tab["memoryUsage"] else ""
                click.echo(f"    [{i}] {tab['title']}{mem}")


@tabs.command("find")
@click.argument("query")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.pass_context
def tabs_find(ctx, query, as_json):
    """Search Chrome tabs by title."""
    tm = TabManager(ctx.obj["bridge"])
    results = tm.find(query)
    if as_json:
        click.echo(json.dumps(results, indent=2))
    else:
        if not results:
            click.echo(f"No tabs matching '{query}'")
        else:
            for r in results:
                mem = f" ({r['tab']['memoryUsage']})" if r["tab"]["memoryUsage"] else ""
                click.echo(f"  {r['tab']['title']}{mem}")
                click.echo(f"    in: {r['window_title']} (tab {r['tab_index']})")


@tabs.command("focus")
@click.argument("query")
@click.pass_context
def tabs_focus(ctx, query):
    """Focus a Chrome tab by title search."""
    tm = TabManager(ctx.obj["bridge"])
    try:
        result = tm.focus(query)
        click.echo(f"Focused tab: {result['tab']['title']}")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


# --- Profile commands ---

@cli.group()
def profile():
    """Workspace profiles."""
    pass


@profile.command("save")
@click.argument("name")
@click.pass_context
def profile_save(ctx, name):
    """Save current arrangement as a profile."""
    pm = ProfileManager(
        ctx.obj["bridge"],
        profiles_dir=ctx.obj["config"].profiles_dir,
        threshold=ctx.obj["config"].fuzzy_threshold,
    )
    data = pm.save(name)
    click.echo(f"Saved profile '{name}' ({len(data['windows'])} windows, {len(data['desktops'])} desktops)")


@profile.command("load")
@click.argument("name")
@click.pass_context
def profile_load(ctx, name):
    """Load and apply a workspace profile."""
    pm = ProfileManager(
        ctx.obj["bridge"],
        profiles_dir=ctx.obj["config"].profiles_dir,
        threshold=ctx.obj["config"].fuzzy_threshold,
    )
    try:
        result = pm.load(name)
        click.echo(f"Loaded profile '{name}'")
        if result.get("missing_apps"):
            for app in result["missing_apps"]:
                click.echo(f"  Missing: {app} (not running)")
    except (ValueError, BridgeError) as e:
        raise click.ClickException(str(e))


@profile.command("list")
@click.pass_context
def profile_list(ctx):
    """List saved profiles."""
    pm = ProfileManager(
        ctx.obj["bridge"],
        profiles_dir=ctx.obj["config"].profiles_dir,
    )
    names = pm.list()
    if not names:
        click.echo("No saved profiles")
    else:
        for name in names:
            click.echo(f"  {name}")


@profile.command("delete")
@click.argument("name")
@click.pass_context
def profile_delete(ctx, name):
    """Delete a saved profile."""
    pm = ProfileManager(
        ctx.obj["bridge"],
        profiles_dir=ctx.obj["config"].profiles_dir,
    )
    try:
        pm.delete(name)
        click.echo(f"Deleted profile '{name}'")
    except ValueError as e:
        raise click.ClickException(str(e))


@profile.command("suggest")
@click.pass_context
def profile_suggest(ctx):
    """Suggest a profile based on current windows."""
    pm = ProfileManager(
        ctx.obj["bridge"],
        profiles_dir=ctx.obj["config"].profiles_dir,
    )
    suggestion = pm.suggest()
    click.echo(f"Suggested profile name: {suggestion['name']}")
    click.echo(f"Running apps: {', '.join(suggestion['apps'])}")
    if suggestion["categories"]:
        click.echo("Categories:")
        for cat, count in sorted(suggestion["categories"].items(), key=lambda x: -x[1]):
            click.echo(f"  {cat}: {count} apps")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_cli.py -v`
Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/cli.py tests/test_cli.py
git commit -m "feat: Click CLI with window, desktop, tab, and profile command groups"
```

---

### Task 11: First-Run Setup (VirtualDesktop Module Install)

**Files:**
- Modify: `src/desktop_organizer/cli.py` (add setup command)

- [ ] **Step 1: Write failing test**

Add to `tests/test_cli.py`:

```python
class TestCLISetup:
    def test_setup_installs_virtualdesktop(self, runner, mock_all):
        mock_all.run.side_effect = lambda action, **kw: {"success": True, "version": "1.0.0"} if action == "install-virtualdesktop" else {"success": True}
        result = runner.invoke(cli, ["setup"])
        assert result.exit_code == 0
        assert "VirtualDesktop" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_cli.py::TestCLISetup -v`
Expected: FAIL -- no `setup` command.

- [ ] **Step 3: Add setup command to cli.py**

Add before the `if __name__` block at the end of `cli.py`:

```python
@cli.command()
@click.pass_context
def setup(ctx):
    """First-run setup: install VirtualDesktop PowerShell module."""
    bridge = ctx.obj["bridge"]
    click.echo("Installing VirtualDesktop PowerShell module...")
    try:
        result = bridge.run("install-virtualdesktop")
        if result.get("success"):
            click.echo(f"VirtualDesktop module installed (version {result.get('version', 'unknown')})")
        else:
            click.echo(f"Warning: VirtualDesktop install failed: {result.get('error', 'unknown error')}")
            click.echo("Desktop management will use keyboard simulation fallback.")
    except BridgeError as e:
        click.echo(f"Warning: VirtualDesktop install failed: {e}")
        click.echo("Desktop management will use keyboard simulation fallback.")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/test_cli.py::TestCLISetup -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/desktop_organizer/cli.py tests/test_cli.py
git commit -m "feat: setup command for VirtualDesktop module installation"
```

---

### Task 12: Claude Code Skill Definition

**Files:**
- Create: `skill/windows-manager.md`

- [ ] **Step 1: Create the skill file**

```markdown
---
name: windows-manager
description: Agentic Windows 11 window management. Manages windows, virtual desktops, Chrome tabs, and workspace profiles. Triggers on /windows, or natural language about arranging/moving/resizing windows, managing desktops, finding tabs, or loading workspace layouts.
---

You are an agentic Windows 11 window manager. You help the user manage their windows, virtual desktops, Chrome tabs, and workspace profiles using the `desktop-organizer` CLI tool.

## Tool

The CLI is at: `desktop-organizer` (installed via pip in the user's WSL environment).
Project location: `/home/aayushms/work/pet_projects/desktop-organizer`

If `desktop-organizer` is not on PATH, use: `python -m desktop_organizer.cli`

## First Run

If the user hasn't run setup yet, run:
```bash
desktop-organizer setup
```

## Commands Reference

### Window Management
```bash
desktop-organizer list [--json]              # List all windows
desktop-organizer snap <app> <position>      # Snap: left, right, top-left, top-right, bottom-left, bottom-right, center, maximized, minimized
desktop-organizer move <app> <x> <y>         # Move window to position
desktop-organizer resize <app> <w> <h>       # Resize window
desktop-organizer focus <app>                # Bring to foreground
desktop-organizer close <app>                # Close window
```

### Virtual Desktops
```bash
desktop-organizer desktops list [--json]     # List desktops
desktop-organizer desktops rename <idx> <name>  # Rename desktop
desktop-organizer desktops create [name]     # Create desktop
desktop-organizer desktops switch <name|idx> # Switch desktop
desktop-organizer desktops move <app> <desktop>  # Move window to desktop
```

### Chrome Tabs
```bash
desktop-organizer tabs list [--json]         # List all Chrome tabs
desktop-organizer tabs find <query>          # Search tabs
desktop-organizer tabs focus <query>         # Focus a tab
```

### Profiles
```bash
desktop-organizer profile save <name>        # Save current layout
desktop-organizer profile load <name>        # Restore layout
desktop-organizer profile list               # List profiles
desktop-organizer profile delete <name>      # Delete profile
desktop-organizer profile suggest            # Suggest profile name
```

## How to Use

1. **Always start by listing** what's currently open: run `desktop-organizer list` and/or `desktop-organizer desktops list` to understand the current state.
2. **Translate the user's intent** into one or more CLI commands. Chain them with `&&`.
3. **Execute immediately** and report a summary of what was done.
4. **For missing apps:** If the user wants to arrange an app that isn't running, ask: "[App] isn't running. Want me to launch it?"
5. **Use `--json` output** when you need to parse results programmatically (e.g., to make decisions about what to do next).

## Examples

User: "put chrome on the left and vs code on the right"
→ `desktop-organizer snap chrome left && desktop-organizer snap code right`

User: "show me what's open"
→ `desktop-organizer list`

User: "what tabs do I have about Claude?"
→ `desktop-organizer tabs find claude`

User: "set up my coding workspace"
→ `desktop-organizer profile load coding`

User: "save this arrangement as meetings"
→ `desktop-organizer profile save meetings`

User: "rename desktop 1 to Work"
→ `desktop-organizer desktops rename 0 Work` (note: 0-indexed)

User: "move spotify to the music desktop"
→ `desktop-organizer desktops move spotify Music`

User: "tile chrome and vs code side by side, spotify minimized"
→ `desktop-organizer snap chrome left && desktop-organizer snap code right && desktop-organizer snap spotify minimized`

User: "organize my desktops: Code, Research, Communication"
→ `desktop-organizer desktops rename 0 Code && desktop-organizer desktops rename 1 Research && desktop-organizer desktops rename 2 Communication`
```

- [ ] **Step 2: Verify the skill file is valid**

Run: `cat /home/aayushms/work/pet_projects/desktop-organizer/skill/windows-manager.md | head -5`
Expected: Shows the YAML frontmatter.

- [ ] **Step 3: Commit**

```bash
git add skill/windows-manager.md
git commit -m "feat: Claude Code skill definition for windows-manager"
```

---

### Task 13: Run Full Test Suite and Integration Test

**Files:** No new files.

- [ ] **Step 1: Run all unit tests**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && python -m pytest tests/ -v`
Expected: All tests PASS.

- [ ] **Step 2: Run bridge integration test (list-windows)**

Run: `powershell.exe -NoProfile -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action list-windows`
Expected: JSON array of current windows.

- [ ] **Step 3: Run bridge integration test (list-tabs)**

Run: `powershell.exe -NoProfile -File /home/aayushms/work/pet_projects/desktop-organizer/scripts/bridge.ps1 -Action list-tabs`
Expected: JSON array of Chrome windows with tabs.

- [ ] **Step 4: Run CLI integration test**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && desktop-organizer list`
Expected: Table of current windows.

- [ ] **Step 5: Run CLI snap test (manual verification)**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && desktop-organizer snap spotify right`
Expected: Spotify window moves to the right half of the screen.

- [ ] **Step 6: Run CLI tab test**

Run: `cd /home/aayushms/work/pet_projects/desktop-organizer && desktop-organizer tabs find claude`
Expected: Shows tabs with "Claude" in the title.

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "chore: verify all tests pass and integration works"
```

---

### Task 14: Install Skill into Claude Code

**Files:** No new files -- configuration step.

- [ ] **Step 1: Determine Claude Code skills directory**

Run: `ls ~/.claude/skills/ 2>/dev/null || echo "No skills dir yet"`
Expected: Shows existing skills or that the directory doesn't exist yet.

- [ ] **Step 2: Symlink or copy skill file**

Run: `mkdir -p ~/.claude/skills && ln -sf /home/aayushms/work/pet_projects/desktop-organizer/skill/windows-manager.md ~/.claude/skills/windows-manager.md`
Expected: Skill is now available to Claude Code.

- [ ] **Step 3: Verify skill appears in Claude Code**

Start a new Claude Code session and check if `/windows` is recognized as a skill trigger.

- [ ] **Step 4: Test the skill end-to-end**

In Claude Code, say: "show me what windows are open"
Expected: Claude invokes the windows-manager skill, runs `desktop-organizer list`, and shows results.

- [ ] **Step 5: Commit any config changes**

```bash
cd /home/aayushms/work/pet_projects/desktop-organizer
git add -A
git commit -m "feat: install skill into Claude Code skills directory"
```
