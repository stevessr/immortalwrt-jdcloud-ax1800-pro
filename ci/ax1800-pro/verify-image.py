#!/usr/bin/env python3
"""Build evidence, NOT authorization to flash or proof that hardware boots."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
from profile_config import effective_seed, profile_name, extra_packages

out = Path('bin/targets/qualcommax/ipq60xx')
images = list(out.glob('*jdcloud_re-ss-01-squashfs-sysupgrade.bin'))
assert len(images) == 1, images
image = images[0]
evidence = out / 'evidence'
evidence.mkdir(exist_ok=True)
result = {'image': image.name, 'sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
          'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
          'profile': profile_name(), 'status': 'build-verified-not-device-tested', 'partitions_written': ['0:HLOS', 'rootfs'],
          'gpt_changes': False}
with tarfile.open(image) as tf:
    regular = [m for m in tf.getmembers() if m.isfile()]
    assert len(regular) == 3, [m.name for m in regular]
    contents = {Path(m.name).name: m for m in regular}
    assert set(contents) == {'CONTROL', 'kernel', 'root'}, contents
    assert all(m.name.startswith('sysupgrade-') and '..' not in Path(m.name).parts for m in regular)
    assert 0 < contents['kernel'].size <= 16 * 1024 * 1024
    assert 0 < contents['root'].size <= (2048 - 64) * 1024 * 1024
    assert contents['root'].size % 65536 == 0, 'Root must be 64 KiB aligned for QWRT migration'
    kernel = tf.extractfile(contents['kernel']).read()
    assert kernel[:4] == bytes.fromhex('d00dfeed'), 'Kernel is not FIT'
    root = tf.extractfile(contents['root'])
    assert root.read(4) == b'hsqs', 'Root is not SquashFS'
    result['kernel_bytes'] = len(kernel)
    result['root_bytes'] = contents['root'].size
    fit = evidence / 'kernel.itb'
    fit.write_bytes(kernel)
    fit_listing = subprocess.check_output(['dumpimage', '-l', str(fit)], text=True)
    assert 'config@cp03-c2' in fit_listing, fit_listing
    (evidence / 'fit.txt').write_text(fit_listing)
    fit.unlink()
metadata = evidence / 'image-metadata.json'
subprocess.run(['staging_dir/host/bin/fwtool', '-i', str(metadata), str(image)], check=True)
meta = json.loads(metadata.read_text())
assert 'jdcloud,re-ss-01' in meta['supported_devices'], meta
assert 'jdcloud,ax1800-pro' in meta['supported_devices'], meta

manifests = list(out.glob('*jdcloud_re-ss-01*.manifest'))
assert len(manifests) == 1, manifests
installed = {line.split()[0] for line in manifests[0].read_text().splitlines() if line.strip()}
available = {line[9:] for line in Path('tmp/.packageinfo').read_text().splitlines() if line.startswith('Package: ')}
requested = {line[15:-2] for line in effective_seed().splitlines()
             if line.startswith('CONFIG_PACKAGE_') and line.endswith('=y')}
required = requested & available
assert not (required - installed), 'Missing packages: ' + repr(sorted(required - installed))
assert extra_packages() <= installed, 'Missing experimental NSS packages: ' + repr(sorted(extra_packages() - installed))
assert not (installed & {'firewall', 'iptables-zz-legacy', 'dnsmasq'}), installed
result['verified_packages'] = sorted(required)
assert {'mentohust', 'luci-app-mentohust'} <= installed, installed
package_dir = Path('bin/packages')
mentohust_apks = {
    name: sorted(str(path.relative_to(package_dir))
                 for path in package_dir.rglob(f'{name}-*.apk'))
    for name in ('mentohust', 'luci-app-mentohust')
}
assert all(mentohust_apks.values()), 'Missing MentoHUST APKs: ' + repr(mentohust_apks)
result['mentohust_apks'] = mentohust_apks

kernels = list(Path('build_dir').glob('target-*/linux-qualcommax_ipq60xx/linux-6.18.*/.config'))
assert len(kernels) == 1, kernels
kconfig = kernels[0]
config = dict(line.split('=', 1) for line in kconfig.read_text().splitlines() if line.startswith('CONFIG_') and '=' in line)
for name in ['BPF', 'BPF_SYSCALL', 'BPF_JIT', 'DEBUG_INFO_BTF', 'DEBUG_INFO_BTF_MODULES',
             'BPF_EVENTS', 'CGROUP_BPF', 'KPROBES', 'IKCONFIG_PROC', 'NET_CLS_ACT']:
    assert config.get('CONFIG_' + name) == 'y', (name, config.get('CONFIG_' + name))
for name in ['NET_CLS_BPF', 'NET_ACT_BPF', 'NET_SCH_INGRESS', 'TUN', 'NFT_TPROXY']:
    assert config.get('CONFIG_' + name) in ('y', 'm'), (name, config.get('CONFIG_' + name))
vmlinux = kconfig.parent / 'vmlinux'
sections = subprocess.check_output(['readelf', '-SW', str(vmlinux)], text=True)
assert '.BTF ' in sections, 'Missing actual vmlinux BTF section'
(evidence / 'vmlinux-sections.txt').write_text(sections)
shutil.copyfile(kconfig, evidence / 'kernel.config')
shutil.copyfile('.config', evidence / 'build.config')
(evidence / 'requested.config').write_text(effective_seed())
shutil.copyfile('ci/ax1800-pro/sources.lock.json', evidence / 'sources.lock.json')
shutil.copyfile('docs/ax1800-pro/nss-provenance.json', evidence / 'nss-provenance.json')
roots = list(Path('build_dir').glob('target-*/root-qualcommax'))
assert len(roots) == 1, roots
# Configuration names and the default algorithm string alone don't distinguish v1/v3.
assert config.get('CONFIG_TCP_CONG_BBR') == 'm', 'BBRv3 must be built as a module'
for version in (1, 2):
    assert config.get(f'CONFIG_TCP_CONG_BBR{version}') == 'm', version
    assert f'kmod-tcp-bbr{version}' in installed, version
    modules = list((roots[0] / 'lib/modules').rglob(f'tcp_bbr{version}.ko'))
    assert len(modules) == 1, modules
    meta = subprocess.check_output(['readelf', '-p', '.modinfo', str(modules[0])], text=True)
    assert any(line.split()[-1:] == [f'version={version}'] for line in meta.splitlines()), meta
    result[f'bbr{version}_module_sha256'] = hashlib.sha256(modules[0].read_bytes()).hexdigest()
assert 'kmod-tcp-bbr' in installed, 'BBRv3 package is absent from the device manifest'
bbr_modules = list((roots[0] / 'lib/modules').rglob('tcp_bbr.ko'))
assert len(bbr_modules) == 1, bbr_modules
bbr_modinfo = subprocess.check_output(['readelf', '-p', '.modinfo', str(bbr_modules[0])], text=True)
assert any(line.split()[-1:] == ['version=3'] for line in bbr_modinfo.splitlines()), bbr_modinfo
bbr_sysctl = roots[0] / 'etc/sysctl.d/12-tcp-bbr.conf'
assert 'net.ipv4.tcp_congestion_control=bbr' in bbr_sysctl.read_text().splitlines(), bbr_sysctl
result['tcp_congestion_control'] = {'algorithm': 'bbr', 'module_version': 3,
                                    'module_sha256': hashlib.sha256(bbr_modules[0].read_bytes()).hexdigest(),
                                    'scope': 'router-local TCP; not NSS forwarding'}
tuning_sysctl = roots[0] / 'etc/sysctl.d/99-router-tuning.conf'
assert tuning_sysctl.is_file(), 'Missing router tuning sysctl drop-in'
tuning_lines = set(tuning_sysctl.read_text().splitlines())
for setting in ('net.ipv4.tcp_slow_start_after_idle = 0',
                'net.ipv4.tcp_mtu_probing = 1',
                'net.ipv4.tcp_fastopen = 3',
                'net.ipv4.tcp_wmem = 4096 16384 8388608',
                'net.netfilter.nf_conntrack_max = 131072',
                'vm.swappiness = 10'):
    assert setting in tuning_lines, setting
keep_paths = set((roots[0] / 'lib/upgrade/keep.d/ax1800-pro').read_text().splitlines())
for path in ('/etc/sakura/', '/etc/sysctl.d/99-router-tuning.conf',
             '/etc/sysctl.d/20-transmission.conf', '/etc/sysctl.d/50-adguardhome.conf',
             '/etc/init.d/komari-agent', '/etc/rc.d/S99komari-agent',
             '/etc/komari-agent/', '/usr/bin/komari-agent',
             '/etc/mentohust.conf', '/etc/mentohust/',
             '/etc/hotplug.d/iface/90-ipv6', '/etc/gecoosac',
             '/etc/nikki-rs/overrides/', '/root/.config/fish/',
             '/root/.local/share/fish/', '/etc/gwrt/', '/etc/exportfs.d/'):
    assert path in keep_paths, path
result['router_tuning'] = {'file': '/etc/sysctl.d/99-router-tuning.conf', 'preserved': True}
for name in ['usr/bin/fish', 'etc/openclash/core/clash_meta', 'usr/bin/clash-rs',
             'usr/bin/fastfetch', 'bin/ubus', 'sbin/ubusd',
             'usr/share/gwrt/theme-version', 'etc/uci-defaults/31_luci-theme-gwrt',
             'etc/apk/repositories.d/daeuniverse.list', 'etc/apk/keys/daeuniverse.pem']:
    assert (roots[0] / name).is_file(), 'Missing firmware file: ' + name
assert not (roots[0] / 'etc/sakura/sae-password').exists(), 'Credentials must not be baked into public images'
(evidence / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
