#!/usr/bin/env python3
import os
import unittest
from unittest.mock import patch
from profile_config import HERE, effective_seed, extra_packages, profile_name

class ProfileTests(unittest.TestCase):
    def test_baseline_unchanged(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "baseline"}):
            self.assertEqual(effective_seed(), (HERE / "config.seed").read_text())
            self.assertEqual(extra_packages(), set())

    def test_extended_is_additive(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "extended"}):
            baseline = (HERE / "config.seed").read_text().rstrip("\n") + "\n"
            self.assertTrue(effective_seed().startswith(baseline))
            self.assertEqual(len(extra_packages()), 6)
            self.assertEqual(set(effective_seed()[len(baseline):].splitlines()),
                             {"CONFIG_PACKAGE_" + p + "=y" for p in extra_packages()})

    def test_invalid_profile_rejected(self):
        with patch.dict(os.environ, {"NSS_FEATURE_PROFILE": "invalid"}):
            with self.assertRaises(ValueError):
                profile_name()

if __name__ == "__main__":
    unittest.main()
