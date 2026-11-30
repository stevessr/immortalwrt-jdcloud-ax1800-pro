#!/usr/bin/env python3
"""Compose a strictly additive, opt-in NSS build profile."""
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = re.compile(r"CONFIG_PACKAGE_([a-zA-Z0-9_.+-]+)=y")
SETTING = re.compile(r"(?:# )?(CONFIG_[^= ]+)(?:=| is not set)")

def profile_name():
    name = os.environ.get("NSS_FEATURE_PROFILE", "baseline")
    if name not in ("baseline", "extended"):
        raise ValueError(f"Unknown NSS feature profile: {name}")
    return name

def extra_packages():
    if profile_name() == "baseline":
        return set()
    packages = set()
    for line in (HERE / "config.extended.seed").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        match = PACKAGE.fullmatch(line)
        if not match or match[1] in packages:
            raise ValueError(f"Invalid or repeated extended option: {line}")
        packages.add(match[1])
    if not packages:
        raise ValueError("Empty extended feature profile")
    return packages

def effective_seed():
    baseline = (HERE / "config.seed").read_text()
    if profile_name() == "baseline":
        return baseline
    seen = {m[1] for line in baseline.splitlines() if (m := SETTING.match(line))}
    extra = extra_packages()
    overlap = seen & {"CONFIG_PACKAGE_" + name for name in extra}
    if overlap:
        raise ValueError(f"Extended profile cannot override baseline: {overlap}")
    return baseline.rstrip("\n") + "\n" + "".join(
        f"CONFIG_PACKAGE_{name}=y\n" for name in sorted(extra))

if __name__ == "__main__":
    print(effective_seed(), end="")
