# EasyTier in the AX1800 Pro image

## What is packaged

| package | source | notes |
|---|---|---|
| `easytier` | `package/custom/easytier` | prebuilt aarch64 binaries from the upstream release archive |
| `luci-app-easytier` | `package/custom/luci-app-easytier` | LuCI app, tag `v2.6.4` |
| `luci-i18n-easytier-zh-cn` | generated from `po/zh_Hans` by `luci.mk` | |

All three are selected in `ci/ax1800-pro/config.seed`, so the image ships
`/usr/bin/easytier-core`, `easytier-cli`, `easytier-web` and the
`VPN -> EasyTier` menu. No binary needs to be uploaded from the web UI.

## Why prebuilt binaries

`EasyTier` is Rust. Building it inside buildroot means pulling the whole Rust
toolchain into the target build for one package. The upstream project publishes
static musl builds, so the recipe downloads

```
https://github.com/EasyTier/EasyTier/releases/download/v2.6.4/easytier-linux-aarch64-v2.6.4.zip
```

and verifies it with `PKG_HASH`

```
f533ec25a7ea714e09f645615012200278058525795cc3bb690ff011aec1a70f
```

That archive provides `easytier-core`, `easytier-cli`, `easytier-web` and
`easytier-web-embed`; the package installs the embed binary as
`/usr/bin/easytier-web`.

## Updating the version

1. Bump `PKG_VERSION` in `package/custom/easytier/Makefile`.
2. Replace `PKG_HASH` with the sha256 of the matching
   `easytier-linux-aarch64-v<version>.zip`.
3. Bump `PKG_VERSION` in `package/custom/luci-app-easytier/Makefile` and
   refresh `luasrc/`, `root/` and `po/` from the matching app tag.
4. Keep `config.seed` in sync; `ci/ax1800-pro/verify-image.py` fails the build
   when a requested package is missing from the manifest.

## Runtime

`/etc/config/easytier` ships disabled (`enabled=0`), with
`easytierbin=/usr/bin/easytier-core` and automatic interface/firewall
configuration enabled. Configure network name/secret in LuCI before enabling;
the default `10.0.0.0/8` style virtual subnet must not overlap ZeroTier's
`10.x` ranges used on this router.

`kmod-tun`, `luci-compat` and `luci-lua-runtime` are all part of the image, so
the app has no extra runtime dependencies.
