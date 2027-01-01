"""Standalone SEO export job — call from scheduler, cron, or Windows Task Scheduler."""
import subprocess
import sys
import os
import datetime

def run():
    """Run the SEO export script and log results."""
    script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "export_seo.py")

    if not os.path.exists(script):
        print(f"Error: {script} not found")
        return 1

    r = subprocess.run([sys.executable, script], capture_output=True, text=True)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")

    print(f"[seo_export] {stamp} rc={r.returncode}")
    if r.stdout:
        print(r.stdout.rstrip())
    if r.stderr:
        print(r.stderr.rstrip())

    return r.returncode

if __name__ == "__main__":
    sys.exit(run())
