"""shoot.mjs and tells.mjs leave nothing in the temp folder. Two things used to stay there on Windows, a few
MB at a time and thousands of times on a computer that designs a lot: the browser's own folder, because its
helper programs use it a while longer (19 s on a busy laptop) and Windows can't delete a folder in use, and what
the browser downloads for itself, which it puts straight in Temp."""
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

SCRIPTS = ("shoot.mjs", "tells.mjs")


def wait_for(what, seconds=90):
    """Waits until what() gives something, and returns it (None when it never does)."""
    until = time.time() + seconds
    while time.time() < until:
        found = what()
        if found:
            return found
        time.sleep(0.05)
    return None


def run(ctx):
    if not ctx.can_render:
        ctx.skip("nothing left in the temp folder (shoot.mjs, tells.mjs)", "needs Node 22+ and Chrome or Chromium")
        return
    page = ctx.out / "leftovers.html"
    page.write_text("<!doctype html><title>Left</title><body style='background:#c33'><h1>Left</h1>", encoding="utf-8")

    def left_by(script):
        temp = pathlib.Path(tempfile.mkdtemp())
        args = [page, "left-shots", "--sizes=400x300", "--wait=0"] if script == "shoot.mjs" else [page]
        p = subprocess.Popen([ctx.node, str(ctx.sd / "scripts" / script), *map(str, args)], cwd=ctx.out,
                             env={**os.environ, "TEMP": str(temp), "TMP": str(temp), "TMPDIR": str(temp)},
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        # A program that works inside the browser's folder, as its helpers do: Windows won't delete that part.
        ready = wait_for(lambda: next(temp.glob("dx-*/DevToolsActivePort"), None) or p.poll() is not None)
        holder = None
        if ready and ready is not True:
            busy = ready.parent / "zz-busy"
            busy.mkdir()
            holder = subprocess.Popen([ctx.node, "-e", "setTimeout(() => {}, 120000)"], cwd=busy)
            # The first try to delete takes the rest away and stops at the part in use. Let go 12 s later.
            wait_for(lambda: not ready.exists() or p.poll() is not None)
            time.sleep(12)
            holder.kill()
            holder.wait()
        said = p.communicate(timeout=90)[0]
        # Off Windows the browser keeps its own temporary files in /tmp, which the system empties.
        left = sorted(f.name for f in temp.iterdir() if os.name == "nt" or f.name.startswith("dx-"))
        shutil.rmtree(temp, ignore_errors=True)
        return holder is not None and p.returncode == 0 and not left, f"left in the temp folder: {left}\n{said}"

    with ThreadPoolExecutor() as pool:
        for script, (ok, detail) in zip(SCRIPTS, pool.map(left_by, SCRIPTS)):
            ctx.step(f"{script} leaves nothing in the temp folder, also when a program still used it as the browser closed", ok, detail)
