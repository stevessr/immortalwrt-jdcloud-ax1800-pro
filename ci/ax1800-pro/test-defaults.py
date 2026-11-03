#!/usr/bin/env python3
"""Execute first-boot defaults in a temporary, stubbed filesystem; pin the daeuniverse feed files."""
import hashlib
import json
from pathlib import Path
import os
import subprocess
import tempfile

source = Path('package/custom/ax1800-pro-defaults/files/99-zz-ax1800-pro').read_text()
for legacy_sae_file in (False, True):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for d in ('etc/config', 'etc/sakura', 'etc/init.d', 'usr/bin', 'lib', 'bin'):
            (root / d).mkdir(parents=True, exist_ok=True)
        (root / 'etc/config/wireless').touch()
        (root / 'etc/passwd').write_text('root:x:0:0:root:/root:/bin/ash\n')
        (root / 'usr/bin/fish').touch(mode=0o755)
        (root / 'lib/functions.sh').write_text('''
board_name() { echo jdcloud,re-ss-01; }
config_load() { :; }
config_get() { eval "$1=ap"; }
config_foreach() {
    case "$2" in
        wifi-iface) "$1" default_radio0; "$1" default_radio1;;
        wifi-device) "$1" radio0; "$1" radio1;;
    esac
}
''')
        (root / 'bin/uci').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$UCI_LOG"\n')
        (root / 'bin/uci').chmod(0o755)
        for service in ('openclash', 'passwall2', 'daed', 'mentohust',
                        'zerotier', 'cloudflared', 'kcpufreq', 'sqm', 'nikki-rs'):
            init = root / 'etc/init.d' / service
            init.write_text('#!/bin/sh\nprintf "%s %s\\n" "${0##*/}" "$*" >> "$INIT_LOG"\n')
            init.chmod(0o755)
        if legacy_sae_file:
            (root / 'etc/sakura/sae-password').write_text('legacy-password\n')
        # Rewrite absolute paths solely in the test copy; never touch host /etc.
        test = source.replace('/lib/functions.sh', str(root / 'lib/functions.sh'))
        test = test.replace('/etc/', str(root / 'etc') + '/')
        test = test.replace('/usr/bin/fish', str(root / 'usr/bin/fish'))
        script = root / 'test.sh'
        script.write_text(test)
        env = dict(os.environ, PATH=str(root / 'bin') + ':' + os.environ['PATH'],
                   UCI_LOG=str(root / 'uci.log'), INIT_LOG=str(root / 'init.log'))
        subprocess.run(['sh', str(script)], env=env, check=True)
        log = (root / 'uci.log').read_text()
        init_log = (root / 'init.log').read_text().splitlines()
        for service in ('openclash', 'passwall2', 'daed', 'mentohust',
                        'zerotier', 'cloudflared', 'nikki-rs'):
            assert f'{service} enable' in init_log
            assert f'{service} disable' not in init_log
        for service in ('kcpufreq', 'sqm'):
            assert f'{service} disable' in init_log
            assert f'{service} enable' not in init_log
        assert all(line.split()[1] not in {'start', 'restart'} for line in init_log)
        for default in (
            'openclash.config.enable=0',
            'nikki-rs.config.enabled=0',
            'nikki-rs.config.boot_start=0',
            'passwall2.@global[0].enabled=0',
            'daed.config.enabled=0',
            'mentohust.config.enable=0',
            'zerotier.global.enabled=0',
            'cloudflared.config.enabled=0',
        ):
            assert default in log
        for iface in ('default_radio0', 'default_radio1'):
            assert f'wireless.{iface}.ssid=sakura' in log
            assert f'wireless.{iface}.encryption=none' in log
            assert f'wireless.{iface}.wps_pushbutton=0' in log
            assert f'wireless.{iface}.disabled=0' in log
            for old_option in ('key', 'sae_password_file', 'sae_pwe', 'ieee80211w', 'wpa_psk_file'):
                assert f'delete wireless.{iface}.{old_option}' in log
        for radio in ('radio0', 'radio1'):
            assert f'wireless.{radio}.disabled=0' in log
        assert 'encryption=sae' not in log
        assert 'sae_password_file=' not in log
        assert 'disabled=1' not in log
        assert str(root / 'usr/bin/fish') in (root / 'etc/passwd').read_text()
        if legacy_sae_file:
            assert (root / 'etc/sakura/sae-password').read_text() == 'legacy-password\n'

# The daeuniverse feed and its signing key ship in the image; both are pinned
# here so a silent vendor change cannot slip into an image unnoticed.
defaults_files = Path('package/custom/ax1800-pro-defaults/files')
feed = (defaults_files / 'daeuniverse.list').read_text()
assert ('@daeuniverse https://openwrt.daeuniverse.org/25.12/packages/'
        'aarch64_cortex-a53/packages.adb') in feed
key = (defaults_files / 'daeuniverse.pem').read_bytes()
assert key.startswith(b'-----BEGIN PUBLIC KEY-----\n')
assert hashlib.sha256(key).hexdigest() == \
    '5aae30568b7e08f86ea3e72a19fa281d835ba4eff8ab38849abcd2b0884c6cd5'
print('PASS: open AP defaults on both radios, legacy SAE file ignored; fish login; daeuniverse feed pinned')
