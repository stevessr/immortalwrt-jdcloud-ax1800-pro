# QSDK expansion for IPQ6018

The standard firmware remains unchanged. Integration branches build two independent profiles:
- baseline: current firmware configuration.
- extended: additionally builds IGMP/MLD snooping (qca-mcs), LAG, GRE/EoGRE, VXLAN and Wi-Fi mesh offload modules from the existing pinned QSDK package recipes.

The extended artifact is experimental, not a deployment recommendation. Package retention and manifest membership are asserted, and normal image/BTF checks run on both profiles. The extended profile does not change the normal branch defaults. Compile success cannot establish actual hardware acceleration or datapath correctness.

The read-only QSDK inventory job obtains real refs from the CodeLinaro repositories named in the package recipes and attempts to enumerate the public QSDK lklm project catalog. It uploads evidence even if a remote is unavailable; it does not move any pin. The component revisions and firmware ABI are not interchangeable merely because they share a QSDK major version.

Next candidates requiring source/API review: L2TPv2, MAP-T, DS-Lite/IPIP6, NSS mirror/match, reassembly, security clients (IPsec/DTLS/TLS), and Ethernet/PHY fixes. Keep IPQ807x-only or IPQ50xx-only flags off on IPQ6018. No automatic installation or activation of unvalidated features on production devices.

The source inventory and lightweight profile preflight run in a separate workflow with their own concurrency group, so a queued firmware build cannot block source discovery. Image verification uses pipefail to prevent a successful log writer from masking a failed verifier.
