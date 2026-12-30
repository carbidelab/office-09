#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""naver_draft_worker 원격 릴리스 발행 — carbidelab/office-09 `updates/naver/` (24차 P0 A안).

사용:
  python3 publish_update.py <code_version> <deploy_seq> [--notes "…"] [--code PATH] [--repo PATH] [--no-push] [--dry-run]

순서(불변 규칙):
  1) 후보 코드 py_compile + `--selftest` PASS + WORKER_VERSION 리터럴 == code_version 확인
  2) repo/updates/naver/releases/<code_version>/naver_draft_worker.py 추가
     — 같은 경로가 이미 있으면 거부(버전별 불변 경로 · 덮어쓰기 금지)
  3) repo/updates/naver/manifest.json 갱신(마지막) —
     schema=1 · name=naver_draft_bridge · deploy_seq(단조) · code_version · min_from_version ·
     file{path, sha256, size} · selftest=true · notes · sig=""(Ed25519 키 미보관 — 가짜 서명 금지) · sig_policy="warn"
  4) git add/commit/push origin main → gh-pages 미러(폴백 URL용 updates/naver 만 복사·커밋·push)
     ※ 롤백도 '옛 코드를 더 높은 deploy_seq 로 재발행'하면 같은 스크립트로 된다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

KST = timezone(timedelta(hours=9))
NAME = "naver_draft_bridge"


def _find_repo(explicit):
    cands = []
    if explicit:
        cands.append(Path(explicit))
    env = os.environ.get("OFFICE09_REPO_DIR")
    if env:
        cands.append(Path(env))
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".git").exists():
            cands.append(p)
            break
    cands += [Path("/workspace/work/office09-repo-r24"), Path("/workspace/work/office09-repo")]
    for c in cands:
        if (c / ".git").exists() and (c / "api-endpoint.json").is_file():
            return c.resolve()
    raise SystemExit("FAIL: office-09 repo 를 찾지 못했습니다 — --repo 로 지정하세요")


def _find_code(explicit):
    cands = []
    if explicit:
        cands.append(Path(explicit))
    here = Path(__file__).resolve().parent
    cands.append(here / "naver_draft_worker.py")
    cands.append(Path("/workspace/work/naver_draft_bridge/naver_draft_worker.py"))
    for c in cands:
        if c.is_file():
            return c.resolve()
    raise SystemExit("FAIL: naver_draft_worker.py 후보 파일을 찾지 못했습니다 — --code 로 지정하세요")


