"""Verify registration is idempotent and cannot change the selected theme."""
from pathlib import Path
import os
import subprocess
import tempfile

script=Path(__file__).resolve().parents[1]/'root/etc/uci-defaults/30_luci-theme-sakura'
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    fake=root/'uci'
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$UCI_LOG"\nexit "${UCI_EXIT:-0}"\n')
    fake.chmod(0o755)
    env={**os.environ,'PATH':f'{d}:{os.environ["PATH"]}','UCI_LOG':str(root/'calls')}
    for _ in range(2):
        subprocess.run(['sh',str(script)],env=env,check=True)
    calls=(root/'calls').read_text().splitlines()
    assert calls == ['-q set luci.themes.Sakura=/luci-static/sakura','commit luci']*2, calls
    assert subprocess.run(['sh',str(script)],env={**env,'UCI_EXIT':'1'}).returncode == 1
print('PASS: registration only, repeatable calls, UCI failure propagated')
