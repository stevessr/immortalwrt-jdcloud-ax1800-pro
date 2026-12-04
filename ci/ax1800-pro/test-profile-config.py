#!/usr/bin/env python3
import os
import unittest
from unittest.mock import patch
from profile_config import HERE, effective_seed, extra_packages, extra_settings, profile_name

class ProfileTests(unittest.TestCase):
    def test_baseline_unchanged(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "baseline"}):
            self.assertEqual(effective_seed(), (HERE / "config.seed").read_text())
            self.assertEqual(extra_packages(), set())

    def test_extended_is_additive(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "extended"}):
            baseline = (HERE / "config.seed").read_text().rstrip("\n") + "\n"
            self.assertTrue(effective_seed().startswith(baseline))
            self.assertEqual(set(effective_seed()[len(baseline):].splitlines()), extra_settings())
            self.assertTrue({"qca-ssdk-shell", "kmod-qca-nss-drv-l2tpv2",
                             "kmod-qca-nss-drv-map-t", "kmod-qca-nss-drv-tunipip6",
                             "kmod-qca-nss-drv-match", "kmod-qca-nss-drv-mirror"} <= extra_packages())
            self.assertTrue({"CONFIG_NSS_DRV_IPV4_REASM_ENABLE=y",
                             "CONFIG_NSS_DRV_IPV6_REASM_ENABLE=y",
                             "CONFIG_NSS_DRV_WIFI_EXT_VDEV_ENABLE=y"} <= extra_settings())
            self.assertEqual(len(extra_settings()), 25)

    def test_unsupported_or_unrelated_setting_rejected(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "extended"}):
            root = Path(d)
            (root / "config.seed").write_text("CONFIG_NSS_DRV_IGS_ENABLE=y\n")
            with patch("profile_config.HERE", root):
                for invalid in ("CONFIG_TARGET_x86=y", "CONFIG_NSS_DRV_IGS_ENABLE=y",
                                "CONFIG_PACKAGE_test=y\nCONFIG_PACKAGE_test=y"):
                    (root / "config.extended.seed").write_text(invalid + "\n")
                    with self.assertRaises(ValueError):
                        effective_seed()

    def test_invalid_profile_rejected(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "invalid"}):
            with self.assertRaises(ValueError):
                profile_name()

if __name__ == "__main__":
    unittest.main()
