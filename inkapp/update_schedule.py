"""When Inkline checks for updates while it isn't running: at login, every day or every week, as the person chose
under Help → Check for updates automatically. Inkline sets it up itself, for the person only (no administrator
password), whichever way it was installed:

- Linux: a systemd user timer, ~/.config/systemd/user/inkline-update.{timer,service}. It runs `inkline
  --check-updates` at login and/or on the interval, catching up after the computer was off.
- Windows: "At login" is a value under the user's Run key; every day or week, a Task Scheduler task of the user's
  own, started late if the computer was off when it was due. Both run cmd.exe (to see that Inkline is still there)
  inside a console host with no window (`conhost --headless`, in Windows 10 since 1809 and in 11; Inkline needs
  10 or 11), so nothing flashes on the screen at login or when the task runs.
- macOS: a launchd agent of the user's own, ~/Library/LaunchAgents/io.github.gshoe2006.Inkline.update.plist.

Each removes itself once the Inkline it starts is gone: a package removed, Inkline.app dragged to the Trash, the
portable folder deleted, or another user's uninstall (`.run --system`, the Windows installer for all users) that could
only remove its own user's check. It first looks for the program; if it isn't there, it deletes its own files (the
units, the plist, the task or Run value) and stops, rather than fail at every login or every day for ever.
- Flatpak and Snap: none (a sandbox can't set either up, and they update the app themselves); Inkline still checks
  when it starts.

`--check-updates` (update_check.py) looks for a newer version and, if there is one, shows a desktop notification whose
Update button opens Inkline's update box. Nothing is installed without the person.
"""

import os
import shutil
import subprocess
import sys

from . import updater

SCHEDULES = {"start": "When Inkline starts", "login": "At login", "daily": "Every day", "weekly": "Every week"}
BACKGROUND = ("login", "daily", "weekly")   # need a timer or task: Inkline isn't running when they're due
UNIT = "inkline-update"
TASK = "Inkline update check"
RUN_VALUE = "Inkline update check"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def supported(kind=None, platform=None):
    """Whether this copy can check while it isn't running (not in a Flatpak or Snap; on Linux, Windows or macOS)."""
    kind = kind or updater.install_kind()
    platform = platform or sys.platform
    return kind not in ("flatpak", "snap") and (platform.startswith("linux") or platform in ("win32", "darwin"))


def command(kind=None, env=None, root=updater.ROOT):
    """How the timer or task starts this Inkline: an absolute program first (the timer checks it's still there)."""
    env = os.environ if env is None else env
    kind = kind or updater.install_kind(env=env)
    if kind in ("windows", "windows-portable", "macos"):   # the app's own program (Inkline.exe, or Inkline.app's)
        return [sys.executable]
    if kind == "source":
        return [sys.executable, os.path.join(root, "inkline.py")]
    cmd = updater.relaunch_command(kind, env)
    if not os.path.isabs(cmd[0]):   # the .deb and Arch package's /usr/bin/inkline
        cmd = [shutil.which(cmd[0], path=env.get("PATH")) or "/usr/bin/inkline"] + cmd[1:]
    return cmd


def _quote(arg):
    """An argument as systemd's ExecStart= reads it (% and $ doubled: a unit's specifiers and variables)."""
    arg = arg.replace("%", "%%").replace("$", "$$")
    return '"' + arg.replace("\\", "\\\\").replace('"', '\\"') + '"' if any(c in arg for c in ' "\\\'') else arg


# the service's shell: start Inkline if it's still there, else turn the timer off and delete both units ($1 is their
# folder, then the command; "$$" is how a unit writes "$")
GONE_LINUX = ('d=$$1; shift; if [ -x "$$1" ]; then exec "$$@" --check-updates; fi; '
              f'systemctl --user disable {UNIT}.timer; rm -f "$$d/{UNIT}.timer" "$$d/{UNIT}.service"; '
              'systemctl --user daemon-reload')


