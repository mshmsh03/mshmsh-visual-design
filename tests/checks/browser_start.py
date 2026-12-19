"""Starting the browser, in shoot.mjs and tells.mjs: a slow cold start still gives a result (on GitHub's
machine a start once took longer than the 15 s both scripts waited), a browser that closes at once is
reported at once, with its exit code, instead of after the whole wait, and a launcher that hands over
to the browser and closes with exit code 0 is still waited for."""
import os
import pathlib
import stat
import subprocess
import time

LATE = 20  # seconds the launcher waits before it starts the real browser
SCRIPTS = ("shoot.mjs", "tells.mjs")

# A launcher in place of the browser: it waits LATE_S seconds, starts REAL_CHROME with the same
# arguments, then waits for it, or with HAND_OVER=1 closes at once with exit code 0.
SHELL = """#!/bin/sh
sleep "${LATE_S:-0}"
if [ "$HAND_OVER" = 1 ]; then "$REAL_CHROME" "$@" >/dev/null 2>&1 & exit 0; fi
exec "$REAL_CHROME" "$@"
"""
# On Windows it is a small program, built with the C# compiler that ships with Windows.
CSHARP = r"""
using System; using System.Diagnostics; using System.Text; using System.Threading;
class Launcher {
  static int Main(string[] args) {
    Thread.Sleep(1000 * int.Parse(Environment.GetEnvironmentVariable("LATE_S") ?? "0"));
    var line = new StringBuilder();
    foreach (var a in args) line.Append(a.IndexOf(' ') >= 0 ? "\"" + a + "\" " : a + " ");
    var info = new ProcessStartInfo(Environment.GetEnvironmentVariable("REAL_CHROME"), line.ToString());
    info.UseShellExecute = false;
    var p = Process.Start(info);
    if (Environment.GetEnvironmentVariable("HAND_OVER") == "1") return 0;
    p.WaitForExit();
    return p.ExitCode;
  }
}
"""


def find_browser():
    env = os.environ
    found = [env.get("CHROME_PATH", ""), "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
             "/usr/bin/chromium", "/usr/bin/chromium-browser",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for v in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData"):
        if env.get(v):
            found += [f"{env[v]}\\Google\\Chrome\\Application\\chrome.exe",
                      f"{env[v]}\\Microsoft\\Edge\\Application\\msedge.exe"]
    return next((p for p in found if p and pathlib.Path(p).exists()), None)


def make_launcher(out):
    """The launcher: a shell script, or on Windows a program built with csc.exe. None when it can't
    be made."""
    if os.name != "nt":
        f = out / "launcher.sh"
        f.write_text(SHELL, encoding="utf-8")
        f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return f
    windir = pathlib.Path(os.environ.get("WINDIR", r"C:\Windows"))
    csc = next((p for p in (windir / "Microsoft.NET" / fw / "v4.0.30319" / "csc.exe" for fw in ("Framework64", "Framework"))
                if p.exists()), None)
    if not csc:
        return None
    src, exe = out / "launcher.cs", out / "launcher.exe"
    src.write_text(CSHARP, encoding="utf-8")
    r = subprocess.run([str(csc), "/nologo", f"/out:{exe}", str(src)], capture_output=True, text=True)
    return exe if r.returncode == 0 and exe.exists() else None


def attempt(ctx, script, case, env):
    """Run the script once with this browser. Returns (exit code, output, seconds, whether it worked):
    shoot.mjs must write its shot, tells.mjs must check a clean piece and find nothing."""
    if script == "shoot.mjs":
        args = [ctx.out / "start.html", "start-shots", "--sizes=400x300", "--wait=0", f"--name={case}"]
    else:
        args = [ctx.root / "tests" / "fixtures" / "tells" / "poster-like.html"]
    started = time.time()
    r = subprocess.run([ctx.node, str(ctx.sd / "scripts" / script), *map(str, args)], cwd=ctx.out, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=150, env={**os.environ, **env})
    took = time.time() - started
    if script == "shoot.mjs":
        worked = r.returncode == 0 and any((ctx.out / "start-shots").glob(f"{case}-*.png"))
    else:
        worked = r.returncode == 0 and "nothing" in r.stdout.lower()
    return r.returncode, r.stdout + r.stderr, took, worked


def run(ctx):
    if not ctx.can_render:
        ctx.skip("starting the browser (shoot.mjs, tells.mjs)", "needs Node 22+ and Chrome or Chromium")
        return
    (ctx.out / "start.html").write_text("<!doctype html><title>Start</title><body style='background:#c33'><h1>Started</h1>",
                                        encoding="utf-8")
    real, launcher = find_browser(), make_launcher(ctx.out)
    for script in SCRIPTS:
        # Node in place of the browser: it refuses Chrome's options and closes at once with exit code 9.
        code, said, took, _ = attempt(ctx, script, "closes", {"CHROME_PATH": ctx.node})
        ctx.step(f"{script} reports a browser that closes at once, with its exit code, within 10 s ({took:.0f} s)",
                 code != 0 and took < 10 and "exit code 9" in said, said)
        if not (real and launcher):
            ctx.skip(f"{script} waits for a slow or handed-over browser", "no shell and no csc.exe to make the launcher")
            continue
        code, said, took, worked = attempt(ctx, script, "late", {"CHROME_PATH": str(launcher), "REAL_CHROME": real,
                                                                 "LATE_S": str(LATE)})
        ctx.step(f"{script} waits for a browser that starts {LATE} s late ({took:.0f} s)", worked and took >= LATE, said)
        code, said, took, worked = attempt(ctx, script, "handed", {"CHROME_PATH": str(launcher), "REAL_CHROME": real,
                                                                   "HAND_OVER": "1"})
        ctx.step(f"{script} waits on when a launcher hands over to the browser and closes with exit code 0 ({took:.0f} s)",
                 worked, said)
