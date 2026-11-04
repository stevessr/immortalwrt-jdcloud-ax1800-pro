# Validation

## Sakura MD3 2.2.0-r1 — Vantage 风格概述仪表盘 / 2026-11-04

- 概述页改成深石墨 / 荧光绿仪表盘：六项真实运行指标、默认网关 → 本机 → 其他逻辑接口路径、卡片式流量/接口/存储区块；保留原有健康判定、内存组成条和流量曲线。
- 指标仅取现有 `system.board`、`system.info`、`network.interface.dump` 与 `network.device.status`：系统负载保持为 load average（不是 CPU 使用率），当前数据不提供无线客户端/信号或完整物理拓扑，故不添加虚构数据。
- 响应式布局：1440 px 六列指标、1024 px 三列、390 px 两列；更窄页面单列卡片，网络路径转为纵向逻辑连接。
- 本地 Chromium 预览（真实 overview.js / overview.css，stub `E` + 固定 RPC fixture）：1440 浅/深、1024 浅/深、390 浅/深均渲染 6 指标、4 健康项和网关/路由器/接口节点；两条图表线及面积正常，无 JS 异常、无横向溢出。故障态全部置空为「—」、4 个状态项未知、黄色部分故障徽标；恢复后指标回到 50% 可用。
- `node --check overview.js` 与两个 Python 文件的 `py_compile` 通过。标准离线 `tests/browser.py` 未运行：本检出缺少 `staging_dir/host/bin/ucode`，故未验证真实 LuCI 模板集成；独立真机浏览器 smoke 结果见下。
- SHA-256（本地源码）：overview.js `a1e3c166bd325676527fb6c86aa3b2d0620f4d8318d3cbe05571a12e51cae86c`；overview.css `1c633f1c1dc8f8cf6d154ac84aef4c66b837dc023107db7976ae57293e5128ad`。
- 真机热部署（2026-11-04，JDCloud RE-SS-01 / ImmortalWrt SNAPSHOT `r0-cf55636`，Sakura 已选中）：只原子替换 `overview.js` 和 `overview.css`；设备上已安装包仍为 `luci-theme-sakura-2.0.1-r1`，未构建/安装 APK；未改 `sakura.css`（本地与路由器哈希相同）。
- 替换前备份：路由器 `/root/sakura-backup-20261104-135959/`（含两份原始资源和 `SHA256SUMS`）；部署后路由器 JS/CSS SHA-256 均与上方本地源码一致。
- 真机 Chromium：1440 浅/深、1024 深、390 深均显示 6 项指标、4 个健康项及 3 个逻辑路径节点；无页面 JS 错误或横向溢出，移动端指标两列、路径纵向排列。
- 私有截图证据：工作区 `local-validation/sakura-deploy/`（`preview-2.2-*.png`）。

## Sakura MD3 2.1.0-r1 — 概述页可视化升级 / 2026-11-04

- 参考 luci-theme-vantage 的信息层级重写 `view/sakura/overview.js` 与 `overview.css`：
  健康状态条（上行 / 内存 / 存储 / 交换区，含结论与原因）、内存组合条（已用 / 缓存 / 空闲 + 图例）、
  `/` `/tmp` /交换区 存储条形、纵轴上限自适应并标注窗口峰值的双序列流量图；
  `sakura.css` 内重复过时的 .sk-* 拷贝已删除，overview.css 为唯一样式来源。
- 部署方式：热替换路由器上 2.0.1-r1 的三个静态文件（overview.js、overview.css、sakura.css）；
  路由器端备份 `/root/sakura-backup-20261103-183800`（UTC）。未重新构建/安装 APK，
  包元数据仍为 2.0.1-r1，文件内容与 2.1.0 源码一致；下次固件/包构建将带上 2.1.0-r1。
- SHA-256（本地 = 路由器 = HTTP 分发）：
  overview.js `72d41f135503f1f6c0903667824c3b0f1ccf11975bbd3bea4db2c63203f62d5e`、
  overview.css `bf0e16d82a69d820238e09df2be3297a40286262a78bb60e6d163d57f7cd01b9`、
  sakura.css `483471b435081c18bca59f9d21680a0cb0d5a4a0b8915631bfb67fd071a106b8`。
- 真机验证（无头 Chromium，经临时 HTTP 登录会话；会话已销毁）：1440 浅 / 1440 深 / 390 深三视口，
  4 个健康单元、结论「运行正常」、内存 61% 可用组合条、3 条存储行、双序列图表（面积 + 端点 + 自适应上限 + 峰值），
  无 JS 异常、无横向溢出。
- 故障注入：拦截全部 /ubus/ 调用失败——错误横幅、3 处「数据不可用」、数值为「—」；恢复后自动回到 62% 可用。
- 回归：admin/system/system、admin/status/overview、admin/sakura 均 HTTP 200（同一会话）。
- 记录与截图：工作区私有目录 `local-validation/sakura-deploy/`（`deploy-2.1.0-hotfix.json`、`live-*.png`、`sakura-live.py`）。
- 边界：离线套件 `tests/browser.py` 断言已按新标记更新（健康条计数、内存条、存储行、图表面积、故障态 3 处「数据不可用」），
  但本检出无 `staging_dir/host/bin/ucode`，未重跑；本次以真机无头浏览器作为端到端证据。
  `docs/` 内 2.0.1 截图仍为旧概述外观，待下次离线套件运行时更新。

## Sakura MD3 2.0.1-r1 / 2026-10-23

- Built APK using this checkout's target toolchain and LuCI packaging.
- APK signature verified on the router against a temporary scoped key directory;
  no global trust settings were weakened. Only Sakura was upgraded.
- SHA-256: `6e7ecc775f64197b92e91963d78669057b713b912fa6f4fe9e102af21f399f99`.
- Theme configuration and old theme templates/assets were backed up locally before
  switching; configuration was independently compared with the tar archive.
- Real router: ImmortalWrt, JDCloud RE-SS-01, ucode LuCI. Sakura selected via UCI.
- Browser verified live login rendering, authenticated independent dashboard,
  actual metric polling/traffic samples, mobile dark layout and system form.
- Temporary verification session created through already-authorized SSH, destroyed
  afterwards. Browser checks did not modify system/network configuration.
- Authenticated root URL loads the independent dashboard by default; native overview returns HTTP 200.
- Final APK was extracted and all four offline browser cases passed using the packaged resources.
- Native overview and Argon retained. No firmware flash or network restart.

## Test boundaries

Offline browser tests use real LuCI templates/modules with explicit RPC fixtures.
Six viewport/color combinations (1440, 1024, and 390 px in light and dark modes) cover menu keyboard behavior, login submission,
form validation, dashboard metrics/path, traffic plots, and partial failure/recovery.
Live checks use the router's real RPC data but do not perform configuration
save/apply or validate a supplied password. CPU load is not CPU usage percentage;
traffic counters are not speed-test results or guaranteed NSS offload accounting.

Sensitive live screenshots and deployment records remain in the private workspace
`local-validation/sakura-deploy/`, not in this package. Public screenshots in this
folder use fixture data only.