def systemd_units(schedule, cmd, folder=None):
    """{file name: contents} for the user timer and the service it starts (the units live in folder, unit_dir())."""
    folder = folder or unit_dir()
    service = ("[Unit]\nDescription=Check for a new version of Inkline\n\n"
               "[Service]\nType=oneshot\n"
               f"ExecStart=/bin/sh -c '{GONE_LINUX}' inkline-update "
               f"{' '.join(_quote(a) for a in [folder] + list(cmd))}\n")
    when = {"login": "OnStartupSec=2min\n",   # the user's systemd starts at login
            "daily": "OnStartupSec=5min\nOnCalendar=daily\nPersistent=true\nRandomizedDelaySec=1h\n",
            "weekly": "OnCalendar=weekly\nPersistent=true\nRandomizedDelaySec=1h\n"}[schedule]
    timer = (f"[Unit]\nDescription=Check for a new version of Inkline ({SCHEDULES[schedule].lower()})\n\n"
             f"[Timer]\n{when}\n[Install]\nWantedBy=timers.target\n")
    return {f"{UNIT}.service": service, f"{UNIT}.timer": timer}


def unit_dir(env=None):
    env = os.environ if env is None else env
    base = env.get("XDG_CONFIG_HOME") or os.path.join(env.get("HOME") or os.path.expanduser("~"), ".config")
    return os.path.join(base, "systemd", "user")


def _cmd_quote(arg):
    return f'"{arg}"'


# cmd.exe in a console host that opens no window: a console program started by Task Scheduler or the Run key would
# otherwise flash a black window. (Windows Script Host's hidden Run would do too, but VBScript is on its way out of
# Windows; conhost.exe is part of every Windows 10 since 1809 and every Windows 11.)
HEADLESS = "conhost --headless"   # (the short name, found in System32: a Run value has only 260 characters)


def windows_command(cmd, gone):
    """cmd.exe's arguments that start Inkline (with --check-updates) if its program is still there, else run gone
    (what removes the task). `start` leaves cmd at once; it runs in a windowless console host (task_xml)."""
    run = " ".join(_cmd_quote(a) for a in cmd[1:]) + (" " if len(cmd) > 1 else "") + "--check-updates"
    return f'/d /c if exist {_cmd_quote(cmd[0])} (start "" {_cmd_quote(cmd[0])} {run}) else ({gone})'


TASK_GONE = f'schtasks /Delete /TN "{TASK}" /F'
RUN_GONE = f'reg delete HKCU\\{RUN_KEY} /v "{RUN_VALUE}" /f'
RUN_MAX = 260   # characters: Windows ignores a longer Run value


def run_value(cmd):
    """The Run key's value for "At login": through cmd.exe in a console host with no window (HEADLESS: nothing
    flashes at login), removing itself once Inkline is gone (the program's path named once, as %p, to keep under
    RUN_MAX); Inkline itself where even that is longer (a very long folder: a windowed program, no console either)."""
    rest = " ".join(_cmd_quote(a) for a in cmd[1:]) + (" " if len(cmd) > 1 else "") + "--check-updates"
    value = (f'{HEADLESS} cmd /d /c for %p in ({_cmd_quote(cmd[0])}) do if exist %p (start "" %p {rest}) '
             f'else {RUN_GONE}')
    return value if len(value) <= RUN_MAX else " ".join(_cmd_quote(a) for a in cmd + ["--check-updates"])


def task_xml(schedule, cmd, start="2026-01-01T12:00:00"):
    """A Task Scheduler task for the user: every day or week at noon, run late if the computer was off; through
    cmd.exe, which deletes the task once Inkline is gone, in a console host with no window (HEADLESS)."""
    trigger = ("<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>" if schedule == "daily" else
               "<ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek><Monday /></DaysOfWeek></ScheduleByWeek>")
    args = "--headless cmd.exe " + windows_command(cmd, TASK_GONE)   # (Command is conhost.exe, by its full path)
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Checks for a new version of Inkline</Description></RegistrationInfo>
  <Triggers><CalendarTrigger><StartBoundary>{start}</StartBoundary><Enabled>true</Enabled>{trigger}</CalendarTrigger></Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <StartWhenAvailable>true</StartWhenAvailable>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
  </Settings>
  <Actions Context="Author"><Exec><Command>%SystemRoot%\\System32\\conhost.exe</Command><Arguments>{esc(args)}</Arguments></Exec></Actions>
