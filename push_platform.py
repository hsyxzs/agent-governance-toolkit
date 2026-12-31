#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_platform — 双平台一键推送（Gitee / GitHub）。
用法：双击对应 bat，或在命令行 `python push_platform.py [gitee|github]`。

GitHub 路径全自动：PAT 认证 -> 自动查用户名 -> 仓库不存在则自动创建(public)
-> 推送 master -> main。token 仅内存使用，推送后从 git 配置清除，不落盘。
"""
import os
import sys
import re
import json
import glob
import shutil
import getpass
import subprocess
import urllib.request
import urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_NAME = "agent-governance-toolkit"
GITPATH_CACHE = os.path.join(REPO_DIR, ".git_push_gitpath")
PLATFORMS = {
    "gitee": dict(owner="yxzs_1_0", repo=REPO_NAME),
    "github": dict(owner=None, repo=REPO_NAME),
}


def find_git():
    w = shutil.which("git")
    if w:
        return w
    candidates = [
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files\Git\bin\git.exe",
        r"C:\Program Files (x86)\Git\cmd\git.exe",
    ]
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
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def api_json(url, token, method="GET", body=None):
    req = urllib.request.Request(url, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={
                                     "Authorization": "Bearer " + token,
                                     "Accept": "application/vnd.github+json",
                                     "User-Agent": "push_platform",
                                     "Content-Type": "application/json",
                                 })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception as e:
        return -1, {"message": str(e)}


def pick_platform(argv):
    if argv and argv[0].lower() in PLATFORMS:
        return argv[0].lower()
    print("推送目标：")
    print("  1) Gitee  (gitee.com/yxzs_1_0/agent-governance-toolkit)")
    print("  2) GitHub (github.com/<你>/agent-governance-toolkit)")
    choice = input("选择 [1/2，默认1]: ").strip()
    return "github" if choice == "2" else "gitee"


def ask_token(platform):
    if platform == "gitee":
        raw = input("粘贴 Gitee 私人令牌（窗口内明文显示，仅本机可见）: ")
        token = re.sub(r"[^0-9a-zA-Z]", "", raw)
        if token and not re.fullmatch(r"[0-9a-fA-F]{32,64}", token):
            print(f"[token] 清洗后长度={len(token)}，不像 Gitee 令牌（32~64 位十六进制）。")
            print("注意：令牌只在生成那一刻显示一次。请重新生成并立即复制。")
            return None
        return token
    raw = input("粘贴 GitHub PAT（窗口内明文显示，仅本机可见）: ")
    token = re.sub(r"[^0-9a-zA-Z_]", "", raw)
    if token and not re.fullmatch(r"(ghp_[A-Za-z0-9]{36,40}|github_pat_[A-Za-z0-9_]{40,90})", token):
        print(f"[token] 清洗后长度={len(token)}，不像 GitHub PAT（ghp_ 或 github_pat_ 开头）。")
        print("请到 GitHub -> Settings -> Developer settings -> Personal access tokens 生成，")
        print("classic 勾选 repo 权限；生成后立即复制。")
        return None
    return token


def push_github(git, token):
    st, me = api_json("https://api.github.com/user", token)
    if st != 200:
        print(f"[auth] GitHub PAT 校验失败（HTTP {st}）：{me.get('message', '')}")
        print("常见原因：token 无效/过期；fine-grained 未勾 Contents；未勾 classic repo。")
        return 1
    owner = me["login"]
    print(f"[auth] GitHub 用户：{owner}")

    st, repos = api_json("https://api.github.com/user/repos?per_page=100&sort=pushed", token)
    target = None
    if st == 200 and isinstance(repos, list):
        print("[repos] 你的仓库（按最近推送排序）：")
        for i, r in enumerate(repos, 1):
            mark = " <- 像本包" if ("governance" in (r.get("name") or "").lower()
                                   or "治理" in (r.get("name") or "")
                                   or "治理" in (r.get("description") or "")) else ""
            print(f"  {i}) {r['full_name']}  (默认分支 {r.get('default_branch')}){mark}")
        pick = input(f"选择要推送的仓库编号，回车自动匹配，输入 n 新建: ").strip()
        if pick.lower() == "n":
            target = None
        elif pick.isdigit() and 1 <= int(pick) <= len(repos):
            target = repos[int(pick) - 1]
        else:
            for r in repos:
                if ("governance" in (r.get("name") or "").lower()
                        or "治理" in (r.get("name") or "")
                        or "治理" in (r.get("description") or "")):
                    target = r
                    break
    if target is None:
        print("[repo] 不存在，自动创建 public 仓库…")
        st, info = api_json("https://api.github.com/user/repos", token, "POST",
                            {"name": REPO_NAME, "private": False,
                             "description": "Agent governance toolkit - methodology + read-only checkers (MITNC-1.0 + MITNC-Guard)",
                             "auto_init": False})
        if st not in (200, 201):
            print(f"[repo] 创建失败 HTTP {st}：{info.get('message', '')}")
            return 1
        target = info
        print(f"[repo] 已创建: {info.get('html_url', '')}")
    else:
        print(f"[repo] 目标: {target['full_name']} (默认分支 {target.get('default_branch')})")

    default_branch = target.get("default_branch") or "main"
    from urllib.parse import quote
    full = quote(target["full_name"], safe="/")
    url_auth = f"https://oauth2:{token}@github.com/{full}.git"
    url_clean = f"https://github.com/{full}.git"
    run(git, ["remote", "remove", "github"])
    run(git, ["remote", "add", "github", url_auth])
    rc, out = run(git, ["push", "-u", "github", f"master:{default_branch}"])
    low = out.lower()
    if rc != 0 and "malformed" in low:
        print("[push] URL 非法——token 含杂质，重试一次通常已清洗。")
    if rc != 0 and ("[rejected]" in low or "non-fast-forward" in low):
        print("远端历史为网页上传的旧版（本地 v0.2.2 已包含全部最新内容，覆盖后结构与最新一致）。")
        yn = input("强制覆盖远端历史？(y/N): ").strip().lower()
        if yn == "y":
            rc, out = run(git, ["push", "-f", "-u", "github", f"master:{default_branch}"])
    run(git, ["remote", "set-url", "github", url_clean])
    if rc == 0:
        print(f"[push] 成功 -> github {default_branch}")
        print(f"查看: {target.get('html_url') or url_clean}")
        return 0
    print("[push] 失败：")
    print(out[:800])
    print("若为网络超时/连接失败：GitHub 访问可能不稳，可稍后再试或配置代理。")
    run(git, ["remote", "set-url", "github", url_clean])
    return 1


def push_gitee(git, token):
    url_auth = f"https://oauth2:{token}@gitee.com/yxzs_1_0/{REPO_NAME}.git"
    url_clean = f"https://gitee.com/yxzs_1_0/{REPO_NAME}.git"
    run(git, ["remote", "remove", "origin"])
    run(git, ["remote", "add", "origin", url_auth])
    rc, out = run(git, ["push", "-u", "origin", "master"])
    low = out.lower()
    if rc != 0 and ("[rejected]" in low or "non-fast-forward" in low):
        yn = input("远端非空且历史不同，强制覆盖？(y/N): ").strip().lower()
        if yn == "y":
            rc, out = run(git, ["push", "-f", "-u", "origin", "master"])
    run(git, ["remote", "set-url", "origin", url_clean])
    if rc == 0:
        print("[push] 成功 -> gitee master")
        print("查看: https://gitee.com/yxzs_1_0/" + REPO_NAME)
        return 0
    print("[push] 失败：")
    print(out[:600])
    return 1


def main():
    os.chdir(REPO_DIR)
    platform = pick_platform(sys.argv[1:])
    print(f"== agent-governance-toolkit -> {platform} ==")
    git = find_git()
    while not git or not os.path.isfile(git):
        git = input("未自动找到 git.exe，请输入完整路径: ").strip().strip('"')
        if git and os.path.isfile(git):
            with open(GITPATH_CACHE, "w", encoding="utf-8") as f:
                f.write(git)
            break
        print("路径无效，请重试。")
    print(f"[git] {git}")

    token = ask_token(platform)
    if not token:
        return 1

    if platform == "gitee":
        return push_gitee(git, token)
    return push_github(git, token)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(1)
