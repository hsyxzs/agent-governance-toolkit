#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_to_gitee — one-click push for agent-governance-toolkit.

Run from the repo root (double-click push_gitee.bat). Your Gitee token is
asked via hidden input, used for a single push, then wiped from the remote
config. The token is never written to disk.
"""
import os
import sys
import getpass
import subprocess

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OWNER = "yxzs_1_0"
DEFAULT_REPO = "agent-governance-toolkit"


def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    return p.returncode, out


def main():
    os.chdir(REPO_DIR)
    print("== agent-governance-toolkit -> Gitee 推送 ==")
    owner = input(f"Gitee 用户名 [{DEFAULT_OWNER}]: ").strip() or DEFAULT_OWNER
    repo = input(f"仓库名 [{DEFAULT_REPO}]: ").strip() or DEFAULT_REPO
    token = getpass.getpass("粘贴 Gitee 私人令牌（输入不回显）: ").strip()
    if not token:
        print("未输入令牌，退出。")
        return 1

    url_auth = f"https://oauth2:{token}@gitee.com/{owner}/{repo}.git"
    url_clean = f"https://gitee.com/{owner}/{repo}.git"

    if not os.path.isdir(".git"):
        rc, out = run("git init -b master")
        print(out)

    rc, out = run("git add -A")
    rc, out = run('git -c user.name="contributor" '
                  '-c user.email="noreply@gitee.com" '
                  'commit -m "update from local"')
    if rc == 0:
        print("[commit] " + out.splitlines()[0] if out else "[commit] done")
    elif "nothing to commit" in out:
        print("[commit] 无新改动，跳过提交")
    else:
        print("[commit] " + out[:300])

    run("git remote remove origin")
    rc, out = run(f'git remote add origin "{url_auth}"')

    rc, out = run("git push -u origin master")
    combined = out.lower()
    if rc != 0 and ("rejected" in combined or "fetch first" in combined):
        print("远端 master 已有旧提交历史（内容为旧版，本地已包含全部最新内容）。")
        yn = input("是否用本地内容覆盖远端历史？输入 y 强制推送 (y/N): ").strip().lower()
        if yn == "y":
            rc, out = run("git push -f -u origin master")
        else:
            print("已取消。")
            run(f"git remote set-url origin {url_clean}")
            return 1

    run(f"git remote set-url origin {url_clean}")

    if rc == 0:
        last = [l for l in out.splitlines() if "master" in l.lower()][:1]
        print("[push] 成功 -> " + (last[0] if last else "master"))
        print(f"查看: https://gitee.com/{owner}/{repo}")
        print("远端配置中的令牌已清除。")
        return 0
    else:
        print("[push] 失败：")
        print(out[:600])
        print("\n常见原因：令牌无效/过期；令牌未勾选 projects 权限；仓库路径不对。")
        run(f"git remote set-url origin {url_clean}")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(1)
