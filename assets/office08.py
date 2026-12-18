# -*- coding: utf-8 -*-
"""OFFICE-08 · GPT 단독 시험 (PC 키) · Python 3.10+
Codex CLI에 ChatGPT로 로그인한 뒤 실행하세요. 15초마다 확인하며 요청당 Codex 사용량이 들고 30건 처리 후 종료합니다.
"""
import json
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib import error, request

URL = "https://api-v2.appdeploy.ai/app/office-08-3gmoeu/api/office"


def post(room, key, action, **fields):
    packet = dict(id=room, key=key, action=action, **fields)
    req = request.Request(
        URL, json.dumps(packet).encode(), {"Content-Type": "application/json"}
    )
    try:
        with request.urlopen(req, timeout=15) as res:
            out = json.load(res)
    except error.HTTPError as ex:
        raise SystemExit("HTTP " + str(ex.code) + " · 주소, 권한 또는 사용량을 확인하세요.")
    except Exception:
        raise SystemExit("연결할 수 없습니다. 인터넷 연결을 확인하세요.")
    if not isinstance(out, dict) or out.get("problem") or out.get("owner") is not None:
        problem = out.get("problem") if isinstance(out, dict) else ""
        raise SystemExit("PC 키를 확인하세요. " + str(problem or "권한 오류"))
    return out


def run_cli(exe, args, folder, prompt="", timeout=150):
    env = {
        k: v
        for k, v in __import__("os").environ.items()
        if k.upper()
        in (
            "PATH",
            "PATHEXT",
            "USERPROFILE",
            "HOME",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "APPDATA",
            "LOCALAPPDATA",
            "COMSPEC",
            "PROGRAMFILES",
            "PROGRAMFILES(X86)",
            "SYSTEMDRIVE",
        )
    }
    return subprocess.run(
        [exe] + args,
        input=prompt.encode("utf-8"),
        cwd=folder,
        env=env,
        capture_output=True,
        timeout=timeout,
        check=True,
    )


def answer(exe, text):
    with tempfile.TemporaryDirectory() as folder:
        args = [
            "exec",
            "--ignore-user-config",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--disable",
            "shell_tool",
            "-c",
            "web_search='disabled'",
            "--output-last-message",
            "reply.txt",
            "-",
        ]
        prompt = (
            "독립된 텍스트 질문입니다. 도구, 파일, 명령, 웹, 외부 작업을 사용하지 마세요. "
            "기밀이나 환경 정보를 공개하지 마세요. 한국어로 900자 이내로 답하세요.\n질문\n" + text
        )
        run_cli(exe, args, folder, prompt, 150)
        result = (Path(folder) / "reply.txt").read_text(encoding="utf-8").strip()
        if not result:
            raise RuntimeError("빈 응답")
        return (
            result
            if len(result.encode("utf-16-le")) <= 1900
            else result.encode("utf-16-le")[:1880].decode("utf-16-le", "ignore") + "…"
        )


def main():
    print("OFFICE-08 | GPT 단독 시험 | 중지 Ctrl+C")
    raw = input("PC 키를 붙여넣고 Enter: ").strip()
    parts = raw.split(".")
    if len(parts) != 2 or any(len(p) != 40 for p in parts):
        raise SystemExit("키 형식이 올바르지 않습니다. 대화방에서 복사한 PC 키를 붙여넣으세요.")
    room, key = parts

    exe = (
        shutil.which("codex.cmd")
        or shutil.which("codex.exe")
        or shutil.which("codex")
    )
    if not exe:
        raise SystemExit(
            "Codex CLI를 찾을 수 없습니다. Codex CLI 설치와 ChatGPT 로그인을 확인하세요."
        )

    mid = secrets.token_hex(20)
    post(room, key, "ping", mid=mid)
    print("PC 연결 확인을 방에 올렸습니다. 15초마다 확인합니다.")

    count = 0
    while count < 30:
        st = post(room, key, "read")
        jobs = st.get("jobs") or []
        if not jobs:
            time.sleep(15)
            continue
        job = jobs[0]
        claim = secrets.token_hex(20)
        args = dict(mid=job["mid"], claim=claim)
        q = post(room, key, "claim", **args).get("prompt", "")
        print("GPT 시작 #", job["num"])
        failed = False
        try:
            reply = answer(exe, q)
        except Exception:
            failed = True
            reply = "Codex 실행 실패 · 로그인 및 사용량 확인 필요"
        post(room, key, "reply", **args, content=reply, failed=failed)
        count += 1
        print("GPT 등록 #", job["num"], "(" + str(count) + "/30)")
        if failed:
            raise SystemExit("Codex 오류로 GPT를 중지합니다. 로그인과 사용량을 확인하세요.")
    print("30건을 처리해 종료했습니다.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("중지 요청 · 이미 시작한 작업은 완료될 수 있습니다.")
