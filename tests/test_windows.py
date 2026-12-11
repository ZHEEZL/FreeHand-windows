"""Offline tests for native Windows support across runtime, CLI, ACP, terminals, and packaging."""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from freehand import acp, cli, control, session, terminals, workbench
from freehand.runtime import agent, auth, shellenv

ROOT = Path(__file__).resolve().parents[1]


def test_windows_core_env_vars_preserved():
    env = {
        "PATH": r"C:\Windows\System32",
        "SYSTEMROOT": r"C:\Windows",
        "COMSPEC": r"C:\Windows\System32\cmd.exe",
        "USERPROFILE": r"C:\Users\dev",
        "APPDATA": r"C:\Users\dev\AppData\Roaming",
        "LOCALAPPDATA": r"C:\Users\dev\AppData\Local",
        "PATHEXT": ".COM;.EXE;.BAT;.CMD",
        "SECRET_TOKEN": "should-not-pass",
    }
    filtered = shellenv.filter_env(env, {"inherit": "core"})
    for key in ("PATH", "SYSTEMROOT", "COMSPEC", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PATHEXT"):
        assert filtered[key] == env[key]
    assert "SECRET_TOKEN" not in filtered


def test_find_shell_windows_prefers_powershell_and_supports_modes(monkeypatch, tmp_path):
    monkeypatch.setattr(agent, "_is_windows", lambda: True)
    monkeypatch.delenv("FREEHAND_SHELL", raising=False)
    git_bash = tmp_path / "Git" / "bin" / "bash.exe"
    git_bash.parent.mkdir(parents=True)
    git_bash.write_text("", encoding="utf-8")

    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    monkeypatch.setenv("ProgramFiles(x86)", str(tmp_path / "x86"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("COMSPEC", r"C:\Windows\System32\cmd.exe")

    def fake_which(name: str) -> str | None:
        return {
            "pwsh": r"C:\Program Files\PowerShell\7\pwsh.exe",
            "powershell": r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            "bash": r"C:\Windows\System32\bash.exe",
        }.get(name)

    monkeypatch.setattr(agent.shutil, "which", fake_which)

    # Default auto: PowerShell 7 (pwsh) first.
    shell, args = agent._find_shell()
    assert shell.endswith("pwsh.exe")
    assert args == ["-NoProfile", "-Command"]

    # Explicit overrides: powershell, cmd, bash (skipping System32 WSL stub).
    assert agent._find_shell("powershell")[0].endswith("powershell.exe")
    assert agent._find_shell("cmd") == (r"C:\Windows\System32\cmd.exe", ["/d", "/c"])
    assert agent._find_shell("bash") == (str(git_bash), ["-lc"])

    # Env override FREEHAND_SHELL works when preferred is omitted.
    monkeypatch.setenv("FREEHAND_SHELL", "cmd")
    assert agent._find_shell() == (r"C:\Windows\System32\cmd.exe", ["/d", "/c"])
    monkeypatch.delenv("FREEHAND_SHELL")

    # Fallback chain without pwsh: powershell -> cmd -> Git Bash.
    monkeypatch.setattr(agent.shutil, "which", lambda n: fake_which(n) if n != "pwsh" else None)
    assert agent._find_shell()[0].endswith("powershell.exe")

    monkeypatch.setattr(agent.shutil, "which", lambda n: None)
    assert agent._find_shell() == (r"C:\Windows\System32\cmd.exe", ["/d", "/c"])

    monkeypatch.delenv("COMSPEC")
    assert agent._find_shell() == (str(git_bash), ["-lc"])


def test_kill_process_tree_windows_uses_taskkill(monkeypatch):
    calls: list[list[str]] = []
    monkeypatch.setattr(agent, "_is_windows", lambda: True)
    monkeypatch.setattr(
        agent.subprocess,
        "run",
        lambda cmd, **kwargs: calls.append(cmd) or SimpleNamespace(returncode=0),
    )
    agent._kill_process_tree(SimpleNamespace(pid=4321))
    assert calls == [["taskkill", "/F", "/T", "/PID", "4321"]]


def test_msvcrt_locking_fallbacks(monkeypatch, tmp_path):
    calls: list[tuple[int, int]] = []

    class FakeMsvcrt:
        LK_LOCK = 1
        LK_NBLCK = 2
        LK_UNLCK = 3

        @staticmethod
        def locking(fd: int, mode: int, nbytes: int) -> None:
            calls.append((mode, nbytes))

    # auth.Store._locked
    monkeypatch.setattr(auth, "fcntl", None)
    monkeypatch.setattr(auth, "msvcrt", FakeMsvcrt)
    store = auth.Store(tmp_path / "auth.json")
    with store._locked():
        store.save({"active": None, "accounts": {}})
    assert (FakeMsvcrt.LK_LOCK, 1) in calls
    assert (FakeMsvcrt.LK_UNLCK, 1) in calls

    # session._settings_lock and session.trash
    calls.clear()
    monkeypatch.setattr(session, "fcntl", None)
    monkeypatch.setattr(session, "msvcrt", FakeMsvcrt)
    monkeypatch.setenv("FREEHAND_HOME", str(tmp_path))
    with session._settings_lock():
        pass
    assert (FakeMsvcrt.LK_LOCK, 1) in calls

    sdir = tmp_path / "sess1"
    sdir.mkdir()
    trashed = session.trash(sdir)
    assert trashed.exists()
    assert not sdir.exists()

    # workbench.locked and control.locked_elsewhere
    sdir2 = tmp_path / "sess2"
    (sdir2 / ".state").mkdir(parents=True)
    (sdir2 / ".state" / "session.lock").write_text("0", encoding="utf-8")
    monkeypatch.setitem(sys.modules, "msvcrt", FakeMsvcrt)
    assert workbench.locked(sdir2) is False

    fake_agent = SimpleNamespace(state_dir=sdir2 / ".state")
    ctrl = control.Controller.__new__(control.Controller)
    ctrl.agent = fake_agent
    ctrl.busy = False
    monkeypatch.setattr(control, "fcntl", None)
    assert ctrl.locked_elsewhere() is False


def test_cli_does_not_block_win32(monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "win32")
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    assert "freehand" in capsys.readouterr().out.lower()


def test_acp_stdio_windows_avoids_select_and_set_blocking(monkeypatch):
    monkeypatch.setattr(acp, "_is_windows", lambda: True)
    monkeypatch.setattr(acp.os, "set_blocking",
                        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("set_blocking")), raising=False)
    monkeypatch.setattr(acp.select, "select", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("select")))

    written = bytearray()
    monkeypatch.setattr(acp.sys, "stdout", SimpleNamespace(fileno=lambda: 99))
    monkeypatch.setattr(acp.os, "write", lambda fd, data: written.extend(data) or len(data))

    wire = acp.Stdio()
    wire.send({"jsonrpc": "2.0", "id": 1, "result": "ok"})
    wire.done.set()
    wire.thread.join(5)
    assert json.loads(written.decode().strip())["result"] == "ok"


def test_acp_stdio_windows_releases_sender_on_stall(monkeypatch):
    import os
    import threading
    monkeypatch.setattr(acp, "_is_windows", lambda: True)
    read_end, write_end = os.pipe()
    monkeypatch.setattr(acp.sys, "stdout", os.fdopen(write_end, "w"))
    monkeypatch.setattr(acp.Stdio, "STALL_S", .2)
    wire = acp.Stdio()
    sender = threading.Thread(target=lambda: [wire.send({"n": n, "text": "x" * 1000}) for n in range(1000)],
                              daemon=True)
    try:
        sender.start()
        sender.join(3)
        assert not sender.is_alive() and wire.stopped.is_set()
    finally:
        wire.done.set()
        wire.thread.join(2)
        os.close(read_end)
        acp.sys.stdout.close()


def test_acp_mcp_broker_tcp_fallback_without_af_unix(monkeypatch, tmp_path):
    from freehand import acp_mcp, mcp
    from test_acp_mcp import http_server

    monkeypatch.delattr(acp_mcp.socket, "AF_UNIX", raising=False)
    with http_server("win-tcp") as (spec, _, _, _):
        broker = acp_mcp.Broker(tmp_path, acp_mcp.validate([spec], tmp_path))
        try:
            assert broker.path.is_file()
            endpoint = json.loads(broker.path.read_text(encoding="utf-8"))
            assert isinstance(endpoint["port"], int) and endpoint["token"]
            client = mcp.open_client("host", acp_mcp.servers(session.load_settings(), tmp_path)["host"], 5)
            assert mcp.result_text(client.call("echo", {})) == "win-tcp"
            # Wrong token must be rejected silently by the broker.
            bad_path = tmp_path / "bad.sock"
            bad_path.write_text(json.dumps({"port": endpoint["port"], "token": "wrong"}), encoding="utf-8")
            with pytest.raises(mcp.McpError):
                mcp._sock_call(bad_path, {"name": "host", "method": "tools"}, 2)
        finally:
            broker.close()


def test_windows_terminal_pipe_fallback(monkeypatch, tmp_path):
    import threading
    monkeypatch.setattr(terminals, "_is_windows", lambda: True)
    killed: list[int] = []
    done = threading.Event()

    class FakeStdout:
        def __init__(self) -> None:
            self._sent = False

        def read1(self, n: int) -> bytes:
            if not self._sent:
                self._sent = True
                return b"hello\r\n"
            done.wait(2)
            return b""

    class FakeProc:
        pid = 9876
        stdin = io.BytesIO()
        stdout = FakeStdout()

        def __init__(self) -> None:
            self.rc: int | None = None

        def poll(self):
            return self.rc

        def wait(self, timeout=None):
            self.rc = 0
            return 0

    proc = FakeProc()

    monkeypatch.setattr(terminals.subprocess, "Popen", lambda *a, **kw: proc)
    monkeypatch.setattr(agent, "_find_shell", lambda preferred=None: ("cmd.exe", ["/d", "/c"]))
    monkeypatch.setattr(agent, "_kill_process_tree", lambda p: (killed.append(p.pid), done.set()))

    term = terminals.Terminal(tmp_path, "owner1")
    term.write("echo hi\r\n")
    assert b"echo hi\r\n" in proc.stdin.getvalue()
    term.resize(40, 120)
    term.close()
    assert killed == [9876]


def test_windows_packaging_files_exist():
    ps1 = (ROOT / "install.ps1").read_text(encoding="utf-8")
    assert "freehand-ai" in ps1
    assert "uv tool install" in ps1
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "Operating System :: Microsoft :: Windows" in pyproject
    assert (ROOT / "desktop" / "scripts" / "bundle-cli.js").is_file()


def test_win_subprocess_kwargs_and_hidden_git_calls(monkeypatch, tmp_path):
    import subprocess
    from types import SimpleNamespace
    from freehand import inputs, server, snapshots, workbench

    no_win = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    new_pg = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)

    monkeypatch.setattr(agent, "_is_windows", lambda: False)
    assert agent.win_subprocess_kwargs() == {}

    monkeypatch.setattr(agent, "_is_windows", lambda: True)
    assert agent.win_subprocess_kwargs() == {"creationflags": no_win}
    assert agent.win_subprocess_kwargs(new_pg) == {"creationflags": no_win | new_pg}

    seen: list[tuple[str, int]] = []

    def fake_run(cmd, **kw):
        seen.append((str(cmd[0]) if isinstance(cmd, list) else str(cmd), int(kw.get("creationflags", 0))))
        return SimpleNamespace(returncode=0, stdout=str(tmp_path) + "\n", stderr="")

    monkeypatch.setattr(session.subprocess, "run", fake_run)
    monkeypatch.setattr(snapshots.subprocess, "run", fake_run)
    monkeypatch.setattr(workbench.subprocess, "run", fake_run)
    monkeypatch.setattr(inputs.subprocess, "run", fake_run)
    monkeypatch.setattr(server.subprocess, "run", fake_run)

    session.git_root(tmp_path)
    snapshots.Snapshots(tmp_path, tmp_path / "sess")._git("status")
    workbench.run(tmp_path, ["git", "status"])
    inputs.FileIndex(tmp_path)._scan()
    server.Hub(tmp_path).files(tmp_path, "")

    assert len(seen) == 5
    assert all(flags & no_win for _, flags in seen)
    assert session.SERVICES["gemini"]["model"] == "gemini-2.5-flash"
    assert session.SERVICES["google"]["model"] == "gemini-2.5-flash"


