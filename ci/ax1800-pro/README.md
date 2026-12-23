# JDCloud AX1800 Pro / RE-SS-01 build

This is an official ImmortalWrt fork plus the separately documented NSS port.
See `docs/ax1800-pro/NSS-PORT.md`. Only this device is a supported CI target.
Linux tracks official master (**6.18.60** as of the 2026-11-24 merge) with the
donor's matching 6.18 NSS adaptations. Package feeds and additional recipes are commit-pinned
in `sources.lock.json`; no floating personal firmware tree is checked out.

Run `bash ci/ax1800-pro/prepare.sh`, `make download -j8`, then `make -j4`.
CI uses Ubuntu 24.04, LLVM 18, standard GitHub-hosted runners and no secrets.
The workflow verifies requested Kconfig values, installed package manifest,
actual vmlinux BTF, FIT metadata and partition limits before uploading firmware.
A successful artifact means **built and checked**, not device-tested.

## Storage and migration limits

This customization is for the existing expanded layout: 16 MiB `0:HLOS`,
2 GiB `rootfs`, separate large `storage`. Only a sysupgrade tar is produced.
The root payload is 64 KiB aligned; no GPT, bootloader, ART/calibration or
storage image is generated or rewritten. This image is NOT suitable for an
unmodified stock-sized root partition or the small `rootfs_1` slot.
Before flashing, independently confirm active slot, GPT, hardware identity,
image hashes, kernel/root sizes, backup integrity and recovery access.
Do not restore all of QWRT's network/firewall configuration onto this image.

## Defaults and credentials

On a fresh installation, when `/etc/config/wireless` still contains the
generated mac80211 defaults, both radios broadcast SSID `sakura` as **open,
unencrypted Wi-Fi** on first boot. A sysupgrade that preserves configuration
leaves the existing wireless settings and WPA/SAE keys untouched; the
one-shot marker `/etc/sakura/.wifi-defaults-applied` is carried across
upgrades with the preserved `/etc/sakura/` directory. No password or SAE
provisioning file is required; the initializer explicitly removes legacy
WPA3/PSK settings and enables both radios. A leftover
`/etc/sakura/sae-password` file from an older image is ignored.
Anyone in range can connect and potentially access the bridged LAN and router
management services. Wi-Fi traffic is not protected by link-layer encryption.
Set a strong router admin password and enable WPA2/WPA3 before using this image
on an untrusted network. The public image contains no admin credentials; the
usual OpenWrt initial admin state still applies.
The image installs `/etc/sysctl.d/99-router-tuning.conf` (idle congestion
window, MTU probing, TCP Fast Open, larger `tcp_wmem`, conntrack headroom,
low swappiness) without overriding the BBR default in `12-tcp-bbr.conf`.
The defaults package's `/lib/upgrade/keep.d/ax1800-pro` preserves
`/etc/sysctl.d/99-router-tuning.conf`, `20-transmission.conf`,
`50-adguardhome.conf`, `/etc/sakura/`, the custom komari-agent files
(`/etc/init.d/komari-agent`, `/etc/rc.d/S99komari-agent`,
`/etc/komari-agent/`, `/usr/bin/komari-agent`), MentoHUST data
(`/etc/mentohust.conf`, `/etc/mentohust/`),
`/etc/hotplug.d/iface/90-ipv6`, `/etc/gecoosac`,
`/etc/nikki-rs/overrides/`, the root fish configuration under
`/root/.config/fish/` and `/root/.local/share/fish/` across sysupgrade.
Root's login shell is fish. `/bin/sh` stays ash for system scripts. Use
`ssh root@router 'sh -c ...'` for POSIX shell automation after migration.

OpenClash includes the hash-verified official Mihomo arm64 core; Nikki-RS
includes its pinned clash-rs package. Passwall2 uses nftables, not legacy
iptables. Proxy applications, MentoHUST, ZeroTier, cloudflared, EasyTier (prebuilt core
from `package/custom/easytier`, see `docs/ax1800-pro/EASYTIER.md`), SQM,
`bottom` and `btop` are installed without accounts/tunnels. The first-boot defaults no
longer force UCI enabled switches to zero or remove init autostart symlinks.
Package defaults and later user choices are respected. Avoid running
competing transparent proxy stacks simultaneously.
AdGuardHome, Transmission (daemon, CLI, remote and web control), qBittorrent,
OpenList, usteer, the Argon, Material and Sakura themes, nano, lsblk and
zoneinfo (core/Asia) are included with their LuCI apps where applicable.
These services are installed but not enabled or started by the first-boot
defaults. GWRT and the SubBoost adapter are not built. `ubus`/`ubusd`, the
Cloudflared LuCI app and LuCI File Manager are included. `daed` is included as
requested; its upstream was archived in September 2026. The older kcpufreq UI
is included with LuCI compatibility; no unsupported CPU
frequency is forced.

## Recover an already-flashed image

Previous builds ran a one-shot `99-zz-ax1800-pro` script which disabled
init autostart for OpenClash, Nikki-RS, PassWall2, daed, MentoHUST,
ZeroTier, cloudflared, kcpufreq and SQM, and set several proxy UCI switches
to zero. Updating this source does not retroactively revert existing
device settings. Restore only the services you want to use. For daed and
MentoHUST, after filling in the required account/credential settings:

```sh
uci set daed.config.enabled='1'
uci set mentohust.config.enable='1'
uci commit daed
uci commit mentohust
/etc/init.d/daed enable
/etc/init.d/mentohust enable
# If not already running, start each wanted service:
/etc/init.d/daed start
/etc/init.d/mentohust start
```

