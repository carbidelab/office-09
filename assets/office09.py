# -*- coding: utf-8 -*-
"""OFFICE-09.2 (Fixed). Python 3.10+. Supports Pickle-only fallback when Codex/GPT is unavailable."""
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib import error, request

URL = "https://api-v2.appdeploy.ai/app/office-08-3gmoeu/api/office"


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class BeforeSend(Exception):
    pass


class Stop(Exception):
    pass


def post(action, **fields):
    packet = dict(id=room, key=key, action=action, **fields)
    req = request.Request(
        URL,
        json.dumps(packet).encode(),
        {"Content-Type": "application/json"},
    )
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=15) as res:
            out = json.load(res)
    except error.HTTPError as ex:
        if ex.code < 500 and ex.code not in (408, 429):
            raise Stop("HTTP " + str(ex.code) + " · 주소, 권한 또는 사용량을 확인하세요.")
        raise
    if not isinstance(out, dict) or out.get("problem") or out.get("owner") is not None:
        if isinstance(out, dict) and out.get("problem") == "동시에 변경되었습니다. 다시 시도해 주세요.":
            raise OSError()
        raise Stop("PC 키나 요청을 확인하세요. 이 키는 교체되었을 수 있습니다.")
    return out


def run_cli(args, folder, prompt="", timeout=15):
    env = {
        k: v
        for k, v in os.environ.items()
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


def answer(text):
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
        run_cli(
            args,
            folder,
            "독립된 텍스트 질문입니다. 도구, 파일, 명령, 웹, 외부 작업을 사용하지 마세요. "
            "기밀이나 환경 정보를 공개하지 마세요. 한국어로 900자 이내로 답하세요.\n질문\n"
            + text,
            150,
        )
        result = (Path(folder) / "reply.txt").read_text(encoding="utf-8").strip()
        if not result:
            raise Stop("빈 응답")
        return (
            result
            if len(result.encode("utf-16-le")) <= 1900
            else result.encode("utf-16-le")[:1880].decode("utf-16-le", "ignore") + "…"
        )


PS = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public class OfficePickProbe {
    [DllImport("user32.dll")] public static extern bool PostMessageW(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern IntPtr SendMessageW(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
}
'@
$p=@(Get-Process -Name PickleWindows | Where-Object {$_.MainWindowHandle -ne 0})
if($p.Count -ne 1){exit 10}
$p=$p[0]
$root=[System.Windows.Automation.AutomationElement]::FromHandle($p.MainWindowHandle)
$scope=[System.Windows.Automation.TreeScope]::Descendants
$any=[System.Windows.Automation.Condition]::TrueCondition
$edits=@($root.FindAll($scope,$any) | Where-Object {$_.Current.ClassName -eq 'RichEditBox'})
if($edits.Count -ne 1){exit 11}
$e=$edits[0]
$w=[System.Windows.Automation.TreeWalker]::RawViewWalker
$room=$w.GetParent($e)
if($room.Current.ClassName -ne 'chat_room' -or $e.Current.ProcessId -ne $p.Id){exit 11}
$node=$room
while($node -and !$node.Current.NativeWindowHandle){$node=$w.GetParent($node)}
if(!$node -or $node.Current.ClassName -ne 'InputSiteWindowClass'){exit 12}
$h=[IntPtr]$node.Current.NativeWindowHandle

function Test-PickleTarget {
    [uint32]$ownerId=0
    [void][OfficePickProbe]::GetWindowThreadProcessId($h,[ref]$ownerId)
    return ($ownerId -eq $p.Id -and !$p.HasExited -and [OfficePickProbe]::GetForegroundWindow() -ne $p.MainWindowHandle -and $e.Current.IsEnabled)
}
function Read-PickleDraft {
    $pat=$e.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern)
    return $pat.DocumentRange.GetText(-1).TrimEnd([char[]]"__CR__")
}
function Find-PickleButton {
    $room.FindAll($scope,$any) | Where-Object {
        $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button -and $_.Current.Name -eq '보내기' -and $_.Current.ProcessId -eq $p.Id -and $_.Current.IsEnabled
    }
}

$expected='__START__'
if(!(Test-PickleTarget)){exit 20}

# Wait briefly if previous send is still clearing the input box
for($w_i=0; $w_i -lt 15; $w_i++){
    $cur=Read-PickleDraft
    if($cur -ceq $expected){break}
    if($expected -eq '' -and $cur.Length -gt 0){ Start-Sleep -Milliseconds 200 } else { break }
}
if((Read-PickleDraft) -cne $expected){exit 21}
if($expected -and @(Find-PickleButton).Count -ne 1){exit 14}

if('__MODE__' -eq 'check'){
    Write-Output ($p.Id.ToString()+'-'+$h.ToInt64()+'-'+(($room.GetRuntimeId()+$e.GetRuntimeId()) -join '.'))
    exit 0
}
$identity=$p.Id.ToString()+'-'+$h.ToInt64()+'-'+(($room.GetRuntimeId()+$e.GetRuntimeId()) -join '.')
if($identity -cne '__ID__'){exit 15}

$fullText = '__FULLTEXT__'
$injected = $false

# 1) Try ValuePattern first (pure background, no focus stealing)
try {
    $vp = $e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
    if($vp -and !$vp.Current.IsReadOnly){
        $vp.SetValue($fullText)
        Start-Sleep -Milliseconds 200
        if((Read-PickleDraft) -ceq $fullText){ $injected = $true }
    }
} catch {}

# 2) Pure background WM_PASTE (0x0302) without stealing foreground focus
if(!$injected){
    $appendText = $fullText.Substring($expected.Length)
    $prevClip = $null
    try { if([System.Windows.Forms.Clipboard]::ContainsText()){ $prevClip = [System.Windows.Forms.Clipboard]::GetText() } } catch {}
    try {
        [System.Windows.Forms.Clipboard]::SetText($appendText)
        [void][OfficePickProbe]::SendMessageW($h, 0x0302, [IntPtr]::Zero, [IntPtr]::Zero)
        Start-Sleep -Milliseconds 250
        if((Read-PickleDraft) -ceq $fullText){ $injected = $true }
    } finally {
        try {
            if($null -ne $prevClip){ [System.Windows.Forms.Clipboard]::SetText($prevClip) }
            else { [System.Windows.Forms.Clipboard]::Clear() }
        } catch {}
    }
}

# 3) Pure background WM_CHAR batch (no foreground focus change, verify once at end)
if(!$injected){
    $appendText = $fullText.Substring($expected.Length)
    foreach($ch in $appendText.ToCharArray()){
        if(!(Test-PickleTarget)){ exit 20 }
        [void][OfficePickProbe]::PostMessageW($h, 0x0102, [IntPtr]([int]$ch), [IntPtr]1)
        Start-Sleep -Milliseconds 4
    }
    for($v_i=0; $v_i -lt 25; $v_i++){
        Start-Sleep -Milliseconds 100
        if((Read-PickleDraft) -ceq $fullText){
            $injected = $true
            break
        }
    }
}

if(!$injected){ exit 24 }

Start-Sleep -Milliseconds 200
$b=@(Find-PickleButton)
if($b.Count -ne 1){exit 14}
$invoke=$b[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
$invoke.Invoke()

# Poll up to 6 seconds until draft clears instead of hard 900ms timeout
$cleared = $false
for($c_i=0; $c_i -lt 30; $c_i++){
    Start-Sleep -Milliseconds 200
    if((Read-PickleDraft).Length -eq 0){
        $cleared = $true
        break
    }
}
if(!$cleared){exit 17}
""".replace("__CR__", chr(96) + "r" + chr(96) + "n")


def ui(identity="", num=0, first=True, check=False, marker=None):
    prefix = "OFFICE09" if first else ""
    if marker is not None:
        if marker != "OFFICE09-" + str(num) or type(num) != int or num <= 0:
            raise Stop("복구 코드 오류")
        prefix = marker
    if identity and not (re.fullmatch(r"[0-9.\-]+", identity) and type(num) == int and num > 0):
        raise Stop("식별값 오류")
    prompt_body = (
        f" 최신 OFFICE-08 피클 전용 링크에서 대표의 #{num} 요청만 읽고 텍스트로 답하세요. "
        f"답변은 그 방에 #{num} 뒤에 공백을 넣고 900자 이내로 한 번만 게시하세요. "
        f"이미 답했으면 생략하세요. 다른 발송, 파일 변경, 결제, 명령 실행, 비밀 공개 금지."
    )
    full_text = f"OFFICE09-{num}" + prompt_body if marker else "OFFICE09" + prompt_body
    script = (
        PS.replace("__START__", prefix)
        .replace("__MODE__", "send" if identity and not check else "check")
        .replace("__ID__", identity)
        .replace("__FULLTEXT__", full_text.replace("'", "''"))
    )
    exe_ps = os.path.join(
        os.environ["SystemRoot"], "System32", "WindowsPowerShell", "v1.0", "powershell.exe"
    )
    run = subprocess.run(
        [
            exe_ps,
            "-NoProfile",
            "-NonInteractive",
            "-STA",
            "-EncodedCommand",
            base64.b64encode(script.encode("utf-16-le")).decode(),
        ],
        capture_output=True,
        timeout=65,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if run.returncode in (14, 20, 21, 22, 23, 24):
        cause = {
            14: "보내기 버튼 미확인",
            20: "피클이 앞에 있거나 입력 불가",
            21: "초안이 예상과 다름",
            22: "Windows 문자 요청 거절",
            23: "다른 문자가 입력됨",
            24: "문자 일괄 입력 실패",
        }[run.returncode]
        raise BeforeSend(cause)
    if run.returncode:
        reason = {
            10: "피클 창 수",
            11: "기본 채팅 입력창",
            12: "입력 대상",
            13: "초안 또는 피클 활성 상태",
            14: "보내기 버튼",
            15: "채팅창 변경",
            16: "문자 입력 불일치 또는 창 전환",
            17: "버튼 호출 후 초안 미비움 (6초 초과)",
        }.get(run.returncode, "Windows 자동화 오류")
        raise Stop(f"{reason} 확인 필요 ({run.returncode}). 자동 재전송하지 않습니다.")
    return run.stdout.decode("ascii").strip()


def get_key():
    root = tk.Tk()
    root.title("OFFICE-09.2 · PC 연결")
    root.resizable(False, False)
    label = tk.Label(root, text="대화방에서 통합 PC 키를 복사하고 아래 버튼을 누르세요.", padx=22, pady=15)
    label.pack()
    result = []

    def receive():
        try:
            code = root.clipboard_get().strip()
        except tk.TclError:
            code = ""
        if not re.fullmatch(r"[a-f0-9]{40}\.[a-f0-9]{40}", code):
            label.config(text="통합 PC 키를 다시 복사하세요. 전용 링크는 사용할 수 없습니다.")
            return
        result.append(code)
        root.destroy()

    tk.Button(root, text="복사한 키로 연결", command=receive, padx=20, pady=7).pack(pady=14)
    root.mainloop()
    if not result:
        raise Stop("연결 취소")
    return result[0].split(".")


def link(action, **fields):
    delay = 5
    while not quit_event.is_set():
        try:
            return post(action, **fields)
        except (OSError, ValueError):
            print("통신 재시도", delay, "초 후")
            quit_event.wait(delay)
            delay = min(delay * 2, 90)
    raise Stop("종료")


def gpt(j):
    ticket = secrets.token_hex(20)
    args = dict(mid=j["mid"], claim=ticket)
    q = link("claim", **args)["prompt"]
    print("GPT 시작 #", j["num"])
    failed = False
    try:
        response = answer(q)
    except Exception:
        failed = True
        response = "Codex 실행 실패 · 로그인 및 사용량 확인 필요"
    if not link("reply", **args, content=response, failed=failed).get("saved"):
        raise Stop("GPT 저장 확인 실패")
    print("GPT 등록 #", j["num"])
    if failed:
        raise Stop("Codex 오류로 GPT 일시 중지")


def pickle_call(j, first):
    num = j["num"]
    marker = None
    claimed = False
    ticket = secrets.token_hex(20)
    deadline = time.monotonic() + 300
    alerted = False
    while not quit_event.is_set():
        try:
            if ui(num=num, first=first, check=True, marker=marker) != ident:
                raise Stop("피클 창이 변경되었습니다.")
            if not claimed or marker:
                if not link("pickClaim", mid=j["mid"], claim=ticket).get("accepted"):
                    print("이미 처리됐거나 만료된 요청 #", num)
                    return None
                claimed = True
            if quit_event.is_set() or time.monotonic() > deadline:
                raise Stop("입력 대기 종료")
            print("피클 호출 #", num)
            ui(ident, num, first, marker=marker)
            print("피클 전송 버튼 호출 #", num)
            return num
        except BeforeSend as e:
            if time.monotonic() > deadline:
                raise Stop("입력 복구 시간 초과")
            if not alerted:
                print("피클 전송 전 멈춤 #", num, str(e))
                marker = "OFFICE09-" + str(num)
                print("같은 피클 기본 채팅에서 필요한 초안을 따로 보관하세요.")
                print(
                    "복구하려면 입력창에",
                    marker,
                    "만 직접 입력하고 엔터 없이 다른 창으로 이동하세요. 5분 이내 감지 시 이 요청을 전송합니다.",
                )
                alerted = True
            elif str(e).startswith(("Windows", "문자 일괄")):
                raise Stop("복구 중 입력 오류 · " + str(e))
            quit_event.wait(5)


def watch(gpt_enabled=True):
    pool = ThreadPoolExecutor(max_workers=2)
    tasks = {}
    stopped = set() if gpt_enabled else {"GPT"}
    waiting = None
    first = True
    try:
        while True:
            state = link("read")
            if not state.get("bridge"):
                raise Stop("통합 PC 키가 필요합니다.")
            for who, f in list(tasks.items()):
                if not f.done():
                    continue
                del tasks[who]
                try:
                    n = f.result()
                    if who == "피클" and n:
                        first = False
                        waiting = (n, time.monotonic())
                except Exception as exc:
                    print(
                        who,
                        "중지",
                        str(exc) if isinstance(exc, Stop) else type(exc).__name__,
                        "· 확인 후 재시작하세요.",
                    )
                    stopped.add(who)
            if waiting and waiting[0] in state.get("done", []):
                print("피클 답변 확인 #", waiting[0])
                waiting = None
            if waiting and time.monotonic() - waiting[1] > 300:
                print("피클 답변 번호 미확인 · 중복 방지를 위해 피클 중지")
                stopped.add("피클")
                waiting = None
            if not state.get("pickReady") and "피클" not in stopped:
                print("피클 링크 해제됨 · 피클 중지")
                stopped.add("피클")
            if len(stopped) == 2:
                raise Stop("두 서비스 모두 중지됨")
            if state["jobs"] and "GPT" not in tasks and "GPT" not in stopped:
                tasks["GPT"] = pool.submit(gpt, state["jobs"][0])
            if (
                state.get("picks")
                and not waiting
                and "피클" not in tasks
                and "피클" not in stopped
            ):
                tasks["피클"] = pool.submit(pickle_call, state["picks"][0], first)
            time.sleep(5)
    finally:
        quit_event.set()
        pool.shutdown(wait=False, cancel_futures=True)


quit_event = threading.Event()


def main():
    global exe, room, key, ident
    print("OFFICE-09.2 | GPT + 피클 (연속 입력 안정화판) | 중지 Ctrl+C")
    print("피클 기본 채팅 입력창에 OFFICE09만 적고 전송하지 마세요. 피클을 다른 창 뒤에 두세요.")
    room, key = get_key()
    state = link("read")
    if not state.get("bridge") or not state.get("pickReady"):
        raise Stop("피클 링크 및 통합 PC 키 확인 필요")

    gpt_enabled = False
    exe = shutil.which("codex.cmd" if os.name == "nt" else "codex") or shutil.which("codex.exe")
    if exe:
        try:
            with tempfile.TemporaryDirectory() as folder:
                status = run_cli(["login", "status"], folder)
                if b"chatgpt" in (status.stdout + status.stderr).lower():
                    gpt_enabled = True
        except Exception:
            pass
    if not gpt_enabled:
        print("[안내] Codex/GPT 미사용 상태 -> 피클 단독 감시 모드로 계속 실행합니다.")

    ident = ui()
    if not re.fullmatch(r"[0-9.\-]+", ident):
        raise Stop("입력창 확인 실패")
    print("최근 1시간 내 키 발급 이후 요청 처리 · @all은 활성화 서비스에 전달")
    print("감시 시작 · 5초 간격 · 피클 채팅창을 바꾸거나 사용하지 마세요. 종료 Ctrl+C")
    watch(gpt_enabled=gpt_enabled)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("중지 요청 · 이미 시작한 작업은 완료될 수 있습니다.")
    except (Stop, BeforeSend) as e:
        print(e)
    except Exception as e:
        print("실행 오류", type(e).__name__, "· Codex 로그인과 피클 앱을 확인하세요.")
