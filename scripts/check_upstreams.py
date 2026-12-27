#!/usr/bin/env python3
"""独立上游更新检查脚本（与纯离线 crisp.py 分离，仅在维护时联网查询 GitHub API）。"""
import argparse, json, os, sys, urllib.request

UA = "crisp-upstream-checker/0.3.0"
DEFAULT_SRC = os.path.join(os.path.dirname(__file__), "..", "references", "upstream-sources.json")


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def check_repo(repo, baseline):
    commits = fetch_json(f"https://api.github.com/repos/{repo}/commits?per_page=1")
    head = commits[0] if isinstance(commits, list) and commits else {}
    sha = (head.get("sha") or "")[:7]
    date = (((head.get("commit") or {}).get("committer") or {}).get("date") or "")[:10]
    tags = fetch_json(f"https://api.github.com/repos/{repo}/tags?per_page=1")
    tag = tags[0]["name"] if isinstance(tags, list) and tags else ""
    latest = tag if (tag and (baseline.startswith("v") or baseline[0].isdigit()) and tag == baseline) else (sha or tag)
    if tag and baseline == tag:
        changed = False
    elif sha and baseline.startswith(sha):
        changed = False
    else:
        changed = (tag != baseline) and (sha != baseline)
    return {"repo": repo, "baseline": baseline, "latest_tag": tag, "latest_sha": sha, "date": date, "updated": changed}


def main():
    ap = argparse.ArgumentParser(description="检查清辞上游仓库更新")
    ap.add_argument("--sources", default=DEFAULT_SRC)
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args()
    with open(args.sources, "r", encoding="utf-8") as f:
        data = json.load(f)
    results = []
    for item in data.get("upstreams", []):
        try:
            results.append(check_repo(item["repo"], item["synced_ref"]))
        except Exception as e:
            results.append({"repo": item["repo"], "baseline": item["synced_ref"], "error": str(e), "updated": False})
    if args.as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            if "error" in r:
                print(f"[ERR] {r['repo']} ({r['error']})")
            else:
                mark = "UPD" if r["updated"] else "OK "
                print(f"[{mark}] {r['repo']:<38} base={r['baseline']:<8} tag={r['latest_tag'] or '-':<8} head={r['latest_sha']} ({r['date']})")
    sys.exit(2 if any(r.get("updated") for r in results) else 0)


if __name__ == "__main__":
    main()