The `/etc/uci-defaults/` script is normally removed after successful first
boot; do not run it manually. Enabling startup alone does not start a service
immediately, and changing a UCI switch alone does not guarantee a running
process. Check `/etc/init.d/<name> status` and `ubus call service list`
on the actual device. Never blindly enable every transparent proxy.

## NSS versus traffic inspection

NSS acceleration is present, including ath11k Wi-Fi offload, SSDK, ECM and
NSS qdisc support. Software/hardware fw4 flow offload is disabled to avoid
stacking separate accelerators. NSS fast paths and TC/eBPF/SQM/transparent
proxies are not assumed to coexist correctly. Before enabling an inspector
or transparent proxy, disable ECM and Wi-Fi NSS offload, reboot as necessary,
and verify that traffic actually reaches the requested hooks. Only then
consider selectively re-enabling acceleration. Installing all applications
is not equivalent to enabling all of them safely at once.

Additional recipe adaptations: iperf3's LuCI build include and duplicate
BuildPackage were corrected; kcpufreq declares its LuCI host tool and legacy
runtime dependencies. Original licenses/authors are retained.

# Build integration notes

Pinned feeds receive only the tracked patches under `feed-patches/`.
`0003-usteer-fix-libpcap-result-warnings.patch` adds a source patch that
checks libpcap return values in usteer's monitor helper so its `-Werror`
build stays clean with fortified libpcap. The `wifi-scripts` `ap.uc` change
omits the `he_btwt_disabled` keyword because this hostapd build does not
implement broadcast TWT; otherwise hostapd rejects its generated config and
both APs fail to start. The fish
patch uses `TARGET_CC_NOCACHE` for Cargo's linker: Cargo needs one executable,
not the shell command `ccache aarch64-openwrt-linux-musl-gcc`. C compilation
can still use ccache. Feed commits remain pinned and patch drift is rejected.
Base packages include the OpenWrt 25.12.7 security fixes: `iwinfo`
`fddb86425d` (2026-12-16), `procd` `e9c33ebee8` (2026-12-14), `odhcpd`
`f2d9ebda` (2026-12-14), and hostapd patches `007`/`043` (the pinned
hostap 2.12 source already contains the other 2026 hostapd advisories and
the ucode per-station PSK passphrase fix).
The Actions seed explicitly selects `CONFIG_USE_APK=y`; MentoHUST core and
LuCI packages are built by this APK-enabled buildroot and their `.apk`
artifacts are verified. Custom git feeds are build sources only; their
`CONFIG_FEED_*` entries are disabled so generated apk distfeeds contain only
repositories that actually exist online.
Valid UTF-8 MentoHUST server messages pass through; other server text is
converted from GBK to UTF-8 before printing and notification.
honk (daeuniverse) is not built here: the image carries its kernel-side
prerequisites and the vendor feed, and the userspace packages come from that
feed. `config.seed` adds `kmod-nft-queue` and `kmod-nfnetlink-queue` (NFQUEUE
over nf_tables/nfnetlink). `ax1800-pro-defaults` installs the feed file
`/etc/apk/repositories.d/daeuniverse.list` (pinned `25.12` series directory,
shared with ImmortalWrt; no kmods line, the kernel has built-in BTF) and the
feed signing key `/etc/apk/keys/daeuniverse.pem`; the key's sha256 is pinned
by `ci/ax1800-pro/test-defaults.py`. After flashing, install with
`apk add honk@daeuniverse luci-app-honk@daeuniverse luci-i18n-daeuniverse-zh-cn@daeuniverse`.
honk stays off until enabled in LuCI (`Service` -> `honk`); its doona UI
serves `http://<LAN IP>:9527/`, and honk and dae must not run at the same time.

The pinned Nikki-RS feed is the `stevessr/OpenWrt-nikki-rs` fork at
`c84cd20b65403947409c15083350367521df7d82` (nikki-rs 1.0.8 with the
smart rule-target support used by existing configs, and prebuilt
clash-rs 0.20.30-alpha). This revision also adds the eBPF network watchdog:
it probes LAN connectivity through a dedicated probe namespace, restarts
clash-rs after consecutive failures, and disables Nikki-RS once the
configured restart limit within the restart window is exceeded. Its Hysteria2
configuration requires a `skip-cert-verify` boolean even when an upstream
Mihomo subscription omits the field. The tracked nikki_rs feed patch adds
`skip-cert-verify: false` only to Hysteria2 nodes missing that field, after
Nikki-RS assembles its run profile. Explicit settings remain unchanged and
TLS certificate verification remains enabled by default. The generated
`/etc/nikki-rs/run/config.yaml` is overwritten on restart; existing
devices need to install the same init-script normalization or correct the
source subscription/profile rather than only editing the generated file.


`kmod-qca-nss-drv-qdisc` links against the core driver's `nss_igs_*` exports,
so `kmod-qca-nss-drv-igs` and `NSS_DRV_IGS_ENABLE` stay enabled in
`config.seed`; the driver package otherwise force-disables IGS when its
package is absent and modpost would fail on undefined symbols.

CI normalizes only tracked source mtimes, since OpenWrt preparation stamps hash
mtimes. Compiler caches use exact content-based keys with no fallback. Generated
files and outputs are not timestamp-normalized. The completed Rust installation
and its build stamps are cached independently of firmware success; downloads and
ccache are saved on package failures too. A cache is never image/boot validation.
