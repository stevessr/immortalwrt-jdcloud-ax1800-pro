#!/usr/bin/env python3
"""Exercise the hotplug guard without changing network or restarting services."""
import os
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).resolve().parents[2] / 'package/custom/ax1800-pro-defaults/files/95-ttyd-rebind'
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    init = d / 'ttyd'
    init.write_text('#!/bin/sh\n[ "$1" = enabled ] && exit "${SERVICE_DISABLED:-0}"\necho "$*" >> "$CALLS"\n')
    init.chmod(0o755)
    funcs = d / 'functions.sh'
    funcs.write_text('''config_load() { :; }
config_foreach() { "$1" test; }
config_get() { eval "$1=\\\"$BINDING\\\""; }
config_get_bool() { eval "$1=\\\"${INSTANCE_ENABLED:-1}\\\""; }
''')
    script = d / 'hook'
    script.write_text(source.read_text().replace('/etc/init.d/ttyd', str(init)).replace('/lib/functions.sh', str(funcs)))
    cases = [
        ({'ACTION':'ifup','INTERFACE':'lan','DEVICE':'br-lan','BINDING':'@lan'}, True),
        ({'ACTION':'ifup','INTERFACE':'wan','DEVICE':'wan','BINDING':'@lan'}, False),
        ({'ACTION':'ifdown','INTERFACE':'lan','BINDING':'@lan'}, False),
        ({'ACTION':'ifupdate','INTERFACE':'lan','BINDING':'@lan','IFUPDATE_ADDRESSES':'1'}, True),
        ({'ACTION':'ifupdate','INTERFACE':'lan','BINDING':'@lan','IFUPDATE_ADDRESSES':'0'}, False),
        ({'ACTION':'ifup','INTERFACE':'lan','DEVICE':'br-lan','BINDING':'br-lan'}, True),
        ({'ACTION':'ifup','INTERFACE':'lan','BINDING':'@lan','SERVICE_DISABLED':'1'}, False),
        ({'ACTION':'ifup','INTERFACE':'lan','BINDING':'@lan','INSTANCE_ENABLED':'0'}, False),
        ({'ACTION':'ifup','INTERFACE':'lan','BINDING':''}, False),
    ]
    for env, restart in cases:
        calls = d/'calls'
        calls.unlink(missing_ok=True)
        subprocess.run(['sh', str(script)], env={**os.environ, 'CALLS':str(calls), **env}, check=True)
        assert calls.exists() == restart, env
        if restart: assert calls.read_text() == 'restart\n'
print('PASS: 9 ttyd interface event / disabled-service guard cases')
