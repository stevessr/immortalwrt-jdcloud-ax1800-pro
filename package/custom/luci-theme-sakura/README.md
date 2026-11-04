# Sakura — Material Design 3 for LuCI

独立主题 + 独立概述页，针对本工程 ucode 版 LuCI。

- MD3 tonal surface / primary / container 配色角色，明暗模式、圆角卡片、胶囊按钮、描边输入框。
- 独立首页 `/cgi-bin/luci/admin/sakura`，优先于原生状态页；原生概述保留。
- 真实 system / network ubus 数据驱动的 Sakura MD3 概述仪表盘：六项运行指标、默认网关 → 路由器 → 逻辑接口路径、接口状态。
- 内存组合条（已用 / 缓存 / 空闲）、/ /tmp /交换区用量条、WAN 流量面积图（每 5 秒采样、自适应纵轴、窗口峰值）。
- 展示真实系统负载均值（不是 CPU 使用率）；当前接口未提供 Wi-Fi 客户端/信号和物理拓扑数据，因此不生成相应假指标。
- 读取失败显示缺失和重试提示，不把未知值伪装成零；接口连接不等于互联网可达。
- 概述仅申请只读 ACL，不写配置；独立 scoped CSS 不依赖当前主题。
- 无外部字体、CDN、遥测或图表库；桌面与手机、键盘菜单、减少动效。

## 构建与安装

在固件目录：

```sh
make package/custom/luci-theme-sakura/compile CONFIG_PACKAGE_luci-theme-sakura=m V=s
```

产物：`bin/packages/<arch>/base/luci-theme-sakura-2.2.1-r1.apk`。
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
`SAKURA_PACKAGE_ROOT` 可指定解包目录，`SAKURA_TEST_OUTPUT` 指定截图目录。
该离线测试不等同设备验证；实际部署记录见 `docs/VALIDATION.md`。

`tests/preview.html` 是早期通用控件样本，不是当前独立概述。

## 许可

Apache-2.0。基础控件、菜单与登录模块派生自 LuCI Bootstrap，保留原版权说明。
MD3 样式、概述模块和只读 ACL 位于本包中。
