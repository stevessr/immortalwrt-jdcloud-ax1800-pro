include $(TOPDIR)/rules.mk

LUCI_TITLE:=Sakura Material Design 3 theme
LUCI_DEPENDS:=+luci-base
PKG_VERSION:=2.2.2
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0

define Package/luci-theme-sakura/postrm
#!/bin/sh
if [ -z "$${IPKG_INSTROOT}" ] && [ "$$(uci -q get luci.themes.Sakura)" = /luci-static/sakura ]; then
	uci -q delete luci.themes.Sakura
	uci commit luci
fi
endef

include $(TOPDIR)/feeds/luci/luci.mk

# call BuildPackage - OpenWrt buildroot signature
