#
# EasyTier core binaries for the AX1800 Pro image.
#
# The upstream project ships static musl builds; this package downloads the
# aarch64 release archive with a pinned hash instead of rebuilding Rust in
# buildroot. Only the ax1800-pro target (aarch64_cortex-a53) uses it.
#
include $(TOPDIR)/rules.mk

PKG_NAME:=easytier
PKG_VERSION:=2.6.4
PKG_RELEASE:=1

PKG_SOURCE:=easytier-linux-aarch64-v$(PKG_VERSION).zip
PKG_SOURCE_URL:=https://github.com/EasyTier/EasyTier/releases/download/v$(PKG_VERSION)
PKG_HASH:=f533ec25a7ea714e09f645615012200278058525795cc3bb690ff011aec1a70f
PKG_BUILD_DIR:=$(BUILD_DIR)/$(PKG_NAME)-$(PKG_VERSION)

PKG_LICENSE:=Apache-2.0
PKG_LICENSE_FILES:=LICENSE

include $(INCLUDE_DIR)/package.mk

RSTRIP:=:

define Package/easytier
  SECTION:=net
  CATEGORY:=Network
  TITLE:=EasyTier static aarch64 binaries
  DEPENDS:=@aarch64 +kmod-tun
  URL:=https://github.com/EasyTier/EasyTier
endef

define Package/easytier/description
  Prebuilt easytier-core, easytier-cli and easytier-web (web-embed) binaries,
  pinned to the upstream release archive and verified with PKG_HASH.
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
	unzip -o -q $(DL_DIR)/$(PKG_SOURCE) -d $(PKG_BUILD_DIR)
endef

define Build/Compile
endef

define Package/easytier/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/easytier-linux-aarch64/easytier-core $(1)/usr/bin/easytier-core
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/easytier-linux-aarch64/easytier-cli $(1)/usr/bin/easytier-cli
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/easytier-linux-aarch64/easytier-web-embed $(1)/usr/bin/easytier-web
endef

$(eval $(call BuildPackage,easytier))
