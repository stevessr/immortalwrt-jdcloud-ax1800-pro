#!/usr/bin/env python3
"""Execute first-boot defaults in a temporary, stubbed filesystem; pin the daeuniverse feed files."""
import hashlib
import os
import shlex
import subprocess
import tempfile
from pathlib import Path

source = Path('package/custom/ax1800-pro-defaults/files/99-zz-ax1800-pro').read_text()

factory_wireless = {
    'default_radio0': {'mode': 'ap', 'ssid': 'ImmortalWrt', 'encryption': 'none', 'key': ''},
    'default_radio1': {'mode': 'ap', 'ssid': 'ImmortalWrt', 'encryption': 'none', 'key': ''},
}
preserved_sae_wireless = {
    'default_radio0': {'mode': 'ap', 'ssid': 'sakura', 'encryption': 'sae', 'key': ''},
    'default_radio1': {'mode': 'ap', 'ssid': 'sakura-2.4G', 'encryption': 'sae', 'key': ''},
}


def config_get_stub(wireless):
    lines = [
        'config_get() {',
        '\tlocal var="$1" section="$2" option="$3"',
        '\tcase "$section:$option" in',
    ]
    for iface, options in wireless.items():
        for option, value in options.items():
            lines.append(f'\t\t{iface}:{option}) eval "$var={shlex.quote(value)}" ;;')
    lines += ['\t\t*) eval "$var=\'\'" ;;', '\tesac', '}']
    return '\n'.join(lines)


def run_scenario(wireless, *, legacy_sae=False, marker=False, expect_wireless):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for d in ('etc/config', 'etc/sakura', 'etc/init.d', 'usr/bin', 'lib', 'bin'):
            (root / d).mkdir(parents=True, exist_ok=True)
        (root / 'etc/config/wireless').write_text('# stub wireless config\n')
        (root / 'etc/passwd').write_text('root:x:0:0:root:/root:/bin/ash\n')
        (root / 'usr/bin/fish').touch(mode=0o755)
        (root / 'lib/functions.sh').write_text(
            'board_name() { echo jdcloud,re-ss-01; }\n'
            'config_load() { :; }\n'
            + config_get_stub(wireless) + '\n'
            'config_foreach() {\n'
            '    case "$2" in\n'
            '        wifi-iface) "$1" default_radio0; "$1" default_radio1;;\n'
            '        wifi-device) "$1" radio0; "$1" radio1;;\n'
            '    esac\n'
            '}\n'
        )
        (root / 'bin/uci').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$UCI_LOG"\n')
        (root / 'bin/uci').chmod(0o755)
        if legacy_sae:
            (root / 'etc/sakura/sae-password').write_text('legacy-password\n')
        if marker:
            (root / 'etc/sakura/.wifi-defaults-applied').write_text('')
        for service in ('openclash', 'nikki-rs', 'passwall2', 'daed', 'mentohust',
                        'zerotier', 'cloudflared', 'kcpufreq', 'sqm'):
            init = root / 'etc/init.d' / service
            init.write_text('#!/bin/sh\necho called >> "$SERVICE_LOG"\n')
            init.chmod(0o755)
        # Rewrite absolute paths solely in the test copy; never touch host /etc.
        test = source.replace('/lib/functions.sh', str(root / 'lib/functions.sh'))
        test = test.replace('/etc/', str(root / 'etc') + '/')
        test = test.replace('/usr/bin/fish', str(root / 'usr/bin/fish'))
        script = root / 'test.sh'
        script.write_text(test)
        env = dict(os.environ, PATH=str(root / 'bin') + ':' + os.environ['PATH'],
                   UCI_LOG=str(root / 'uci.log'), SERVICE_LOG=str(root / 'service.log'))
        subprocess.run(['sh', str(script)], env=env, check=True)
        log = (root / 'uci.log').read_text()
        assert not (root / 'service.log').exists(), 'First boot must not enable/disable services'
        blocked_keys = ('openclash.config.enable', 'nikki-rs.config.enabled',
                        'nikki-rs.config.boot_start', 'passwall2.@global[0].enabled',
                        'daed.config.enabled', 'mentohust.config.enable',
                        'zerotier.global.enabled', 'cloudflared.config.enabled')
        for command in log.splitlines():
            assert not any(command.startswith('set ' + key + '=') for key in blocked_keys), command
        assert str(root / 'usr/bin/fish') in (root / 'etc/passwd').read_text()
        if legacy_sae:
            assert (root / 'etc/sakura/sae-password').read_text() == 'legacy-password\n'
        assert (root / 'etc/sakura/.wifi-defaults-applied').is_file()
        if expect_wireless:
            for iface in ('default_radio0', 'default_radio1'):
                assert f'wireless.{iface}.ssid=sakura' in log
                assert f'wireless.{iface}.encryption=none' in log
                assert f'wireless.{iface}.wps_pushbutton=0' in log
                assert f'wireless.{iface}.disabled=0' in log
                for old_option in ('key', 'sae_password_file', 'sae_pwe', 'ieee80211w', 'wpa_psk_file'):
                    assert f'delete wireless.{iface}.{old_option}' in log
            for radio in ('radio0', 'radio1'):
                assert f'wireless.{radio}.disabled=0' in log
            assert 'commit wireless' in log.splitlines()
            assert 'encryption=sae' not in log
            assert 'sae_password_file=' not in log
            assert 'disabled=1' not in log
        else:
            assert 'wireless.' not in log
            assert 'commit wireless' not in log


# Fresh images get the open sakura defaults on both radios.
run_scenario(factory_wireless, expect_wireless=True)
run_scenario(factory_wireless, legacy_sae=True, expect_wireless=True)
# A wireless configuration preserved across sysupgrade is never rewritten.
run_scenario(preserved_sae_wireless, expect_wireless=False)
# The one-shot marker prevents reinitialization on later upgrades.
run_scenario(factory_wireless, marker=True, expect_wireless=False)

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

# Router tuning ships as its own sysctl drop-in and survives upgrades.
keep = set((defaults_files / 'keep').read_text().splitlines())
for path in ('/etc/sakura/', '/etc/sysctl.d/99-router-tuning.conf',
             '/etc/sysctl.d/20-transmission.conf', '/etc/sysctl.d/50-adguardhome.conf',
             '/etc/init.d/komari-agent', '/etc/rc.d/S99komari-agent',
             '/etc/komari-agent/', '/usr/bin/komari-agent',
             '/etc/mentohust.conf', '/etc/mentohust/',
             '/etc/hotplug.d/iface/90-ipv6', '/etc/gecoosac',
             '/etc/nikki-rs/overrides/', '/root/.config/fish/',
             '/root/.local/share/fish/', '/etc/gwrt/', '/etc/exportfs.d/'):
    assert path in keep, path
tuning = (defaults_files / '99-router-tuning.conf').read_text().splitlines()
for setting in ('net.ipv4.tcp_slow_start_after_idle = 0',
                'net.ipv4.tcp_mtu_probing = 1',
                'net.ipv4.tcp_fastopen = 3',
                'net.ipv4.tcp_wmem = 4096 16384 8388608',
                'net.netfilter.nf_conntrack_max = 131072',
                'vm.swappiness = 10'):
    assert setting in tuning, setting
assert not any('tcp_congestion_control' in line for line in tuning)
print('PASS: one-shot open AP defaults, preserved Wi-Fi untouched, fish login; '
      'daeuniverse feed and tuning retention pinned')