def test_powershell_argv_tool_specs_and_settings(monkeypatch):
    import base64

    argv = agent._build_shell_argv(r"C:\Program Files\PowerShell\7\pwsh.exe", ["-NoProfile", "-Command"],
                                   "Write-Output 'привет'")
    assert argv[:4] == [r"C:\Program Files\PowerShell\7\pwsh.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand"]
    decoded = base64.b64decode(argv[4]).decode("utf-16-le")
    assert "$OutputEncoding = [System.Text.UTF8Encoding]::new($false)" in decoded
    assert "Write-Output 'привет'" in decoded
    assert "$LASTEXITCODE" in decoded

    assert agent._build_shell_argv(r"C:\Windows\System32\cmd.exe", ["/d", "/c"], "dir") == [
        r"C:\Windows\System32\cmd.exe", "/d", "/c", "dir",
    ]

    monkeypatch.setattr(agent, "_is_windows", lambda: True)
    monkeypatch.setattr(agent.shutil, "which", lambda n: {
        "pwsh": r"C:\Program Files\PowerShell\7\pwsh.exe",
        "powershell": r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
        "bash": r"C:\Program Files\Git\bin\bash.exe",
    }.get(n))
    monkeypatch.setenv("COMSPEC", r"C:\Windows\System32\cmd.exe")

    ps_desc = agent.tool_specs("dev")[0]["description"]
    assert "PowerShell 7 (pwsh)" in ps_desc and "Start-Process" in ps_desc and "bash -lc" not in ps_desc

    winps_desc = agent.tool_specs("dev", "powershell")[0]["description"]
    assert "Windows PowerShell (powershell.exe)" in winps_desc

    cmd_desc = agent.tool_specs("dev", "cmd")[0]["description"]
    assert "cmd.exe /d /c" in cmd_desc

    bash_desc = agent.tool_specs("dev", "bash")[0]["description"]
    assert "bash -lc" in bash_desc and "nohup" in bash_desc

    for valid in ("auto", "powershell", "pwsh", "cmd", "bash"):
        workbench.validate_advanced({"shell": valid})
    with pytest.raises(workbench.WorkbenchError):
        workbench.validate_advanced({"shell": "fish"})


