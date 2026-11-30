#!/usr/bin/env python3
"""Fail closed if Kconfig silently drops requested functionality."""
from pathlib import Path
import sys
from profile_config import effective_seed

def parse(text):
    values = {}
    for line in text.splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            key, value = line.split('=', 1)
            values[key] = value
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            values[line[2:-11]] = 'n'
    return values

seed = parse(effective_seed())
actual = parse(Path('.config').read_text())
errors = []
for name, value in seed.items():
    if name == 'CONFIG_BPF_TOOLCHAIN_HOST_PATH':
        continue
    found = actual.get(name, 'n')
    if found != value:
        errors.append(f'{name}: requested {value}, got {found}')
if errors:
    sys.exit('\n'.join(errors))
print(f'PASS: {len(seed)} requested build settings retained')