</Task>
"""


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def _run(cmd, runner):
    try:
        p = runner(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)
    return "" if p.returncode == 0 else (p.stderr or p.stdout or f"exit {p.returncode}").strip()


def apply(schedule, kind=None, env=None, runner=subprocess.run, platform=None, registry=None):
    """Set up (or remove, for "start" or None: checks only when Inkline starts, or none) the check while Inkline
    isn't running. Returns what went wrong, or ""."""
    env = os.environ if env is None else env
    platform = platform or sys.platform
    kind = kind or updater.install_kind(env=env)
    want = schedule if schedule in BACKGROUND and supported(kind, platform) else None
    if platform == "win32":
        return _apply_windows(want, kind, env, runner, registry)
    if platform == "darwin":
        return _apply_macos(want, kind, env, runner)
    if not platform.startswith("linux"):
        return ""
    folder = unit_dir(env)
    if want is None:
        if os.path.exists(os.path.join(folder, f"{UNIT}.timer")):
            _run(["systemctl", "--user", "disable", "--now", f"{UNIT}.timer"], runner)
        for name in (f"{UNIT}.timer", f"{UNIT}.service"):
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                pass
        _run(["systemctl", "--user", "daemon-reload"], runner)
        return ""
    units = systemd_units(want, command(kind, env), folder)
    if all(_read(os.path.join(folder, n)) == text for n, text in units.items()) and \
            not _run(["systemctl", "--user", "is-enabled", "--quiet", f"{UNIT}.timer"], runner):
        return ""   # already so (Inkline sets it again at each start, in case it has moved)
    try:
        os.makedirs(folder, exist_ok=True)
        for name, text in units.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(text)
    except OSError as e:
        return str(e)
    return _run(["systemctl", "--user", "daemon-reload"], runner) or \
        _run(["systemctl", "--user", "enable", f"{UNIT}.timer"], runner) or \
        _run(["systemctl", "--user", "restart", f"{UNIT}.timer"], runner)


def _apply_windows(want, kind, env, runner, registry):
    import tempfile
    cmd = command(kind, env)
    reg = registry or _winreg_run_key
    err = ""
    if want == "login":
        err = reg(run_value(cmd))
    else:
        reg(None)
    if want in ("daily", "weekly"):
        path = os.path.join(tempfile.mkdtemp(prefix="inkline-task-"), "task.xml")
        with open(path, "w", encoding="utf-16") as f:
            f.write(task_xml(want, cmd))
        err = err or _run(["schtasks", "/Create", "/TN", TASK, "/XML", path, "/F"], runner)
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)
    else:
        _run(["schtasks", "/Delete", "/TN", TASK, "/F"], runner)   # none there is fine
    return err


# --- macOS: a launchd agent of the user's own ---------------------------------------------------------------------
AGENT = "io.github.gshoe2006.Inkline.update"


def agent_path(env=None):
    env = os.environ if env is None else env
    return os.path.join(env.get("HOME") or os.path.expanduser("~"), "Library", "LaunchAgents", f"{AGENT}.plist")


# the agent's shell: start Inkline if it's still there, else delete the plist ($1) and unload the agent
GONE_MAC = ('p=$1; shift; if [ -x "$1" ]; then exec "$@" --check-updates; fi; rm -f "$p"; '
            f'exec launchctl bootout "gui/$(id -u)/{AGENT}"')


def launchd_plist(schedule, cmd, path=None):
    """The agent (its file at path, agent_path()): at login (RunAtLoad), or every day or week at noon (launchd runs a
    missed one on waking)."""
    import plistlib
    args = ["/bin/sh", "-c", GONE_MAC, "inkline-update", path or agent_path()] + list(cmd)
    job = {"Label": AGENT, "ProgramArguments": args, "ProcessType": "Background"}
    if schedule == "login":
        job["RunAtLoad"] = True
    elif schedule == "daily":
        job["StartCalendarInterval"] = {"Hour": 12, "Minute": 0}
    else:
        job["StartCalendarInterval"] = {"Weekday": 1, "Hour": 12, "Minute": 0}
    return plistlib.dumps(job)


def _apply_macos(want, kind, env, runner):
    path = agent_path(env)
    domain = f"gui/{os.getuid()}" if hasattr(os, "getuid") else "gui/501"
    if os.path.exists(path):   # the old one out first (bootout of none is fine)
        _run(["launchctl", "bootout", domain, path], runner)
    if want is None:
        try:
            os.remove(path)
        except OSError:
            pass
        return ""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(launchd_plist(want, command(kind, env), path))
    except OSError as e:
        return str(e)
    return _run(["launchctl", "bootstrap", domain, path], runner)


def _winreg_run_key(value):
    """Set (or with None, remove) Inkline's value under the user's Run key; returns what went wrong, or ""."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if value is None:
                try:
                    winreg.DeleteValue(key, RUN_VALUE)
                except FileNotFoundError:
                    pass
            else:
                winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, value)
    except OSError as e:
        return str(e)
    return ""
