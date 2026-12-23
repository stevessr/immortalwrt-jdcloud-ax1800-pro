#!/usr/bin/env python3
"""Read-only QSDK discovery; never updates package pins or executes remote code."""
import concurrent.futures
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "qsdk-source-inventory.json"
BASE = "https://git.codelinaro.org/clo/qsdk/"
PREFIX = "https://git.codelinaro.org/api/v4/groups/"
def recipe_sources():
    for recipe in sorted((ROOT / "package/qca-nss").glob("*/Makefile")):
        text = recipe.read_text()
        url = re.search(r"^PKG_SOURCE_URL:=(.+)$", text, re.M)
        pin = re.search(r"^PKG_SOURCE_VERSION:=(.+)$", text, re.M)
        if url and pin and url[1].startswith(BASE) and url[1].endswith(".git"):
            yield {"package": recipe.parent.name, "url": url[1], "pin": pin[1]}
def query(item):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        result = subprocess.run(["git", "ls-remote", "--symref", item["url"]],
                                capture_output=True, text=True, timeout=100, env=env)
        refs = [line for line in result.stdout.splitlines()
                if "\trefs/heads/" in line or "\trefs/tags/" in line or line.endswith("\tHEAD")]
        return dict(item, status="ok" if result.returncode == 0 and refs else "failed",
                    refs=refs, error=result.stderr[-2000:])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(item, status="failed", error=str(exc), refs=[])
def catalog():
    # Group listing is optional; public GitLab instances can restrict API enumeration.
    url = PREFIX + urllib.parse.quote("clo/qsdk/oss/lklm", safe="") + "/projects?per_page=100&include_subgroups=true"
    projects = []
    try:
        for page in range(1, 11):
            with urllib.request.urlopen(url + f"&page={page}", timeout=20) as resp:
                data = json.load(resp)
                if not isinstance(data, list):
                    raise ValueError("unexpected catalog response")
                projects.extend({"path": p.get("path_with_namespace"), "url": p.get("web_url"),
                                 "default_branch": p.get("default_branch")} for p in data)
                if not resp.headers.get("X-Next-Page"):
                    return {"status": "ok", "projects": projects}
        return {"status": "partial", "projects": projects}
    except (OSError, ValueError) as exc:
        return {"status": "unavailable", "error": str(exc), "projects": projects}
def main():
    items = list(recipe_sources())
    if not items:
        raise RuntimeError("No QSDK source recipes found")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        project_future = pool.submit(catalog)
        results = list(pool.map(query, items))
        projects = project_future.result()
    report = {"generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "repositories": results, "catalog": projects,
              "note": "Remote refs are discovery evidence, not compatibility or firmware ABI proof."}
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    for result in results:
        print(result["package"], result["status"], len(result["refs"]), "refs")
    if not all(result["status"] == "ok" for result in results):
        raise SystemExit("One or more QSDK remotes were not accessible; see inventory artifact")
if __name__ == "__main__":
    main()
