from __future__ import annotations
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
    """Snap a window to a position."""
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
