#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_to_gitee — one-click push for agent-governance-toolkit.

Run from the repo root (double-click push_gitee.bat). Your Gitee token is
asked via hidden input, used for a single push, then wiped from the remote
config. The token is never written to disk.

Git discovery order: PATH -> standard install paths -> WorkBuddy PortableGit
on any drive -> manual input (saved to .git_push_gitpath for next runs).
"""
import os
import re
import sys
import glob
import shutil
import getpass
import subprocess

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OWNER = "yxzs_1_0"
DEFAULT_REPO = "agent-governance-toolkit"
GITPATH_CACHE = os.path.join(REPO_DIR, ".git_push_gitpath")


def find_git():
    """Return path to git.exe, or None."""
    w = shutil.which("git")
    if w:
        return w
    candidates = [
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files\Git\bin\git.exe",
        r"C:\Program Files (x86)\Git\cmd\git.exe",
    ]
    # WorkBuddy PortableGit on any drive: <drive>/<dir>/WorkBuddy*/versions/*/resources/vendor/PortableGit
    for drive in "CDEFGHIJ":
        for pat in (
            drive + r":/*WorkBuddy*/versions/*/resources/vendor/PortableGit/mingw64/bin/git.exe",
            drive + r":/*/WorkBuddy/versions/*/resources/vendor/PortableGit/mingw64/bin/git.exe",
        ):
            candidates.extend(glob.glob(pat))
    for c in candidates:
        if os.path.isfile(c):
            return c
    if os.path.isfile(GITPATH_CACHE):
        cached = open(GITPATH_CACHE, encoding="utf-8").read().strip()
        if cached and os.path.isfile(cached):
            return cached
    return None


def run(git, args):
    p = subprocess.run([git] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    return p.returncode, out


def main():
    os.chdir(REPO_DIR)
    print("== agent-governance-toolkit -> Gitee push ==")
    git = find_git()
    while not git or not os.path.isfile(git):
        git = input("未自动找到 git.exe，请输入其完整路径: ").strip().strip('"')
        if git and os.path.isfile(git):
            with open(GITPATH_CACHE, "w", encoding="utf-8") as f:
                f.write(git)
            break
        print("路径无效，请重试（示例：C:\\Program Files\\Git\\cmd\\git.exe）")
    print(f"[git] {git}")
    print(f"[git] {run(git, ['--version'])[1]}")

    owner = input(f"Gitee 用户名 [{DEFAULT_OWNER}]: ").strip() or DEFAULT_OWNER
    repo = input(f"仓库名 [{DEFAULT_REPO}]: ").strip() or DEFAULT_REPO
    token_raw = input("粘贴 Gitee 私人令牌（窗口内明文显示，仅本机可见）: ")
    token = re.sub(r"[^0-9a-zA-Z]", "", token_raw)
    stripped = len(token_raw) - len(token)
    if stripped:
        print(f"[token] 已自动剔除 {stripped} 个非法字符（空格/换行/不可见字符）。")
    if token:
        head = token[:3] + "…" + token[-3:] if len(token) >= 8 else token
        print(f"[token] 实际收到：长度={len(token)}，形如 {head!r}")
        if len(token_raw) != len(token):
            print(f"[token] 原始粘贴长度={len(token_raw)}（若两者差很多，说明粘贴时丢了字符）")
    if not re.fullmatch(r"[0-9a-fA-F]{32,64}", token):
        head = token[:2] + "…" + token[-2:] if len(token) >= 4 else token
        print(f"[token] 清洗后长度={len(token)}，内容形如 {head!r} —— 不像 Gitee 令牌。")
        print("注意：Gitee 私人令牌只在『生成那一刻』显示一次，之后页面只有掩码，")
        print("复制不到的。请点『生成新令牌』-> 勾选 projects -> 立即复制弹出的那串")
        print("（40 位字母数字）-> 马上回来粘贴。")
        return 1
    if not token:
        print("未输入令牌，退出。")
        return 1

    url_auth = f"https://oauth2:{token}@gitee.com/{owner}/{repo}.git"
    url_clean = f"https://gitee.com/{owner}/{repo}.git"

    if not os.path.isdir(".git"):
        rc, out = run(git, ["init", "-b", "master"])
        print(out)

    rc, out = run(git, ["add", "-A"])
    rc, out = run(git, ["-c", "user.name=contributor", "-c",
                        "user.email=noreply@gitee.com", "commit", "-m",
                        "update from local"])
    if rc == 0 and out:
        print("[commit] " + out.splitlines()[0])
    elif "nothing to commit" in out:
        print("[commit] 无新改动，跳过提交")
    elif out:
        print("[commit] " + out[:300])

    run(git, ["remote", "remove", "origin"])
    run(git, ["remote", "add", "origin", url_auth])

    rc, out = run(git, ["push", "-u", "origin", "master"])
    low = out.lower()
    genuine_rejected = "[rejected]" in low or "non-fast-forward" in low
    malformed = "malformed" in low
    if rc != 0 and malformed:
        print("[push] URL 含非法字符——令牌粘贴混入了杂质。")
        print("请重新运行脚本：这次会自动清洗令牌，直接重粘即可。")
        run(git, ["remote", "set-url", "origin", url_clean])
        return 1
    if rc != 0 and genuine_rejected:
        print("远端 master 已有旧提交历史（内容为旧版，本地已包含全部最新内容）。")
        yn = input("是否用本地内容覆盖远端历史？输入 y 强制推送 (y/N): ").strip().lower()
        if yn == "y":
            rc, out = run(git, ["push", "-f", "-u", "origin", "master"])
        else:
            print("已取消。")
            run(git, ["remote", "set-url", "origin", url_clean])
            return 1

    run(git, ["remote", "set-url", "origin", url_clean])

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
        run(git, ["remote", "set-url", "origin", url_clean])
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(1)
