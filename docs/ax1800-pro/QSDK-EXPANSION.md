# QSDK expansion for IPQ6018

The standard firmware remains unchanged. Integration branches build two independent profiles:
- baseline: current firmware configuration.
- extended: additionally builds IGMP/MLD snooping (qca-mcs), LAG, GRE/EoGRE, VXLAN and Wi-Fi mesh offload modules from the existing pinned QSDK package recipes.

The extended artifact is experimental, not a deployment recommendation. Package retention and manifest membership are asserted, and normal image/BTF checks run on both profiles. The extended profile does not change the normal branch defaults. Compile success cannot establish actual hardware acceleration or datapath correctness.

The read-only QSDK inventory job obtains real refs from the CodeLinaro repositories named in the package recipes and attempts to enumerate the public QSDK lklm project catalog. It uploads evidence even if a remote is unavailable; it does not move any pin. The component revisions and firmware ABI are not interchangeable merely because they share a QSDK major version.

Next candidates requiring source/API review: L2TPv2, MAP-T, DS-Lite/IPIP6, NSS mirror/match, reassembly, security clients (IPsec/DTLS/TLS), and Ethernet/PHY fixes. Keep IPQ807x-only or IPQ50xx-only flags off on IPQ6018. No automatic installation or activation of unvalidated features on production devices.

The source inventory and lightweight profile preflight run in a separate workflow with their own concurrency group, so a queued firmware build cannot block source discovery. Image verification uses pipefail to prevent a successful log writer from masking a failed verifier.

## Follow-up experimental branch

Based on `ax1800-pro-nss` at `cdb68bc602beda0492d2e54e90f6602810b16cbd` (2026-12-18). This branch carries the profile, audit and independent ECM feature-flag work restored from the closed PR #3, then applies the expanded profile on top.
The expanded profile explicitly requests L2TPv2/PPPoL2TP, MAP-T, IPIP6, 6rd, PPTP, match, mirror, MACVLAN, IPv4/IPv6 reassembly, GRE tunnel, Wi-Fi external vdev, mesh and LSO RX, plus a pinned SSDK diagnostic shell. All are compile candidates only; baseline seed is byte-for-byte unchanged. Verify final Kconfig, package manifest, modpost, and CP 12.5 R210 runtime support individually. PPTP is legacy and should not be used for secure VPNs.

SSDK shell recipe imported from qosmio/nss-packages at `0d970dbf0185e3f53709bd803e8a466598023c57` with its original source hash; compatibility with the newer SSDK kernel driver is unproven. Never run mutating shell operations automatically. L2TP client now declares PPPoL2TP and ECM honors modular VXLAN selection. The upstream nss-ifb driver is intentionally not imported: it has unchecked source-device name copying, an unsigned interface number compared with zero, an skb ownership issue and incomplete next-hop failure cleanup. CFI/MACsec marked BROKEN upstream, IPsec/TLS/DTLS and proxy-safe selective offload remain gated on API, firmware and hardware review. Do not treat module presence as offload proof.
