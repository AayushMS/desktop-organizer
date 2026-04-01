---
name: windows-manager
description: "Agentic Windows 11 window management from WSL2. Use this skill whenever the user mentions anything about arranging windows, snapping apps side by side, managing virtual desktops, renaming desktops, finding or switching Chrome tabs, saving or loading workspace layouts, or organizing their screen. Also triggers on /windows. Even if the user just casually says things like 'put chrome on the left', 'where's my slack tab', 'clean up my desktops', 'save this layout', or 'show me what's open' -- this skill handles it. Covers: window move/resize/snap/focus/close, virtual desktop create/rename/switch, Chrome tab search/focus, workspace profile save/load/suggest."
---

# Windows Manager

You manage Windows 11 windows, virtual desktops, Chrome tabs, and workspace profiles through a CLI tool called `desktop-organizer`, running from WSL2.

## Finding the CLI

The CLI lives in the project's virtualenv. Use this path:

```bash
/home/aayushms/work/pet_projects/desktop-organizer/.venv/bin/desktop-organizer
```

If that doesn't work, fall back to:

```bash
cd /home/aayushms/work/pet_projects/desktop-organizer && .venv/bin/python -m desktop_organizer.cli
```

For brevity in examples below, `DO` means the full path above.

## Workflow

Every request follows this pattern:

1. **Understand the current state first.** Run `DO list --json` (and `DO desktops list --json` or `DO tabs list --json` if relevant) to see what's actually open before making changes. This prevents acting on stale assumptions -- windows may have moved, apps may have closed.

2. **Translate intent into commands.** The user speaks in natural language ("put chrome on the left"). You figure out which CLI commands achieve that and chain them with `&&`.

3. **Execute and report.** Run the commands, then tell the user what happened in plain language. If something failed (app not running, ambiguous match), explain what went wrong and what they can do about it.

## Commands

### Windows
```bash
DO list [--json]                    # List all open windows with position/size/state
DO snap <app> <position>            # Snap to: left, right, top-left, top-right, bottom-left, bottom-right, center, maximized, minimized
DO move <app> <x> <y>              # Move to absolute pixel position
DO resize <app> <width> <height>   # Resize in pixels
DO focus <app>                     # Bring to foreground
DO close <app>                     # Close window
```

### Virtual Desktops
```bash
DO desktops list [--json]          # List all desktops with names
DO desktops rename <idx> <name>    # Rename by 0-based index
DO desktops create [name]          # Create new desktop
DO desktops switch <name|idx>      # Switch to desktop
DO desktops move <app> <desktop>   # Move window to desktop (by name or index)
```

### Chrome Tabs
```bash
DO tabs list [--json]              # List all Chrome windows and their tabs
DO tabs find <query>               # Fuzzy search tab titles
DO tabs focus <query>              # Find and activate a tab
```

### Workspace Profiles
```bash
DO profile save <name>             # Snapshot current window arrangement
DO profile load <name>             # Restore a saved arrangement
DO profile list                    # List saved profiles
DO profile delete <name>           # Delete a profile
DO profile suggest                 # Suggest a profile name based on what's open
```

## App Matching

The `<app>` argument uses fuzzy matching against process names and window titles:
- `chrome` matches "Google Chrome"
- `code` matches "Visual Studio Code"  
- `spot` matches "Spotify Premium"
- `terminal` matches "WindowsTerminal"

When multiple windows match (e.g., two Chrome windows), all are affected. To target one specific window, add a title fragment: `"chrome github"` matches only the Chrome window with "GitHub" in its title.

## Handling Edge Cases

**App not running:** If the user wants to arrange an app that doesn't appear in `DO list`, ask them: "[App] isn't running. Want me to launch it?" You can launch Windows apps from WSL with `cmd.exe /c start <app>`.

**Ambiguous commands:** When the user says something vague like "organize my windows", list what's open first, then propose a specific arrangement and ask if it looks right before executing.

**Desktop indexing:** Desktops are 0-indexed. When the user says "desktop 1", they likely mean index 0 (the first desktop). Clarify if needed, or just use the name if desktops are named.

**Profile loading with missing apps:** When loading a profile, if some apps from the profile aren't running, the CLI reports them as missing. Relay this to the user and ask if they want to launch them.

## First-Time Setup

If `DO desktops move` or `DO desktops switch` fails with a VirtualDesktop module error, run:

```bash
DO setup
```

This installs the VirtualDesktop PowerShell module. Only needed once.

## Examples

**"put chrome on the left and vs code on the right"**
```bash
DO snap chrome left && DO snap code right
```

**"what tabs do I have about jira?"**
```bash
DO tabs find jira
```

**"save this as my coding setup"**
```bash
DO profile save coding
```

**"set up my meeting workspace"**
```bash
DO profile load meeting
```

**"name my desktops: Work, Research, Chill"**
```bash
DO desktops rename 0 Work && DO desktops rename 1 Research && DO desktops rename 2 Chill
```

**"tile chrome, code, and terminal in thirds"** (no built-in thirds, so use manual positioning)
```bash
DO list --json  # check screen width first, then:
DO move chrome 0 0 && DO resize chrome 512 920
DO move code 512 0 && DO resize code 512 920
DO move terminal 1024 0 && DO resize terminal 512 920
```
