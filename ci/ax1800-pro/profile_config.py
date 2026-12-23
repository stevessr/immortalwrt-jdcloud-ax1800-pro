#!/usr/bin/env python3
"""Compose a strictly additive, opt-in NSS build profile."""
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = re.compile(r"CONFIG_PACKAGE_([a-zA-Z0-9_.+-]+)=y")
FEATURE = re.compile(r"CONFIG_NSS_DRV_[A-Z0-9_]+_ENABLE=y")
SETTING = re.compile(r"(?:# )?(CONFIG_[^= ]+)(?:=| is not set)")

def profile_name():
    name = os.environ.get("NSS_FEATURE_PROFILE", "baseline")
    if name not in ("baseline", "extended"):
        raise ValueError(f"Unknown NSS feature profile: {name}")
    return name

def extra_settings():
    if profile_name() == "baseline":
        return set()
    settings = set()
    for line in (HERE / "config.extended.seed").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        if not (PACKAGE.fullmatch(line) or FEATURE.fullmatch(line)) or line in settings:
            raise ValueError(f"Invalid or repeated extended option: {line}")
        settings.add(line)
    if not settings:
        raise ValueError("Empty extended feature profile")
    return settings

def extra_packages():
    return {m[1] for line in extra_settings() if (m := PACKAGE.fullmatch(line))}

def effective_seed():
    baseline = (HERE / "config.seed").read_text()
    extra = extra_settings()
    if not extra:
        return baseline
    seen = {m[1] for line in baseline.splitlines() if (m := SETTING.match(line))}
    overlap = seen & {line.split("=", 1)[0] for line in extra}
    if overlap:
        raise ValueError(f"Extended profile cannot override baseline: {overlap}")
    return baseline.rstrip("\n") + "\n" + "\n".join(sorted(extra)) + "\n"

if __name__ == "__main__":
    print(effective_seed(), end="")