def test_windows_environment_and_own_command_for_powershell(monkeypatch, tmp_path):
    monkeypatch.setattr(session.os, "name", "nt")
    monkeypatch.setattr(agent, "_is_windows", lambda: True)
    monkeypatch.setenv("SHELL", "/usr/bin/bash")
    monkeypatch.setattr(session, "_find_shell",
                        lambda preferred=None: (r"C:\Program Files\PowerShell\7\pwsh.exe", ["-NoProfile", "-Command"]))
    monkeypatch.setattr(session, "git_root", lambda cwd: None)
    monkeypatch.setattr(session, "load_settings", lambda: {})

    env_text = session.environment(tmp_path)
    assert "shell: pwsh.exe (commands run in PowerShell 7 (pwsh))" in env_text
    assert "/usr/bin/bash" not in env_text

    import shutil as _shutil
    monkeypatch.setattr(_shutil, "which", lambda n: None)
    monkeypatch.setattr(sys, "executable", r"C:\Program Files\Freehand\freehand.exe")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert session.own_command() == r"& 'C:\Program Files\Freehand\freehand.exe'"


@pytest.mark.skipif(sys.platform != "win32", reason="Real PowerShell execution runs on Windows")
def test_real_windows_powershell_tool_bash_utf8_and_exit_codes(tmp_path):
    from fakes import make_session

    h = make_session(tmp_path, "http://127.0.0.1:1", shell="auto")
    ag = agent.Agent(h)
    ag.load_config()
    ag.load_prompt()

    out = ag.tool_bash({"command": "Write-Output \"привет:$env:FREEHAND_SESSION\""}, 1)
    assert f"привет:{h}" in out
    assert "[exit 0" in out

    out_rc = ag.tool_bash({"command": "exit 7"}, 2)
    assert "[exit 7" in out_rc

    out_err = ag.tool_bash({"command": "Get-Item 'Z:\\definitely_nonexistent_freehand_path_12345'"}, 3)
    assert "[exit 1" in out_err


