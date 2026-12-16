# TCP BBRv3 on AX1800 Pro

This target backports the Google BBR v3 algorithm from `google/bbr` commit
`90210de4b779d40496dee0b89081780eeddf2a60`, using the PonWrt/Linux 6.18
port pinned in the patch header. Its upstream algorithm file differs from
the port only in the Linux 6.18 ECN mode API and two `WRITE_ONCE` updates.
The TCP disconnect reset was rebased on the exact 6.18.67 source.

The AX1800 seed installs `kmod-tcp-bbr`. The module registers the existing
`bbr` name, exports module version 3, and the package's normal boot sysctl
selects it. The kernel's pre-module default, qdisc/SQM, and NSS forwarding
configuration are not changed. The former BBRv1 module is not installed.

BBR only affects router-local TCP sockets (e.g. TCP proxies on the router).
It does not change NAT-routed client TCP or UDP, nor make NSS offload faster
by itself. To check the booted build, read `/sys/module/tcp_bbr/version`
and `sysctl net.ipv4.tcp_congestion_control`; expect `3` and `bbr`.
A custom sysctl can override it; use `cubic` to revert the local policy.
Verify actual NSS forwarding separately with hardware counters and traffic.
