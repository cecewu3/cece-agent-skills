"""Publish only the ZIPs verified by the package job, pinned to its exact main commit."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_plan import TAG, plan

REPO = "cecewu3/cece-agent-skills"


def api(path, method="GET", body=None):
    command = ["gh", "api", "--hostname", "github.com", f"repos/{REPO}/{path}", "--method", method]
    if body is not None:
        command += ["--input", "-"]
    result = subprocess.run(command, input=json.dumps(body).encode() if body is not None else None,
                            capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError(f"GitHub rejected {method} {path}. Inspect the release before retrying.")
    return json.loads(result.stdout)


def check_assets(release, tag, digests, draft):
    assets = release["assets"]
    actual = {a["name"]: a["digest"] for a in assets if a["state"] == "uploaded"}
    if (release["tag_name"] != tag or release["draft"] is not draft or release["prerelease"]
            or len(assets) != len(digests) or actual != digests):
        raise RuntimeError("Unexpected release state, ZIP count or SHA-256")


def publish(previous, tag, sha, before, digests, directory):
    if not TAG.fullmatch(tag) or plan(previous, sha, before).tag != tag:
        raise ValueError("Release plan changed")
    archives = sorted(directory.glob("*.zip"))
    if (not archives or any(not re.fullmatch(r"[a-z0-9-]+\.zip", p.name) or p.is_symlink() for p in archives)
            or {p.name: "sha256:" + hashlib.sha256(p.read_bytes()).hexdigest() for p in archives} != digests):
        raise ValueError("Downloaded ZIPs differ from the package job")
    latest = api("releases/latest")
    if latest["tag_name"] != previous or api("branches/main")["commit"]["sha"] != sha:
        print("主分支或最新版本已变化，跳过过期构建。")
        return
    if any(a["name"].endswith(".zip") and a["name"] not in digests for a in latest["assets"]):
        raise RuntimeError("A previously distributed ZIP would be removed. Review manually.")
    # Creation is exclusive. Never move a tag, overwrite a release or delete a partial upload.
    api("git/refs", "POST", {"ref": "refs/tags/" + tag, "sha": sha})
    draft = api("releases", "POST", {
        "tag_name": tag, "target_commitish": sha, "name": tag, "draft": True,
        "prerelease": False, "generate_release_notes": True,
    })
    if draft["tag_name"] != tag or draft["draft"] is not True:
        raise RuntimeError("Expected a new draft")
    path = "releases/" + str(int(draft["id"]))
    subprocess.run(["gh", "release", "upload", tag, *map(str, archives), "--repo", REPO],
                   check=True, timeout=300)
    check_assets(api(path), tag, digests, True)
    if (api("git/ref/tags/" + tag)["object"]["sha"] != sha or
            api("branches/main")["commit"]["sha"] != sha or
            api("releases/latest")["tag_name"] != previous):
        raise RuntimeError("Target changed during upload. Left the draft for review.")
    api(path, "PATCH", {"draft": False, "make_latest": "true"})
    check_assets(api(path), tag, digests, False)
    if api("releases/latest")["id"] != draft["id"]:
        raise RuntimeError("Published release not confirmed as latest")
    print(f"已发布并核验 {tag}，共 {len(archives)} 个 ZIP。")


if __name__ == "__main__":
    env = os.environ
    if (env.get("GITHUB_REPOSITORY") != REPO or env.get("GITHUB_REF") != "refs/heads/main"
            or env.get("GITHUB_EVENT_NAME") != "push" or env.get("GITHUB_ACTIONS") != "true"):
        sys.exit("Automatic publication restricted to pushes to main.")
    publish(env["PREVIOUS"], env["RELEASE_TAG"], env["GITHUB_SHA"], env["BEFORE"],
            json.loads(env["DIGESTS"]), Path("dist"))
