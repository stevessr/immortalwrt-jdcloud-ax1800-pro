# Sakura — Material Design 3 for LuCI

独立主题 + 独立概述页，针对本工程 ucode 版 LuCI。

- MD3 tonal surface / primary / container 配色角色，明暗模式、圆角卡片、胶囊按钮、描边输入框。
- 独立首页 `/cgi-bin/luci/admin/sakura`，优先于原生状态页；原生概述保留。
- 真实 system / network ubus 数据驱动的 Sakura MD3 概述仪表盘：六项运行指标、默认网关 → 路由器 → 逻辑接口路径、接口状态。
- 内存组合条（已用 / 缓存 / 空闲）、/ /tmp /交换区用量条、WAN 流量面积图（每 5 秒采样、自适应纵轴、窗口峰值）。
- WAN→路由器链路数据流动画：仅当 WAN 在线且本页采样到非零 rx/tx 速率时，数据包沿路径移动；
  RX 从网关流向路由器、TX 反向；速率为 0 / WAN 断开 / 计数器缺失时不移动，保持静态路径。
  独立响应 `prefers-reduced-motion`（即使本 CSS 被其他主题页面加载），减少动效时停用数据包动画。
- 已连接无线终端卡：来自 `luci-rpc.getWirelessDevices`（interfaces[].ifname/config）+ `iwinfo.assoclist`，
  仅对 AP/AP-WDS 接口查询当前关联终端；显示终端 MAC、所在 SSID、实际无线接口与配置的逻辑网络；
  `luci-rpc.getHostHints` 仅补充当前关联终端的已知名称/IP，不把主机提示或 DHCP 租约单独当作在线设备；
  无接入点 / 无关联终端与数据不可用分别展示，不显示 0；不虚构有线客户端拓扑。
- 系统负载均值保持为 load average（不是 CPU 使用率）。当前可准确枚举 Wi-Fi AP 的实时关联终端和逻辑接口状态；本接口不提供完整物理拓扑或可确认在线的有线终端清单，因此不虚构这些数据。
- 读取失败显示缺失和重试提示，不把未知值伪装成零；接口连接不等于互联网可达。
- 概述仅申请只读 ACL（system/network 状态 + `luci-rpc.getWirelessDevices`、`luci-rpc.getHostHints`、`iwinfo.assoclist`），不写配置；独立 scoped CSS 不依赖当前主题。
- 无外部字体、CDN、遥测或图表库；桌面与手机、键盘菜单、减少动效。

## 构建与安装

在固件目录：

```sh
make package/custom/luci-theme-sakura/compile CONFIG_PACKAGE_luci-theme-sakura=m V=s
```

产物：`bin/packages/<arch>/base/luci-theme-sakura-2.2.2-r1.apk`。
安装须使用与设备匹配的包，并验证签名；不要全局关闭签名验证。
安装后选择「系统 → 系统 → 语言和界面 → Sakura」。
新增 ACL 后需要重新加载 rpcd / 重新登录，以获得对应的只读权限。

安装仅注册主题，不自动修改 `luci.main.mediaurlbase`。安装包会添加概述菜单，
可由 LuCI 默认 firstchild 路由选作首页。卸载前切换到其他已安装主题。
本设备部署时保留了 Argon，回退命令：

```sh
uci set luci.main.mediaurlbase='/luci-static/argon'
uci commit luci
```

如还需恢复原生默认首页，应卸载 Sakura 包；原生概述也可直接从
`/cgi-bin/luci/admin/status/overview` 进入。无需刷机。

## 验证

```sh
uv run --with playwright python package/custom/luci-theme-sakura/tests/browser.py
python package/custom/luci-theme-sakura/tests/registration.py
```

测试需 `staging_dir/host/bin/ucode` 和 Chromium（可用 `CHROMIUM` 指定）。
六组合：1440 / 1024 / 390 px × 浅色 / 深色，使用真实 LuCI 模板、JS 模块，
固定 system/menu/ubus 数据；覆盖原生表单、菜单、登录提交、六项指标、逻辑网络路径、
内存与存储、流量采样、读取故障与恢复，无横向溢出和 JS 异常。
另含 MD3 风格合同断言：概述页 `--md-*` 令牌须等于 Sakura 根主题令牌，
`.sk-card` 24px、`.sk-metric` 16px 圆角。
无线与数据流断言：固件含一个 AP（phy0-ap0）和一个当前关联终端（含主机提示），
断言终端卡显示 MAC/SSID/无线接口/逻辑网络；实测速率非零时 RX/TX 数据包沿
网关链路按正确方向运动；`prefers-reduced-motion` 下动画停用且静态路径保留。
原六视口断言与 MD3 合同全部保留。
`SAKURA_PACKAGE_ROOT` 可指定解包目录，`SAKURA_TEST_OUTPUT` 指定截图目录。
该离线测试不等同设备验证；实际部署记录见 `docs/VALIDATION.md`。

`tests/preview.html` 是早期通用控件样本，不是当前独立概述。

## 许可

Apache-2.0。基础控件、菜单与登录模块派生自 LuCI Bootstrap，保留原版权说明。
MD3 样式、概述模块和只读 ACL 位于本包中。
