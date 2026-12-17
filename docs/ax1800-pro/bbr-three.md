# Experimental three-generation BBR image

This experiment adds the following as distinct TCP congestion-control modules:

| Registered kernel algorithm | OpenWrt package | Implementation |
| --- | --- | --- |
| bbr1 | kmod-tcp-bbr1 | Google BBRv3 tree's BBRv1 reference |
| bbr2 | kmod-tcp-bbr2 | Google BBRv2 alpha adapted to 6.18 |
| bbr | kmod-tcp-bbr | Google BBRv3 (boot default) |

The BBRv2 source is pinned to google/bbr commit a23c4bb59e0c5a505fc0f5cc84c4d095a64ed361,
path net/ipv4/tcp_bbr2.c, original SHA-256
47dda3c2258195ff185863e999411aae34b92292d7cd0d4e8ac74661f18eeaf8.
Its GPL-2.0-or-BSD source notice is retained in the patch.

After booting a test build, check the three available names with
`sysctl net.ipv4.tcp_available_congestion_control`. Use
`sysctl -w net.ipv4.tcp_congestion_control=bbr1` or `...=bbr2` to set the
default for new eligible connections; `...=bbr` restores v3. Compare on
fresh TCP connections and inspect the chosen algorithm with `ss -tin`.
This does not change NSS forwarding or TCP connections terminated by clients.

The v2 alpha reserves 224 rather than 144 bytes of congestion-control
private space per kernel TCP connection, only in builds including v2.
Keep this experimental image separate until package, boot and network tests pass.