def test_snapshots_skip_binaries_and_disable_on_large_workspace(monkeypatch, tmp_path):
    from freehand import snapshots

    work = tmp_path / "game"
    work.mkdir()
    (work / "readme.txt").write_text("hi\n", encoding="utf-8")
    (work / "launcher.exe").write_bytes(b"MZ" + b"\x00" * 512)
    (work / "engine.dll").write_bytes(b"MZ" + b"\x00" * 512)
    sdir = tmp_path / "sess"
    sdir.mkdir()

    snaps = snapshots.Snapshots(sdir, work)
    assert snaps.checkpoint("initial") is not None
    tracked = snaps._git("ls-files").splitlines()
    assert "readme.txt" in tracked
    assert "launcher.exe" not in tracked and "engine.dll" not in tracked

    # Exceeding MAX_SNAPSHOT_BYTES disables undo immediately without committing or leaving uncommitted objects.
    big_work = tmp_path / "heavy"
    big_work.mkdir()
    for i in range(5):
        (big_work / f"asset_{i}.dat").write_bytes(b"x" * 200)
    big_sdir = tmp_path / "sess_big"
    big_sdir.mkdir()
    monkeypatch.setattr(snapshots, "MAX_SNAPSHOT_BYTES", 500)

    big_snaps = snapshots.Snapshots(big_sdir, big_work)
    assert big_snaps.checkpoint("too big") is None
    assert big_snaps._permanent_disabled is True
    assert big_snaps.disabled and "undo is off for this session" in big_snaps.disabled
    loose = [p for p in (big_snaps.git_dir / "objects").iterdir() if p.name != "info"]
    assert loose == []
    # Subsequent checkpoint returns None immediately without spawning git.
    assert big_snaps.checkpoint("second") is None