def _git(repo, *args, check=True):
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    ident = ["-c", "user.name=carbidelab", "-c", "user.email=mhoon910@gmail.com"]
    p = subprocess.run(["git", "-C", str(repo)] + ident + list(args), capture_output=True, text=True, env=env)
    if check and p.returncode != 0:
        raise SystemExit("FAIL: git %s\n%s\n%s" % (" ".join(args), p.stdout.strip()[-400:], p.stderr.strip()[-400:]))
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("code_version")
    ap.add_argument("deploy_seq", type=int)
    ap.add_argument("--notes", default="")
    ap.add_argument("--code")
    ap.add_argument("--repo")
    ap.add_argument("--min-from", default="3.2.0")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    ver = a.code_version.strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", ver):
        raise SystemExit("FAIL: code_version 형식 오류")
    if a.deploy_seq < 1:
        raise SystemExit("FAIL: deploy_seq 는 1 이상")
    code = _find_code(a.code)
    repo = _find_repo(a.repo)
    updir = repo / "updates" / "naver"
    rel_dir = updir / "releases" / ver
    rel_file = rel_dir / "naver_draft_worker.py"
    man_file = updir / "manifest.json"

    # 1) 후보 검증
    data = code.read_bytes()
    text = data.decode("utf-8")
    m = re.search(r'^WORKER_VERSION\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if not m or m.group(1) != ver:
        raise SystemExit("FAIL: WORKER_VERSION 리터럴(%s) != code_version(%s)" % (m.group(1) if m else "-", ver))
    py_compile.compile(str(code), cfile=str(Path(tempfile.gettempdir()) / ("naver_pub_check_%d.pyc" % os.getpid())), doraise=True)
    st = subprocess.run([sys.executable, str(code), "--selftest"], capture_output=True, text=True,
                        cwd=str(code.parent), timeout=120)
    if st.returncode != 0 or "SELFTEST_OK" not in (st.stdout + st.stderr):
        raise SystemExit("FAIL: --selftest 실패 rc=%s tail=%s" % (st.returncode, (st.stdout + st.stderr)[-300:]))
    sha = hashlib.sha256(data).hexdigest()
    print("candidate OK: %s bytes=%d sha256=%s selftest=PASS" % (code.name, len(data), sha))

    if rel_file.exists():
        if rel_file.read_bytes() != data:
            raise SystemExit("FAIL: 이미 존재하는 릴리스 경로에 다른 내용(불변 규칙) — %s" % rel_file.relative_to(repo))
        print("릴리스 파일 이미 존재(동일 내용 — 재개): %s" % rel_file.relative_to(repo))
    # 기존 manifest 보다 deploy_seq 가 커야 한다(단조)
    if man_file.exists():
        try:
            old = json.loads(man_file.read_text(encoding="utf-8"))
            oseq = int(old.get("deploy_seq") or 0)
            if oseq > a.deploy_seq:
                raise SystemExit("FAIL: deploy_seq %d 는 기존 %s 보다 작습니다(단조 위반)" % (a.deploy_seq, oseq))
            if oseq == a.deploy_seq and (old.get("code_version") != ver or (old.get("file") or {}).get("sha256") != sha):
                raise SystemExit("FAIL: deploy_seq %d 는 이미 다른 릴리스가 사용 중" % a.deploy_seq)
        except SystemExit:
            raise
        except Exception:
            pass

    manifest = {
        "schema": 1,
        "name": NAME,
        "deploy_seq": int(a.deploy_seq),
        "code_version": ver,
        "published_at": datetime.now(KST).isoformat(timespec="seconds"),
        "min_from_version": a.min_from.strip(),
        "file": {
            "path": "releases/%s/naver_draft_worker.py" % ver,
            "sha256": sha,
            "size": len(data),
        },
        "selftest": True,
        "notes": (a.notes or "")[:200],
        "sig": "",
        "sig_policy": "warn",
    }
    if a.dry_run:
        print(json.dumps(manifest, ensure_ascii=False, indent=1))
        return 0

    # 2) 릴리스 파일 추가(불변) → 3) manifest 갱신(마지막)
    rel_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(code), str(rel_file))
    man_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # publish_update.py 자체도 repo 에 동봉(재현용) — 있으면 최신 동일 사본으로 유지
    dst_pub = updir / "publish_update.py"
    src_pub = Path(__file__).resolve()
    if src_pub != dst_pub:
        shutil.copyfile(str(src_pub), str(dst_pub))
    print("written: %s (%d B), manifest seq=%d ver=%s" % (rel_file.relative_to(repo), len(data), manifest["deploy_seq"], ver))

    if a.no_push:
        print("--no-push: 커밋·푸시 생략")
        return 0

    # 4) main 커밋·push
    _git(repo, "add", "updates/naver")
    msg = "release(naver): v%s seq=%d — %s (sha256 %s…)" % (ver, a.deploy_seq, (a.notes or "auto-update release")[:80], sha[:16])
    p = _git(repo, "commit", "-m", msg, check=False)
    if p.returncode != 0 and "nothing to commit" not in (p.stdout + p.stderr):
        raise SystemExit("FAIL: git commit\n%s\n%s" % (p.stdout[-300:], p.stderr[-300:]))
    _git(repo, "push", "origin", "HEAD:main")
    print("pushed main:", _git(repo, "rev-parse", "--short", "HEAD").stdout.strip())

    # 5) gh-pages 미러(폴백 URL https://carbidelab.github.io/office-09/updates/naver/… 용)
    try:
        # 로컬 origin/gh-pages 추적 ref 가 갈라졌어도(수동 미러·force-push 후) 최신 원격을 받아온다.
        _git(repo, "fetch", "--depth", "1", "--force", "origin", "gh-pages:refs/remotes/origin/gh-pages")
        tmp = Path(tempfile.mkdtemp(prefix="office09_ghpages_"))
        _git(repo, "worktree", "add", "--detach", str(tmp), "origin/gh-pages")
        try:
            dst = tmp / "updates" / "naver"
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(updir, dst)
            _git(tmp, "add", "updates/naver")
            p2 = _git(tmp, "commit", "-m", msg + " [gh-pages mirror]", check=False)
            if p2.returncode == 0:
                _git(tmp, "push", "origin", "HEAD:refs/heads/gh-pages")
                print("pushed gh-pages:", _git(tmp, "rev-parse", "--short", "HEAD").stdout.strip())
            else:
                print("gh-pages: 변경 없음/커밋 실패 —", (p2.stdout + p2.stderr).strip()[-200:])
        finally:
            _git(repo, "worktree", "remove", "--force", str(tmp), check=False)
            shutil.rmtree(tmp, ignore_errors=True)
    except SystemExit as exc:
        print("WARN: gh-pages 미러 실패(raw 는 정상) —", str(exc)[:200])
    except Exception as exc:
        print("WARN: gh-pages 미러 예외(raw 는 정상) —", type(exc).__name__, str(exc)[:160])
    print("DONE: code_version=%s deploy_seq=%d sha256=%s" % (ver, a.deploy_seq, sha))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
