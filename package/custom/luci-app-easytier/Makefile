#
# LuCI support for EasyTier (upstream EasyTier/luci-app-easytier, tag v2.6.4).
#
include $(TOPDIR)/rules.mk

PKG_NAME:=luci-app-easytier
PKG_VERSION:=2.6.4
PKG_RELEASE:=1
PKG_PO_VERSION:=$(PKG_VERSION)

PKG_LICENSE:=Apache-2.0
PKG_MAINTAINER:=EasyTier

LUCI_TITLE:=LuCI support for EasyTier
LUCI_DEPENDS:=+kmod-tun +luci-compat +easytier
LUCI_PKGARCH:=all

define Package/$(PKG_NAME)/conffiles
/etc/config/easytier
/etc/easytier/
endef

define Package/$(PKG_NAME)/prerm
#!/bin/sh
if [ -f /etc/config/easytier ] ; then
  cp -rf /etc/config/easytier /tmp/easytier_backup
fi
if ls /etc/easytier/* >/dev/null 2>&1; then
  cp -rf /etc/easytier /tmp/et_config_backup
fi
endef

define Package/$(PKG_NAME)/postinst
#!/bin/sh
chmod +x /etc/init.d/easytier
if [ -f /tmp/easytier_backup ] ; then
  rm -rf /etc/config/easytier
  mv -f /tmp/easytier_backup /etc/config/easytier
fi
if [ -d /tmp/et_config_backup ] ; then
  rm -rf /etc/easytier
  mv -f /tmp/et_config_backup /etc/easytier
fi
endef

include $(TOPDIR)/feeds/luci/luci.mk

# call BuildPackage - OpenWrt buildroot signature
