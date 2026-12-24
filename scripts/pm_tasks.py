#!/usr/bin/env python3
"""PM: lấy task Teamwork đang assign cho mình, lọc theo release + stage, xếp ưu tiên. Chỉ đọc (GET).

Chạy tại thư mục đang làm việc:  python3 ~/.claude/skills/iz-for-work/scripts/pm_tasks.py
  --all          lấy mọi dự án, kể cả khi đang đứng trong repo của một dự án
  --project ABC  chỉ lấy một mã dự án
  --release 71   xem release khác release hiện tại
"""
import argparse
import base64
import configparser
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config"
PRIORITY = {"high": 0, "medium": 1, "low": 2}
DEFAULTS = {
    "RELEASE_PREFIX": "release_v",
    "RELEASE_BASE": "70",
    "RELEASE_BASE_DATE": "2026-12-21",
    "PM_STAGE": "To Do - Workload",
}


def read_env(path):
    data = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_]\w*)=(.*)", line)
            if m:
                data[m.group(1)] = m.group(2).strip().strip("\"'")
    return data


def norm(text):
    """'To Do -workload' và 'To Do - Workload' là một."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def git(cwd, *args):
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def detect_project(projects, cwd):
    """Mã dự án của thư mục đang đứng; None nếu không phải repo của dự án nào đã map."""
    where = [Path(git(cwd, "rev-parse", "--show-toplevel") or cwd).name, git(cwd, "remote", "get-url", "origin")]
    for code in projects.sections():
        keywords = [k.strip().lower() for k in projects[code].get("folders", "").split(",") if k.strip()]
        if any(k in w.lower() for k in keywords for w in where):
            return code
    return None


def has_code(project_name, code):
    return re.search(rf"(?<![A-Za-z]){re.escape(code)}(?![A-Za-z])", project_name) is not None


class Teamwork:
    def __init__(self, site, key):
        self.base = f"https://{site}.teamwork.com"
        self.auth = "Basic " + base64.b64encode(f"{key}:x".encode()).decode()

    def get(self, path, **query):
        url = f"{self.base}/{path}" + ("?" + urllib.parse.urlencode(query) if query else "")
        req = urllib.request.Request(url, headers={"Authorization": self.auth, "User-Agent": "iz-for-work"})
        with urllib.request.urlopen(req, timeout=60) as res:
            return json.load(res)

    def my_open_tasks(self):
        me = self.get("projects/api/v3/me.json")["person"]["id"]
        tasks, included, page = [], {}, 1
        while True:
            res = self.get("projects/api/v3/tasks.json", responsiblePartyIds=me, includeCompletedTasks="false",
                           include="tags,projects,tasklists,workflows", pageSize=250, page=page)
            tasks += res.get("tasks", [])
            for kind, items in res.get("included", {}).items():
                included.setdefault(kind, {}).update(items)
            if not res.get("meta", {}).get("page", {}).get("hasMore"):
                break
            page += 1
        return [t for t in tasks if me in (t.get("assigneeUserIds") or [])], included

    def stage_names(self, workflow_ids):
        names = {}
        for wid in workflow_ids:
            res = self.get(f"projects/api/v3/workflows/{wid}/stages.json", pageSize=200)
            names.update({s["id"]: s["name"] for s in res.get("stages", [])})
        return names


def rows_from(tasks, included, stages, base_url):
    tags = {int(k): v["name"] for k, v in included.get("tags", {}).items()}
    projects = {int(k): v["name"] for k, v in included.get("projects", {}).items()}
    lists = {int(k): v for k, v in included.get("tasklists", {}).items()}
    for t in tasks:
        tasklist = lists.get(t.get("tasklistId"), {})
        yield {
            "id": t["id"],
            "url": f"{base_url}/app/tasks/{t['id']}",
            "title": " ".join(t.get("name", "").split()).replace("|", "/"),
            "project": projects.get(tasklist.get("projectId"), "?"),
            "due": (t.get("dueDate") or "")[:10],
            "priority": (t.get("priority") or "").lower(),
            "stages": [stages.get(w.get("stageId"), "") for w in t.get("workflowStages") or []],
            "tags": [tags.get(i, "") for i in t.get("tagIds") or []],
        }


def table(rows, codes):
    out = ["| # | Task | Dự án | Due | Priority | Release | Tiêu đề |", "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, 1):
        code = next((c for c in codes if has_code(r["project"], c)), r["project"])
        out.append(f"| {n} | [TW-{r['id']}]({r['url']}) | {code} | {r['due'] or '-'} | {r['priority'] or '-'} "
                   f"| {', '.join(r['release']) or '-'} | {r['title']} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--project")
    ap.add_argument("--release", type=int)
    args = ap.parse_args()

    env = read_env(CONFIG / "config.env")
    cfg = {**DEFAULTS, **read_env(CONFIG / "workflow.env")}
    if not env.get("TW_SITE") or not env.get("TW_API_KEY"):
        sys.exit(f"Thiếu TW_SITE / TW_API_KEY trong {CONFIG / 'config.env'}")

    projects = configparser.ConfigParser()
    projects.read(CONFIG / "projects.ini", encoding="utf-8-sig")
    codes = projects.sections()

    code = None
    if not args.all:
        code = args.project.upper() if args.project else detect_project(projects, args.cwd)

    number = args.release
    if number is None:
        weeks = (dt.date.today() - dt.date.fromisoformat(cfg["RELEASE_BASE_DATE"])).days // 7
        number = int(cfg["RELEASE_BASE"]) + weeks
    prefix = cfg["RELEASE_PREFIX"].lower()
    current = f"{prefix}{number}"

    tw = Teamwork(env["TW_SITE"], env["TW_API_KEY"])
    try:
        tasks, included = tw.my_open_tasks()
        stages = tw.stage_names(included.get("workflows", {}))
    except urllib.error.HTTPError as e:
        sys.exit(f"Teamwork trả lỗi {e.code}. Kiểm tra TW_SITE / TW_API_KEY.")
    except urllib.error.URLError as e:
        sys.exit(f"Không gọi được Teamwork: {e.reason}")

    wanted, other_release = [], []
    for r in rows_from(tasks, included, stages, tw.base):
        if code and not has_code(r["project"], code):
            continue
        if norm(cfg["PM_STAGE"]) not in [norm(s) for s in r["stages"]]:
            continue
        r["release"] = sorted(t for t in r["tags"] if t.lower().startswith(prefix))
        if not r["release"]:
            continue
        (wanted if current in [t.lower() for t in r["release"]] else other_release).append(r)

    # có due date trước (ngày gần trước), rồi high -> medium -> low
    def order(r):
        return (not r["due"], r["due"], PRIORITY.get(r["priority"], 3), r["id"])

    scope = f"dự án {code}" if code else "tất cả dự án"
    print(f"Release hiện tại: {current} · Stage: {cfg['PM_STAGE']} · Phạm vi: {scope} · {len(wanted)} task\n")
    print(table(sorted(wanted, key=order), codes) if wanted else "Không có task nào khớp.")
    if other_release:
        print(f"\nCùng stage nhưng release khác {current} ({len(other_release)} task):\n")
        print(table(sorted(other_release, key=order), codes))


if __name__ == "__main__":
    main()
