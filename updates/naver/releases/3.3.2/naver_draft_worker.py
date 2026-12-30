#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""네이버 블로그 '임시저장 전용' 브리지 워커 (naver-draft-bridge v3 — 서식·지도·사진 자동 첨부).

v2 추가: blocks 에 {"type": "image", "path": "media/...", "url": "https://...", "caption": "..."} 를
넣으면 본문 흐름 그대로 텍스트 묶음 → 사진 업로드 → 다음 텍스트 순서로 SmartEditor ONE 에 입력한다.
path 는 BRIDGE_DIR/media 안 상대경로만 허용(절대경로·..·숨김·비이미지 확장자 차단).

v3 추가(전부 최상위 옵션 — 없으면 v1/v2 동작 그대로):
  {"font_size": 16}                                   → 본문 글자 크기 16pt(SmartEditor fs16) 적용
  {"quote_style": "vertical"}                          → h2/quote 블록을 '버티컬 라인' 인용구(se-l-quotation_line)로 삽입
  {"divider_style": "line1"}                          → divider 블록을 '구분선 2 = 가장 긴 선'(se-l-line1)으로 삽입
  {"type": "map", "query": "대구광역시 북구 노원로 139-13 신우정밀"}  → 툴바 '장소'로 네이버 지도 컴포넌트(se-placesMap) 첨부
(구분선 표기: 에디터 드롭다운의 '구분선 2' = 디자인 토큰 line1 = 발행 HTML class se-l-line1.
 도움말 별칭 '2'/'구분선2'/'longest' 도 line1 으로 매핑한다. 실측: blog.naver.com/shinwoo-tool/224526544779,
 에디터 DOM 덤프 se-insert-menu-sub-panel-button-horizontalLine-line1 = 라벨 '구분선2'.)
기존 텍스트 전용(v1)·사진(v2) 페이로드는 그대로 동작한다.

흐름
  office-09 방 위키 `_naver_req`  ──(폴링)──▶  이 워커(명훈님 PC)
      → PC의 전용 Chrome 프로필(1회 로그인)로 네이버 블로그 글쓰기 화면 열기
      → 제목·본문 입력 → 제목/본문 길이 검증 → 스크린샷
      → '임시저장' 버튼만 클릭 → 위키 `_naver_req` 에 DONE:<req_id> | 결과 기록

절대 안전선 (코드로 강제)
  1. '발행' 버튼은 절대 누르지 않는다 — 모든 클릭은 safe_click() 을 거치며,
     요소의 innerText/aria-label/title/class 에 '발행' 또는 'publish' 가 있으면 UnsafeClick 으로 차단한다.
     발행 흐름(발행 패널 열기·예약·공개 설정) 코드 자체가 없다.
  2. 당근 커넥터(_daangn_req) 와 완전 분리 — 이 워커는 `_naver_req` 위키만 읽고 쓴다.
  3. 네이버 아이디·비밀번호를 묻거나 저장하지 않는다 — 전용 Chrome 프로필의 쿠키 세션만 재사용.
  4. 로그인 화면·캡차 감지 시 즉시 ERROR: LOGIN_REQUIRED / ERROR: CAPTCHA 로 기록하고 중단.
  5. 같은 req_id 는 1회만 처리(state.json).

사용 (명훈님 PC, Windows)
  python naver_draft_worker.py --check            환경 점검(브라우저 실행 없음)
  python naver_draft_worker.py --login            전용 프로필로 네이버 1회 로그인 창 열기
  python naver_draft_worker.py --watch            상시 감시(기본, start_naver_worker.bat 이 실행)
  python naver_draft_worker.py --once             위키 1회 확인 후 처리하고 종료
  python naver_draft_worker.py --file sample_payload.json [--dry-run] [--show] [--probe-publish-panel]
  python naver_draft_worker.py --selftest         오프라인 함수 자체 점검(네트워크·브라우저 없음)

v3.2 추가 — 무인 자동 갱신(24차 P0 A안):
  · WORKER_VERSION 상수 · 킬스위치(logs/auto_update.off · env NAVER_AUTO_UPDATE=0) · logs/auto_update.skip(sha16)
  · idle 때(폴링 끝) 5분마다 GitHub `updates/naver/manifest.json` 조회(raw → 실패 시 Pages 미러)
  · deploy_seq 단조 · 경로 정규식(releases/<ver>/naver_draft_worker.py) · 실패 해시 3회/24h 격리
  · sha256·size 검증 → .new → py_compile → `--selftest` PASS → 독립 guardian(logs/update_guardian.py)에
    교체 위임: 구 PID 종료 확인 → .bak → os.replace → 신 워커 기동 → beacon 30초 확인 → 실패 시 .bak 롤백·재기동
  · 상태 update_state.json · 로그 logs/update.log · beacon logs/update_beacon.json · txn logs/update_txn.json
  · 기존 auto-reload(mtime 감시)는 그대로 유지(최초 v3.2 1회 반영 시 재시작 클릭 0회)
v3.2 추가 — `--probe-publish-panel`(24차 P1 D안 · Phase 0 dry-run probe 1회):
  · 전역 발행 차단(FORBIDDEN_CLICK_WORDS) 유지 · 예외는 발행 팝오버 열기 전용 `button[data-click-area="tpb.publish"]` 1개
  · 최종 발행(seOnePublishBtn · tpb*i.publish)은 하드 차단 · publish_clicks==0 단언 · Esc 닫힘 확인
  · 페이로드 최상위 `"probe_publish_panel": true` 로도 1회 실행 가능(위키 _naver_req 수동 요청용)
v3.3 / v3.3.1 — 페이로드 선택 필드 `category` · `tags`(임시저장 전용):
  · category/tags 가 있을 때만 발행 패널을 열고 카테고리 선택 + 태그 입력(Enter/칩 확인) → Escape 닫기 → 임시저장만 클릭
  · 최종 발행 버튼은 어떤 경로로도 클릭하지 않는다(publish_clicks==0 단언 · 셀렉터 하드 차단 유지)
  · 태그는 `#` 접두 제거·공백 정리·중복 제거 후 최대 30개(UI 문구)까지 — 공식 10개 한도는 미확인(로그 기록)
  · 저장 후 같은 제목의 임시저장 글을 다시 열어 카테고리·태그 칩 보존 여부를 읽기 전용으로 실측(실패해도 저장 결과는 유지)
  · v3.3.1(실측 후 보완): 태그 칩 판독을 전체 문서의 보이는 요소의 줄 단위 일치로 확장(실제 칩 DOM 불일치 0건 수정),
    태그 Enter 는 입력칸 전용 `inp.press("Enter")` · 포커스 확인, 재오픈 대상은 제목 전체 일치·후보 1개만(중복은 READBACK_AMBIGUOUS)
  · v3.3.2(실측 후 보완): 임시저장 목록 후보를 여러 셀렉터가 같은 버튼을 중복 반환해도 DOM 요소 id 로 1개만 셈(재오픈 READBACK_AMBIGUOUS(full=4) 수정)

환경변수(선택): OFFICE09_CONFIG, OFFICE09_ADB_DIR, NAVER_DRAFT_PROFILE, NAVER_CHROME_CHANNEL,
               NAVER_DRAFT_POLL(초, 기본 10), NAVER_AUTO_UPDATE(0이면 자동 갱신 정지),
               NAVER_UPDATE_MANIFEST(manifest URL 덮어쓰기)
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import py_compile
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# ── 경로 ────────────────────────────────────────────────────────────────
BRIDGE_DIR = Path(__file__).resolve().parent
WORKSPACE = BRIDGE_DIR.parent.parent  # work/naver_draft_bridge -> work -> <workspace>
OFFICE_ADB_DIR = Path(os.environ.get("OFFICE09_ADB_DIR") or (WORKSPACE / "work" / "office09_adb"))
PROFILE_DIR = Path(os.environ.get("NAVER_DRAFT_PROFILE") or (BRIDGE_DIR / "chrome_profile"))
SHOTS_DIR = BRIDGE_DIR / "shots"
LOGS_DIR = BRIDGE_DIR / "logs"
STATE_FILE = BRIDGE_DIR / "state.json"
PID_FILE = LOGS_DIR / "worker.pid"
REQ_TOPIC = "_naver_req"          # 당근(_daangn_req)과 완전 분리된 전용 위키 키
CHROME_CHANNEL = os.environ.get("NAVER_CHROME_CHANNEL") or "chrome"  # 시스템에 설치된 진짜 Chrome
POLL_SECONDS = float(os.environ.get("NAVER_DRAFT_POLL") or 10)
MAX_HANDLED = 100
MAX_BODY_CHARS = 16000
DEFAULT_ALLOWED_BLOGS = ["shinwoo-tool"]
CTRL = "Meta" if sys.platform == "darwin" else "Control"

# ── v3.2 무인 자동 갱신 ──────────────────────────────────────────────────
WORKER_VERSION = "3.3.2"
UPDATE_NAME = "naver_draft_bridge"
MAIN_WORKER_FILE = BRIDGE_DIR / "naver_draft_worker.py"
UPDATE_STATE_FILE = BRIDGE_DIR / "update_state.json"
UPDATE_NEW_FILE = BRIDGE_DIR / "naver_draft_worker.py.new"
UPDATE_BAK_FILE = BRIDGE_DIR / "naver_draft_worker.py.bak"
UPDATE_GUARDIAN_FILE = LOGS_DIR / "update_guardian.py"
UPDATE_BEACON_FILE = LOGS_DIR / "update_beacon.json"
UPDATE_TXN_FILE = LOGS_DIR / "update_txn.json"
UPDATE_LOG_FILE = LOGS_DIR / "update.log"
UPDATE_OFF_FILE = LOGS_DIR / "auto_update.off"
UPDATE_SKIP_FILE = LOGS_DIR / "auto_update.skip"
UPDATE_MANIFEST_URL = (os.environ.get("NAVER_UPDATE_MANIFEST")
                       or "https://raw.githubusercontent.com/carbidelab/office-09/main/updates/naver/manifest.json")
UPDATE_MANIFEST_FALLBACK_URL = "https://carbidelab.github.io/office-09/updates/naver/manifest.json"
UPDATE_INTERVAL = 300
UPDATE_HTTP_TIMEOUT = 10
UPDATE_FILE_TIMEOUT = 30
UPDATE_MAX_MANIFEST_BYTES = 64 * 1024
UPDATE_MAX_BYTES = 2_000_000
UPDATE_SELFTEST_TIMEOUT = 90
UPDATE_BEACON_WAIT = 30
UPDATE_FAIL_LIMIT = 3
UPDATE_FAIL_WINDOW = 24 * 3600
UPDATE_PATH_RE = re.compile(r"^releases/[^/]+/naver_draft_worker\.py$")

# ── v3.2 발행 팝오버 probe (24차 P1 D안) ──────────────────────────────────
PUBLISH_PANEL_OPEN_SELECTOR = 'button[data-click-area="tpb.publish"]'
FINAL_PUBLISH_SELECTORS = (
    '[data-testid="seOnePublishBtn"]',
    '[data-click-area^="tpb"][data-click-area$="i.publish"]',
)

# ── v3.3 발행 패널 내 카테고리·태그 자동 입력 (임시저장 전용) ──────────────
# 실측(26차 probe-panel-02): 태그 입력칸 input#tag-input placeholder '태그 입력 (최대 30개)',
# 카테고리 버튼 button[data-click-area="tpb*i.category"] aria-label '카테고리 목록 버튼',
# 목록 컨테이너 div[class*='option_category'] li[class*='item'] (select 요소 0개).
TAG_INPUT_SELECTORS = (
    "input#tag-input",
    "input[placeholder*='태그']",
    "textarea[placeholder*='태그']",
    "[contenteditable='true'][data-placeholder*='태그']",
    "input[class*='tag']",
)
CATEGORY_BUTTON_SELECTORS = (
    'button[data-click-area="tpb*i.category"]',
    'button[data-click-area$="i.category"]',
    'button[aria-label="카테고리 목록 버튼"]',
)
CATEGORY_ITEM_SELECTORS = (
    "div[class*='option_category'] li[class*='item']",
    "div[class*='option_category'] li",
    "div[class*='option_category'] [role='option']",
)
MAX_TAG_COUNT = 30          # UI placeholder '최대 30개' 실측 문구
TAG_UNVERIFIED_OFFICIAL = 10  # Gemini 답변의 공식 10개 — 실측 전 참고값
MAX_TAG_CHARS = 50
MAX_CATEGORY_CHARS = 60

# ── 셀렉터 (스마트에디터 ONE) ────────────────────────────────────────────
SEL_TITLE_PARA = ".se-documentTitle .se-text-paragraph"
SEL_BODY_PARA = ".se-component.se-text .se-text-paragraph"
SEL_ALL_PARA = ".se-component-content .se-text-paragraph"
SEL_CONTENT = ".se-content"
SEL_SAVE_COUNT = 'button[class*="save_count_btn"]'
SEL_SAVE_BTN_CLASS = 'button[class*="save_btn"]'
SEL_AUTOSAVE_CANCEL = ".se-popup-button-cancel"

BLOCK_TYPES = {"p", "h2", "h3", "quote", "bullet", "li", "blank", "divider", "image", "map"}
FORBIDDEN_CLICK_WORDS = ("발행", "publish")

# ── v3 서식 옵션 정규화 ──────────────────────────────────────────────────
# SmartEditor ONE 인용구 스타일(디자인 토큰): default(따옴표·인용구1) / quotation_line(버티컬 라인·인용구2) /
# quotation_bubble(인용구3) / quotation_underline(인용구4) / quotation_postit(인용구5) / quotation_corner(인용구6)
QUOTE_STYLE_ALIASES = {
    "vertical": "quotation_line", "버티컬": "quotation_line", "버티컬라인": "quotation_line",
    "버티컬 라인": "quotation_line", "vertical_line": "quotation_line", "line": "quotation_line",
    "quotation_line": "quotation_line", "인용구2": "quotation_line", "인용구 2": "quotation_line",
    "default": "default", "따옴표": "default", "quotation_default": "default",
    "bubble": "quotation_bubble", "quotation_bubble": "quotation_bubble",
    "underline": "quotation_underline", "quotation_underline": "quotation_underline",
    "postit": "quotation_postit", "quotation_postit": "quotation_postit",
    "corner": "quotation_corner", "quotation_corner": "quotation_corner",
}
# SmartEditor ONE 구분선 스타일(디자인 토큰): default(구분선1) / line1(구분선2·가장 긴 선) / line2(구분선3) ... line7(구분선8)
DIVIDER_STYLE_ALIASES = {
    "1": "default", "구분선1": "default", "구분선 1": "default", "default": "default",
    "2": "line1", "line2": "line1", "구분선2": "line1", "구분선 2": "line1", "longest": "line1",
    "longest_line": "line1", "full": "line1", "가장긴선": "line1", "가장 긴 선": "line1",
    "3": "line2", "구분선3": "line2", "구분선 3": "line2",
    "4": "line3", "구분선4": "line3", "구분선 4": "line3",
    "5": "line4", "구분선5": "line4", "구분선 5": "line4",
    "6": "line5", "구분선6": "line5", "구분선 6": "line5",
    "7": "line6", "구분선7": "line6", "구분선 7": "line6",
    "8": "line7", "구분선8": "line7", "구분선 8": "line7",
}
DIVIDER_TOKENS = ("default", "line1", "line2", "line3", "line4", "line5", "line6", "line7")


def normalize_quote_style(raw):
    """'' → v3 인용구 모드 꺼짐(기존 v2 동작). 'vertical'/'quotation_line' → quotation_line 등."""
    s = str(raw or "").strip().lower()
    if not s or s in ("off", "none", "false", "0"):
        return ""
    return QUOTE_STYLE_ALIASES.get(s, s if s.startswith("quotation_") else "")


def normalize_divider_style(raw):
    """'' → v3 구분선 모드 꺼짐(기존 v2 동작). 'line1'..'line7'/별칭 → 디자인 토큰."""
    s = str(raw or "").strip().lower()
    if not s or s in ("off", "none", "false", "0"):
        return ""
    if s in DIVIDER_STYLE_ALIASES:
        return DIVIDER_STYLE_ALIASES[s]
    if s in DIVIDER_TOKENS:
        return s
    return ""


def normalize_font_size(raw):
    """16/'16'/'16pt'/'fs16' → 'fs16'. 없음/0 → ''."""
    if raw is None or raw is False or raw == "" or raw == 0 or raw == "0":
        return ""
    s = str(raw).strip().lower()
    m = re.search(r"(\d{2})", s)
    if not m:
        return ""
    n = int(m.group(1))
    if n < 9 or n > 40:
        return ""
    return "fs%d" % n


def normalize_tags(raw):
    """v3.3 태그 목록 정규화 — 문자열/목록 허용 · `#` 접두 제거 · 공백 정리 · 중복 제거(대소문자 무시).

    반환은 입력 순서를 유지한 고유 태그 목록. 항목이 문자열이 아니면 문자열로 바꾼다.
    빈 태그는 버린다. 상한(개수·길이) 검증은 validate_payload 가 맡는다.
    """
    if raw is None:
        return []
    items = raw if isinstance(raw, (list, tuple)) else [raw]
    out, seen = [], set()
    for it in items:
        s = " ".join(str(it or "").split()).strip()
        s = s.lstrip("#").strip()
        if not s:
            continue
        key = s.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(s)
    return out


def normalize_category_label(text):
    """카테고리 항목 innerText 정리 — '하위 카테고리' 접두 줄을 떼고 공백을 합친다."""
    lines = [" ".join(str(x).split()) for x in str(text or "").splitlines()]
    lines = [x for x in lines if x]
    if lines and lines[0].replace(" ", "") == "하위카테고리":
        lines = lines[1:]
    return " ".join(lines).strip()


def category_label_matches(label, wanted):
    """카테고리 표시값 비교 — 정확 일치(공백 정리 후)."""
    a = " ".join(str(label or "").split())
    b = " ".join(str(wanted or "").split())
    return bool(a and b and a == b)

# ── v2 사진 블록 ─────────────────────────────────────────────────────────
MEDIA_DIR = BRIDGE_DIR / "media"          # image.path 는 이 폴더 안 상대경로만 허용
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
IMAGE_MAX_BYTES = 15 * 1024 * 1024
IMAGE_UPLOAD_WAIT_S = 20
MEDIA_TAG = "[미디어전달]"                # 방 메시지 첨부 image → media/ 로 저장(무수동 전송)
MEDIA_ACK_TOPIC = "_naver_media"          # 저장 결과 기록용 위키(요청 큐 _naver_req 와 분리)


# ── 로그 ────────────────────────────────────────────────────────────────
def log(msg, *args):
    text = (msg % args) if args else str(msg)
    line = "[%s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text)
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOGS_DIR / ("worker_%s.log" % datetime.now().strftime("%Y%m%d")), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ── 설정 · 방 접속 ──────────────────────────────────────────────────────
def load_bridge_config():
    """브리지 선택 설정(없으면 기본값)."""
    cfg = {"allowed_blog_ids": list(DEFAULT_ALLOWED_BLOGS), "chrome_channel": CHROME_CHANNEL}
    p = BRIDGE_DIR / "config.json"
    try:
        if p.is_file():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                ids = data.get("allowed_blog_ids")
                if isinstance(ids, list) and ids and all(isinstance(x, str) and x.strip() for x in ids):
                    cfg["allowed_blog_ids"] = [x.strip() for x in ids]
                ch = data.get("chrome_channel")
                if isinstance(ch, str) and ch.strip():
                    cfg["chrome_channel"] = ch.strip()
    except Exception as exc:
        log("config.json 읽기 실패(기본값 사용): %s", exc)
    return cfg


_Q_MOD = [None]


API_ENDPOINT_PUBLIC_URL = "https://carbidelab.github.io/office-09/api-endpoint.json"


def _quick_reply():
    if _Q_MOD[0] is not None:
        return _Q_MOD[0]
    path = OFFICE_ADB_DIR / "pickle_quick_reply.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("pickle_quick_reply", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _Q_MOD[0] = mod
    return mod


def _direct_fetch_api_base():
    """pickle_quick_reply.py 없이 최신 터널 주소를 GitHub Pages에서 직접 읽는다."""
    import urllib.request
    url = "%s?t=%d" % (API_ENDPOINT_PUBLIC_URL, int(time.time()))
    req = urllib.request.Request(url, headers={"User-Agent": "naver-draft-bridge/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    base = str(data.get("api") or data.get("url") or "").strip().rstrip("/")
    if not base.startswith("https://"):
        raise RuntimeError("유효하지 않은 터널 주소: %s" % base)
    return base


def _direct_post_room(cfg, payload):
    """pickle_quick_reply.py 없이 /api/office 에 직접 POST한다."""
    import urllib.request
    body = dict(payload)
    body.setdefault("id", cfg["id"])
    body.setdefault("key", cfg["key"])
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        cfg["url"],
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "naver-draft-bridge/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _iter_pc_key_candidates():
    cands = [
        BRIDGE_DIR / "pc_key.txt",
        BRIDGE_DIR.parent / "pc_key.txt",
        OFFICE_ADB_DIR / "pc_key.txt",
        Path.home() / "Desktop" / "ai작업 관련" / "pc_key.txt",
        Path.home() / "Desktop" / "ai작업 관련" / "office09" / "pc_key.txt",
        Path.home() / "Desktop" / "ai작업 관련" / "work" / "office09_adb" / "pc_key.txt",
    ]
    return [p for p in cands if p.is_file()]


def load_room():
    """(cfg dict, source str). ① 브리지 config.json → ② pickle_quick_reply.py → ③ pc_key.txt(주변 탐색)."""
    local = BRIDGE_DIR / "config.json"
    try:
        if local.is_file():
            data = json.loads(local.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("id") and data.get("key"):
                url = str(data.get("url") or "").strip()
                if not url:
                    url = _direct_fetch_api_base() + "/api/office"
                return {"url": url, "id": str(data["id"]), "key": str(data["key"])}, "bridge config.json"
    except Exception:
        pass
    q = _quick_reply()
    if q is not None:
        try:
            cfg = q.load_room_config(force=True)
            return cfg, "office09 config.json"
        except SystemExit as exc:
            log("office09 config.json 로드 실패: %s", exc)
        except Exception as exc:
            log("office09 config.json 로드 예외: %s", exc)
    for kf in _iter_pc_key_candidates():
        try:
            code = kf.read_text(encoding="utf-8").strip()
        except Exception:
            continue
        m = re.fullmatch(r"([a-f0-9]{40})\.([a-f0-9]{40})", code)
        if m:
            base = ""
            try:
                base = q.fetch_current_api_base(force=True) if q is not None else _direct_fetch_api_base()
            except Exception as exc:
                log("터널 주소 해석 실패: %s", exc)
            if base:
                return {"url": base + "/api/office", "id": m.group(1), "key": m.group(2)}, str(kf)
    raise RuntimeError(
        "office-09 방 설정을 찾지 못했습니다 — naver_draft_bridge 폴더에 config.json(id/key) 또는 pc_key.txt 를 두세요."
    )


def room_post(cfg, payload):
    q = _quick_reply()
    if q is not None:
        return q.post_room(cfg, payload)
    return _direct_post_room(cfg, payload)


def wiki_get(cfg, topic=REQ_TOPIC):
    res = room_post(cfg, {"action": "wiki", "topic": topic})
    if not isinstance(res, dict):
        raise RuntimeError("wiki 응답 형식 오류")
    if res.get("problem"):
        raise RuntimeError("wiki 조회 실패: %s" % res.get("problem"))
    for w in res.get("wiki") or []:
        if w.get("topic") == topic:
            return str(w.get("content") or "")
    return ""


def wiki_save(cfg, content, topic=REQ_TOPIC):
    res = room_post(cfg, {"action": "save_wiki", "topic": topic, "content": content[:20000]})
    if not isinstance(res, dict) or res.get("problem"):
        raise RuntimeError("wiki 저장 실패: %s" % (res or {}).get("problem"))
    return True


def fetch_artifact(cfg, aid):
    res = room_post(cfg, {"action": "artifacts"})
    for a in (res or {}).get("artifacts") or []:
        if a.get("id") == aid:
            return str(a.get("content") or "")
    return ""


# ── 요청 파싱 · 페이로드 검증 ───────────────────────────────────────────
class PayloadError(ValueError):
    pass


def safe_media_relpath(raw):
    """media/ 안 상대경로만 허용해 정규화(media/ 접두 제거) — 아니면 None."""
    s = str(raw or "").replace("\\", "/").strip()
    if not s or "\x00" in s:
        return None
    if s.startswith("/") or re.match(r"^[A-Za-z]:", s):
        return None
    parts = [p for p in s.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return None
    if parts[0].lower() == "media":
        parts = parts[1:]
    if not parts or any(p.startswith(".") for p in parts):
        return None
    rel = "/".join(parts)
    if not rel.lower().endswith(IMAGE_EXTS):
        return None
    return rel


def media_file_for(block):
    """image 블록 → BRIDGE_DIR/media 내부의 실제 파일 Path(없거나 탈출이면 None)."""
    rel = safe_media_relpath(block.get("path"))
    if not rel:
        return None
    try:
        root = MEDIA_DIR.resolve()
        target = (root / rel).resolve()
        target.relative_to(root)
    except Exception:
        return None
    return target if target.is_file() else None


def _download_image(url, dest_dir=None, timeout=25):
    """image.url(https) → media/_url_cache 에 내려받아 Path 반환."""
    import urllib.request
    dest_dir = dest_dir or (MEDIA_DIR / "_url_cache")
    req = urllib.request.Request(url, headers={"User-Agent": "naver-draft-bridge/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(IMAGE_MAX_BYTES + 1)
        ctype = (resp.headers.get("Content-Type") or "").lower()
    if len(data) > IMAGE_MAX_BYTES:
        raise ValueError("이미지가 상한(%.0fMB)을 넘습니다" % (IMAGE_MAX_BYTES / 1048576.0))
    ext = ".png" if "png" in ctype else (".webp" if "webp" in ctype else ".jpg")
    dest_dir.mkdir(parents=True, exist_ok=True)
    p = dest_dir / (hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ext)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(str(tmp), str(p))
    return p


def prepare_image_sources(blocks):
    """image 블록마다 실제 파일 경로(block['_abs']) 준비. 반환 (ok, err)."""
    for b in blocks:
        if (b.get("type") or "").lower() != "image":
            continue
        f = media_file_for(b) if b.get("path") else None
        if f is None and b.get("url"):
            try:
                f = _download_image(b["url"])
            except Exception as exc:
                return False, "IMAGE_DOWNLOAD_FAILED (%s: %s)" % (str(b.get("url") or "")[:60], str(exc)[:80])
        if f is None:
            return False, "IMAGE_NOT_FOUND (%s)" % str(b.get("path") or b.get("url") or "?")[:100]
        try:
            if f.stat().st_size > IMAGE_MAX_BYTES:
                return False, "IMAGE_TOO_LARGE (%s)" % f.name[:80]
        except OSError:
            return False, "IMAGE_NOT_FOUND (%s)" % f.name[:80]
        b["_abs"] = str(f)
    return True, ""


def decode_image_data_url(data_url):
    """data:image/...;base64,... → bytes(실패 None)."""
    if not isinstance(data_url, str) or not data_url.startswith("data:image/"):
        return None
    try:
        head, b64 = data_url.split(",", 1)
        if ";base64" not in head:
            return None
        return base64.b64decode(b64, validate=False)
    except Exception:
        return None


def save_media_bytes(rel, data):
    """media/<rel> 로 원자적 저장. 성공 시 Path, 실패 None."""
    if not rel or not data:
        return None
    try:
        root = MEDIA_DIR.resolve()
        root.mkdir(parents=True, exist_ok=True)
        target = (root / rel).resolve()
        target.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(str(tmp), str(target))
        return target
    except Exception:
        return None


def process_media_messages(cfg, st):
    """방 최근 메시지의 `[미디어전달] <상대경로>` + image(data URL) 를 media/ 로 저장."""
    res = room_post(cfg, {"action": "read"})
    rows = (res or {}).get("recent") or []
    handled = st.setdefault("media_handled", {})
    changed = False
    acks = []
    for m in rows:
        num = m.get("num")
        content = str(m.get("content") or "").strip()
        img = m.get("image")
        if not num or not img or not content.startswith(MEDIA_TAG):
            continue
        key = str(num)
        if key in handled:
            continue
        rel_raw = content[len(MEDIA_TAG):].strip().splitlines()[0].strip() if content else ""
        rel = safe_media_relpath(rel_raw)
        if not rel:
            handled[key] = {"error": "BAD_PATH", "at": time.time()}
            changed = True
            log("미디어 메시지 #%s 경로 무시: %r", num, rel_raw[:80])
            continue
        data = decode_image_data_url(img)
        if not data or len(data) > IMAGE_MAX_BYTES:
            handled[key] = {"error": "BAD_IMAGE", "at": time.time()}
            changed = True
            log("미디어 메시지 #%s 이미지 디코드 실패", num)
            continue
        target = save_media_bytes(rel, data)
        if target is None:
            handled[key] = {"error": "SAVE_FAILED", "at": time.time()}
            changed = True
            log("미디어 메시지 #%s 저장 실패: %s", num, rel)
            continue
        sha16 = hashlib.sha256(data).hexdigest()[:16]
        handled[key] = {"path": "media/" + rel, "bytes": len(data), "sha16": sha16, "at": time.time()}
        changed = True
        acks.append("MEDIA_SAVED num=%s path=media/%s bytes=%d sha16=%s" % (num, rel, len(data), sha16))
        log("미디어 저장: #%s → media/%s (%d bytes, sha %s)", num, rel, len(data), sha16)
    if len(handled) > MAX_HANDLED:
        keep = sorted(handled.items(), key=lambda kv: kv[1].get("at") or 0)[-MAX_HANDLED:]
        st["media_handled"] = dict(keep)
    if changed:
        save_state(st)
    if acks:
        try:
            prev = wiki_get(cfg, MEDIA_ACK_TOPIC)
        except Exception:
            prev = ""
        lines = [l for l in (prev or "").splitlines() if l.strip()]
        lines.extend(acks)
        try:
            wiki_save(cfg, "\n".join(lines)[-20000:], topic=MEDIA_ACK_TOPIC)
        except Exception as exc:
            log("미디어 ack 기록 실패: %s", exc)
    return len(acks)


def parse_request(raw):
    """위키 `_naver_req` 원문 → {'req_id','payload','artifact_id'} 또는 None(처리 대상 아님)."""
    raw = (raw or "").strip()
    if not raw or raw.startswith("DONE:"):
        return None
    obj = None
    try:
        obj = json.loads(raw)
    except Exception:
        obj = None
    if isinstance(obj, dict) and "blocks" in obj and "title" in obj:
        rid = str(obj.get("req_id") or "").strip() or ("auto-" + secrets.token_hex(4))
        return {"req_id": rid, "payload": obj, "artifact_id": None}
    if isinstance(obj, dict):
        aid = obj.get("artifact_id") or obj.get("artifact")
        if aid:
            rid = str(obj.get("req_id") or ("art-" + str(aid))).strip()
            return {"req_id": rid, "payload": None, "artifact_id": str(aid)}
    m = re.match(r"^REQ:(\S+)\s+ART:(\S+)\s*$", raw)
    if m:
        return {"req_id": m.group(1), "payload": None, "artifact_id": m.group(2)}
    m = re.match(r"^REQ:(\S+)\s*$", raw)
    if m:
        return {"req_id": m.group(1), "payload": None, "artifact_id": None}
    return {"req_id": None, "payload": None, "artifact_id": None}


def validate_payload(payload, allowed_blog_ids=None):
    """페이로드 검증 — 문제 없으면 정규화된 dict, 문제 있으면 PayloadError."""
    allowed = list(allowed_blog_ids or DEFAULT_ALLOWED_BLOGS)
    if not isinstance(payload, dict):
        raise PayloadError("payload must be a JSON object")
    blog_id = str(payload.get("blog_id") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,40}", blog_id):
        raise PayloadError("blog_id 형식 오류: %r" % blog_id)
    if blog_id not in allowed:
        raise PayloadError("blog_id not allowed: %s (allowed=%s)" % (blog_id, ",".join(allowed)))
    title = " ".join(str(payload.get("title") or "").split())
    if not title:
        raise PayloadError("title 이 비어 있습니다")
    if len(title) > 120:
        raise PayloadError("title 이 너무 깁니다(%d자 > 120자)" % len(title))
    blocks = payload.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise PayloadError("blocks 가 비어 있습니다")
    total = 0
    image_count = 0
    map_count = 0
    norm_blocks = []
    for i, b in enumerate(blocks):
        if not isinstance(b, dict):
            raise PayloadError("blocks[%d] 가 객체가 아닙니다" % i)
        t = str(b.get("type") or "p").strip().lower()
        if t not in BLOCK_TYPES:
            raise PayloadError("blocks[%d] type 미지원: %s" % (i, t))
        if t in ("blank", "divider"):
            norm_blocks.append({"type": t, "text": ""})
            continue
        if t == "map":
            q = " ".join(str(b.get("query") or b.get("text") or "").split())
            if not q:
                raise PayloadError("blocks[%d] map 에 query 가 필요합니다" % i)
            if len(q) > 120:
                raise PayloadError("blocks[%d] map query 가 너무 깁니다(%d자 > 120자)" % (i, len(q)))
            map_count += 1
            norm_blocks.append({"type": "map", "query": q, "text": ""})
            continue
        if t == "image":
            raw_path = str(b.get("path") or "").strip()
            url = str(b.get("url") or "").strip()
            caption = " ".join(str(b.get("caption") or "").split())[:200]
            if not raw_path and not url:
                raise PayloadError("blocks[%d] image 에 path 또는 url 이 필요합니다" % i)
            rel = ""
            if raw_path:
                rel = safe_media_relpath(raw_path) or ""
                if not rel:
                    raise PayloadError("blocks[%d] image path 는 media/ 안 상대경로(.jpg/.png/.webp)만 허용: %r" % (i, raw_path[:100]))
            if url and not re.match(r"^https://", url, re.I):
                raise PayloadError("blocks[%d] image url 은 https:// 만 허용" % i)
            if len(url) > 1000:
                raise PayloadError("blocks[%d] image url 이 너무 깁니다" % i)
            image_count += 1
            total += len(caption)
            norm_blocks.append({
                "type": "image",
                "path": ("media/" + rel) if rel else "",
                "url": url,
                "caption": caption,
                "text": caption,
            })
            continue
        text = str(b.get("text") or "").strip("\n")
        if not text.strip():
            continue
        total += len(text)
        norm_blocks.append({"type": t, "text": text})
    if total == 0 and image_count == 0:
        raise PayloadError("본문 텍스트가 비어 있습니다")
    if total > MAX_BODY_CHARS:
        raise PayloadError("본문이 너무 깁니다(%d자 > %d자)" % (total, MAX_BODY_CHARS))
    fmt = str(payload.get("format") or "text").strip().lower()
    if fmt not in ("text", "html"):
        fmt = "text"
    raw_tags = payload.get("tags")
    if raw_tags is not None and not isinstance(raw_tags, (list, tuple, str)):
        raise PayloadError("tags 는 목록 또는 문자열이어야 합니다")
    tags = normalize_tags(raw_tags)
    if len(tags) > MAX_TAG_COUNT:
        raise PayloadError("tags 가 너무 많습니다(%d개 > 최대 %d개)" % (len(tags), MAX_TAG_COUNT))
    for t in tags:
        if len(t) > MAX_TAG_CHARS:
            raise PayloadError("tags 항목이 너무 깁니다(%d자 > %d자): %r" % (len(t), MAX_TAG_CHARS, t[:20]))
    category = " ".join(str(payload.get("category") or "").split())
    if len(category) > MAX_CATEGORY_CHARS:
        raise PayloadError("category 가 너무 깁니다(%d자 > %d자)" % (len(category), MAX_CATEGORY_CHARS))
    font_size = normalize_font_size(payload.get("font_size"))
    quote_style = normalize_quote_style(payload.get("quote_style"))
    div_raw = payload.get("divider_style")
    if div_raw in (None, ""):
        div_raw = payload.get("divider")
        if div_raw is True:
            div_raw = "2"   # 구분선 2(가장 긴 선) = 디자인 토큰 line1
    divider_style = normalize_divider_style(div_raw)
    quote_count = sum(1 for b in norm_blocks if quote_style and b.get("type") in ("h2", "quote"))
    divider_count = sum(1 for b in norm_blocks if divider_style and b.get("type") == "divider")
    return {
        "req_id": str(payload.get("req_id") or "").strip(),
        "blog_id": blog_id,
        "title": title,
        "blocks": norm_blocks,
        "format": fmt,
        "category": category,
        "tags": tags,
        "tag_limit_hint": MAX_TAG_COUNT,
        "tag_official_unverified": TAG_UNVERIFIED_OFFICIAL,
        "total_chars": total,
        "image_count": image_count,
        "map_count": map_count,
        "font_size": font_size,
        "quote_style": quote_style,
        "divider_style": divider_style,
        "quote_count": quote_count,
        "divider_count": divider_count,
        "probe_publish_panel": bool(payload.get("probe_publish_panel")),
        "verify_reopen_meta": bool(payload.get("verify_reopen_meta", True)),
    }


def blocks_text(blocks):
    """블록 → 줄 목록(빈 줄·구분선·지도는 '', image 는 caption 또는 '')."""
    out = []
    for b in blocks:
        t = b.get("type") or "p"
        if t in ("blank", "divider", "map"):
            out.append("")
        elif t == "image":
            out.append("" if b.get("_caption_failed") else str(b.get("caption") or "").strip("\n"))
        else:
            out.append(str(b.get("text") or "").strip("\n"))
    return out


def split_render_ops(blocks, opts=None):
    """v3 렌더 순서 → [('text', [블록...]) | ('quote', b) | ('divider', b) | ('image', b) | ('map', b)].

    opts 의 quote_style/divider_style 이 켜져 있을 때만 h2·quote → quote, divider → divider 로 분리한다.
    꺼져 있으면 v1/v2 처럼 텍스트 묶음으로 남긴다(하위 호환).
    """
    opts = opts or {}
    q_on = bool(opts.get("quote_style"))
    d_on = bool(opts.get("divider_style"))
    ops = []
    cur = []

    def flush():
        if cur:
            ops.append(("text", list(cur)))
            del cur[:]

    for b in blocks:
        t = (b.get("type") or "p").lower()
        if t == "image":
            flush()
            ops.append(("image", b))
        elif t == "map":
            flush()
            ops.append(("map", b))
        elif t == "divider" and d_on:
            flush()
            ops.append(("divider", b))
        elif t in ("h2", "quote") and q_on:
            flush()
            ops.append(("quote", b))
        else:
            cur.append(b)
    flush()
    return ops


def split_block_segments(blocks):
    """blocks → [('text', [블록...]) | ('image', 블록)] — 문서 순서 유지."""
    segs = []
    cur = []
    for b in blocks:
        if (b.get("type") or "p").lower() == "image":
            if cur:
                segs.append(("text", cur))
                cur = []
            segs.append(("image", b))
        else:
            cur.append(b)
    if cur:
        segs.append(("text", cur))
    return segs


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def blocks_html(blocks):
    """블록 → 붙여넣기용 HTML (v2 서식 모드). h2=소제목, quote=인용구, bullet=목록."""
    parts = []
    for b in blocks:
        t = (b.get("type") or "p").lower()
        if t == "image":
            continue
        if t in ("blank", "divider"):
            parts.append("<p><br></p>")
            continue
        s = _esc(str(b.get("text") or "").strip("\n"))
        if not s:
            continue
        if t in ("h2", "h3"):
            parts.append("<p><br></p><h2>%s</h2>" % s)
        elif t == "quote":
            parts.append("<blockquote><p>%s</p></blockquote>" % s)
        elif t in ("bullet", "li"):
            parts.append("<ul><li>%s</li></ul>" % s)
        else:
            parts.append("<p>%s</p>" % s)
    return "".join(parts)


def _norm(s):
    return re.sub(r"\s+", "", re.sub(r"[\u200b\u200c\u200d\ufeff]", "", s or ""))


def expected_norm_text(title, blocks):
    return _norm(title + "".join(blocks_text(blocks)))


# ── 클릭 안전 가드 ──────────────────────────────────────────────────────
class UnsafeClick(RuntimeError):
    pass


def element_fingerprint(loc):
    try:
        return loc.evaluate(
            "e => [(e.innerText||'').trim(), e.getAttribute('aria-label')||'', e.getAttribute('title')||'',"
            " String(e.className||'')].join(' | ')"
        ) or ""
    except Exception:
        try:
            return (loc.inner_text(timeout=1000) or "").strip()
        except Exception:
            return ""


def _is_final_publish_meta(meta):
    """최종 발행 버튼 메타 판정: data-testid=seOnePublishBtn · data-click-area가 tpb*i.publish (v3.2)."""
    if not isinstance(meta, dict):
        return False
    return (str(meta.get("tid") or "") == "seOnePublishBtn"
            or bool(re.match(r"^tpb.*i\.publish$", str(meta.get("ca") or ""))))


def _is_final_publish_element(loc):
    """최종 발행 후보 요소 하드 차단 판정 — 어떤 경로로도 클릭 금지(v3.2)."""
    try:
        return bool(loc.evaluate(r"""e => {
            const ca = e.getAttribute('data-click-area') || '';
            const tid = e.getAttribute('data-testid') || '';
            if (tid === 'seOnePublishBtn') return true;
            if (/^tpb.*i\.publish$/.test(ca)) return true;
            return false;
        }"""))
    except Exception:
        return False


def safe_click(loc, what="element"):
    """발행·publish 가 들어간 요소는 절대 클릭하지 않는다. (v3.2: 최종 발행 셀렉터 하드 차단 추가)"""
    fp = element_fingerprint(loc)
    low = fp.lower()
    if any(w in fp for w in ("발행",)) or "publish" in low:
        raise UnsafeClick("금지 버튼 클릭 차단(%s): %s" % (what, fp[:120]))
    if _is_final_publish_element(loc):
        raise UnsafeClick("최종 발행 버튼 하드 차단(%s): %s" % (what, fp[:120]))
    loc.click()


# ── 브라우저 단계 ───────────────────────────────────────────────────────
PAGE_TIMEOUT_MS = 20000
LOGIN_URL_MARKS = ("nid.naver.com", "nidlogin")
CAPTCHA_TEXT_MARKS = ("자동입력 방지", "보안문자")
CAPTCHA_SELECTOR = "iframe[src*='captcha'], .captcha, #captcha, img[src*='captcha'], img[alt*='캡차']"


def _shot(page, tag):
    try:
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", tag)[:60]
        p = SHOTS_DIR / ("%s_%s.png" % (safe, datetime.now().strftime("%Y%m%d-%H%M%S")))
        page.screenshot(path=str(p), full_page=False)
        return p.name
    except Exception as exc:
        log("스크린샷 실패: %s", exc)
        return ""


def detect_login_or_captcha(page):
    url = page.url or ""
    if any(m in url for m in LOGIN_URL_MARKS):
        return "LOGIN_REQUIRED"
    try:
        if page.locator("form#frmNIDLogin, input#id, input#pw").count() > 0:
            return "LOGIN_REQUIRED"
    except Exception:
        pass
    try:
        if page.locator(CAPTCHA_SELECTOR).count() > 0:
            return "CAPTCHA"
    except Exception:
        pass
    try:
        body = page.evaluate("() => document.body ? (document.body.innerText || '').slice(0, 4000) : ''") or ""
    except Exception:
        body = ""
    if any(k in body for k in CAPTCHA_TEXT_MARKS) or "captcha" in body.lower():
        return "CAPTCHA"
    return ""


def frame_has_editor(fr):
    try:
        return fr.locator(SEL_TITLE_PARA).count() > 0
    except Exception:
        return False


def wait_editor(page, timeout_s=25):
    """제목 문단(.se-documentTitle .se-text-paragraph)이 있는 프레임 반환(없으면 None)."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for fr in page.frames:
            if frame_has_editor(fr):
                return fr
        page.wait_for_timeout(500)
    return None


def dismiss_autosave_popup(frame, page):
    """이전 자동저장 이어쓰기 팝업은 취소(새 글로 시작 — 기존 임시저장과 섞이지 않게)."""
    for root in (frame, page):
        try:
            loc = root.locator(SEL_AUTOSAVE_CANCEL)
            if loc.count() > 0:
                safe_click(loc.first, "autosave-cancel")
                page.wait_for_timeout(600)
                return True
        except UnsafeClick:
            raise
        except Exception:
            continue
    return False


def fill_title(frame, page, title):
    loc = frame.locator(SEL_TITLE_PARA).first
    safe_click(loc, "title")
    page.wait_for_timeout(250)
    page.keyboard.press("%s+A" % CTRL)
    page.keyboard.press("Backspace")
    page.wait_for_timeout(120)
    page.keyboard.insert_text(title)
    page.wait_for_timeout(350)


def find_body_para(frame):
    for sel in (SEL_BODY_PARA, SEL_CONTENT + " .se-text-paragraph", ".se-text-paragraph"):
        try:
            loc = frame.locator(sel)
            if loc.count() > 0:
                return loc.first
        except Exception:
            continue
    return None


def fill_body_text(frame, page, lines):
    """v1 기본 — 본문을 문단 단위로 입력(줄바꿈 = Enter)."""
    body = find_body_para(frame)
    if body is not None:
        safe_click(body, "body-first-para")
    else:
        safe_click(frame.locator(SEL_CONTENT).first, "content")
    page.wait_for_timeout(250)
    page.keyboard.press("%s+A" % CTRL)
    page.keyboard.press("Backspace")
    page.wait_for_timeout(150)
    for i, line in enumerate(lines):
        if line:
            page.keyboard.insert_text(line)
            page.wait_for_timeout(40)
        if i < len(lines) - 1:
            page.keyboard.press("Enter")
            page.wait_for_timeout(70)
    page.wait_for_timeout(700)


def _paste_html_blocks(ctx, frame, page, blocks):
    """텍스트 블록 묶음 → HTML 클립보드 붙여넣기(현재 커서 자리)."""
    html = blocks_html(blocks)
    text = "\n\n".join([l for l in blocks_text(blocks) if l])
    try:
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://blog.naver.com")
    except Exception as exc:
        log("클립보드 권한 부여 실패(계속 시도): %s", exc)
    frame.evaluate(
        """async (p) => {
            await navigator.clipboard.write([new ClipboardItem({
                "text/html": new Blob([p.html], {type: "text/html"}),
                "text/plain": new Blob([p.text], {type: "text/plain"})
            })]);
        }""",
        {"html": html, "text": text},
    )
    page.keyboard.press("%s+V" % CTRL)
    page.wait_for_timeout(1400)


def fill_body_html(ctx, frame, page, blocks):
    """v2 서식 모드 — HTML 클립보드 붙여넣기(h2 소제목·blockquote 인용구·ul 목록)."""
    body = find_body_para(frame)
    if body is not None:
        safe_click(body, "body-first-para")
    else:
        safe_click(frame.locator(SEL_CONTENT).first, "content")
    page.wait_for_timeout(250)
    page.keyboard.press("%s+A" % CTRL)
    page.keyboard.press("Backspace")
    page.wait_for_timeout(150)
    _paste_html_blocks(ctx, frame, page, blocks)
    page.wait_for_timeout(400)


# ── v2 사진 삽입 ────────────────────────────────────────────────────────
class ImageInsertError(RuntimeError):
    pass


def _count_editor_images(frame):
    """에디터에 올라간(또는 업로드 중인) 사진 요소 개수."""
    try:
        n = frame.evaluate(
            """() => {
                const sels = ['img.se-image-resource', '.se-component-image img', '.se-image-resource'];
                for (const s of sels) { const n = document.querySelectorAll(s).length; if (n > 0) return n; }
                return 0;
            }"""
        )
        return int(n or 0)
    except Exception:
        return 0


def _editor_images_loaded(frame):
    try:
        return bool(frame.evaluate(
            """() => {
                const imgs = Array.from(document.querySelectorAll('img.se-image-resource, .se-component-image img'));
                return imgs.every(im => im.complete && (im.naturalWidth || im.width || 0) > 0);
            }"""
        ))
    except Exception:
        return True


def _wait_image_count(frame, target, timeout_s=IMAGE_UPLOAD_WAIT_S):
    deadline = time.time() + timeout_s
    last = 0
    while time.time() < deadline:
        last = _count_editor_images(frame)
        if last >= target and _editor_images_loaded(frame):
            return last
        frame.wait_for_timeout(400)
    return _count_editor_images(frame)


def _image_toolbar_button(frame):
    for sel in (
        'button[data-name="image"]',
        "button.se-image-toolbar-button",
        'button[aria-label="사진"]',
        'button[aria-label="사진 첨부"]',
        'button[title="사진"]',
    ):
        try:
            loc = frame.locator(sel)
            if loc.count() > 0:
                return loc.first
        except Exception:
            continue
    for rx in (r"^\s*사진\s*$", r"사진\s*첨부", r"이미지\s*첨부"):
        try:
            loc = frame.get_by_role("button", name=re.compile(rx))
            if loc.count() > 0:
                return loc.first
        except Exception:
            continue
    return None


def _file_input_candidates(frame):
    out = []
    for sel in ('input[type="file"][accept*="image"]', 'input[type="file"]'):
        try:
            loc = frame.locator(sel)
            for i in range(loc.count()):
                out.append(loc.nth(i))
        except Exception:
            continue
        if out:
            break
    return out


def _click_menu_to_chooser(frame, page):
    """사진 버튼 클릭 뒤 뜨는 '내 PC/파일 선택' 메뉴·버튼을 눌러 파일 선택창을 연다."""
    patterns = (r"내\s*PC", r"내\s*컴퓨터", r"PC에서", r"파일\s*선택", r"사진\s*첨부", r"사진\s*선택", r"이미지\s*첨부", r"첨부하기")
    for root in (frame, page):
        for rx in patterns:
            for role in ("menuitem", "button", "link"):
                try:
                    loc = root.get_by_role(role, name=re.compile(rx))
                    cnt = min(loc.count(), 4)
                except Exception:
                    continue
                for i in range(cnt):
                    cand = loc.nth(i)
                    try:
                        with page.expect_file_chooser(timeout=4000) as fci:
                            safe_click(cand, "image-option")
                        return fci.value
                    except UnsafeClick:
                        raise
                    except Exception:
                        continue
    return None


def insert_image(ctx, frame, page, img_block, img_index):
    """image 블록 1장을 현재 커서 자리에 삽입. 반환 (ok, detail)."""
    abs_path = str(img_block.get("_abs") or "")
    if not abs_path:
        return False, "IMAGE_PATH_MISSING"
    before = _count_editor_images(frame)
    target = before + 1

    def wait_uploaded():
        got = _wait_image_count(frame, target)
        if got >= target:
            return True
        log("사진 개수 증가 미확인(%d→%d, 기대 %d)", before, got, target)
        return False

    # 1) 숨은 file input 이 이미 있으면 바로 set_input_files
    for inp in _file_input_candidates(frame):
        try:
            inp.set_input_files(abs_path)
        except Exception as exc:
            log("file input 직접 설정 실패: %s", str(exc)[:100])
            continue
        if wait_uploaded():
            return True, "file-input"
    # 2) 사진 툴바 버튼 → 파일 선택창
    btn = _image_toolbar_button(frame)
    if btn is not None:
        try:
            with page.expect_file_chooser(timeout=5000) as fci:
                safe_click(btn, "image-toolbar")
            fci.value.set_files(abs_path)
            if wait_uploaded():
                return True, "toolbar-chooser"
        except UnsafeClick:
            raise
        except Exception as exc:
            log("툴바 파일선택창 실패(%s) — 메뉴/다이얼로그 탐색", str(exc)[:100])
            fc = _click_menu_to_chooser(frame, page)
            if fc is not None:
                try:
                    fc.set_files(abs_path)
                    if wait_uploaded():
                        return True, "menu-chooser"
                except Exception as exc2:
                    log("메뉴 파일선택창 set_files 실패: %s", str(exc2)[:100])
            for inp in _file_input_candidates(frame):
                try:
                    inp.set_input_files(abs_path)
                    if wait_uploaded():
                        return True, "dialog-file-input"
                except Exception:
                    continue
    return False, "사진 업로드 실패(기대 %d장, 실제 %d장)" % (target, _count_editor_images(frame))


# ── v3 서식(글자 크기·버티컬 인용구·구분선 2·장소 지도) ─────────────────
# 셀렉터·흐름 근거(실측 기록):
#  - 글자 크기: button.se-font-size-code-toolbar-button → 옵션 data-value='fs16' (발행 HTML span class se-fs-fs16)
#  - 인용구: 문서 툴바 '인용구' 옆 화살표(se-document-toolbar-select-option-button) → '인용구 2'(버티컬 라인,
#            se-toolbar-option-insert-quotation-quotation_line-button, data-value='quotation_line')
#            → 발행 HTML .se-component.se-quotation.se-l-quotation_line
#  - 구분선: 문서 툴바 '구분선' 화살표 → '구분선 2'(가장 긴 선, se-toolbar-option-insert-horizontal-line-line1-button,
#            data-value='line1') → 발행 HTML .se-component.se-horizontalLine.se-l-line1
#  - 장소: button.se-map-toolbar-button → div.se-popup-placesMap → 검색어 입력·Enter →
#          li.se-place-map-search-result-item hover → .se-place-map-search-add-button-text(+추가) → button.se-popup-button-confirm
#          → .se-component.se-placesMap


def _count_sel(frame, sel):
    try:
        return int(frame.evaluate("(s) => document.querySelectorAll(s).length", sel) or 0)
    except Exception:
        return 0


def _frame_offset(frame):
    """iframe 내부 JS 좌표(getBoundingClientRect) → page.mouse 용 메인 프레임 좌표 보정."""
    try:
        if frame.parent_frame is None:
            return 0.0, 0.0
        fe = frame.frame_element()
        box = fe.bounding_box()
        if box:
            return float(box["x"]), float(box["y"])
    except Exception:
        pass
    return 0.0, 0.0


def _cursor_state(frame):
    """현재 캐럿이 본문 텍스트 문단 안인지 / 인용구 안인지 / 빈 문단인지."""
    try:
        return frame.evaluate(r"""() => {
            const sel = window.getSelection();
            if (!sel || !sel.rangeCount) return {inText: false, inQuote: false, empty: false};
            let n = sel.anchorNode;
            if (n && n.nodeType === 3) n = n.parentElement;
            if (!n || !n.closest) return {inText: false, inQuote: false, empty: false};
            const q = n.closest('.se-component.se-quotation');
            const t = n.closest('.se-component.se-text');
            let empty = false;
            if (t) {
                const p = n.closest('.se-text-paragraph');
                empty = !!p && !(p.innerText || '').replace(/[\s\u200b]/g, '');
            }
            return {inText: !!t, inQuote: !!q, empty: !!empty};
        }""") or {}
    except Exception:
        return {}


def _cursor_outside_quote(frame):
    try:
        return bool(frame.evaluate(r"""() => {
            const sel = window.getSelection();
            if (!sel || !sel.rangeCount) return true;
            let n = sel.anchorNode;
            if (n && n.nodeType === 3) n = n.parentElement;
            if (!n || !n.closest) return true;
            return !n.closest('.se-component.se-quotation');
        }"""))
    except Exception:
        return True


def _wait_sel_count(frame, sel, target, timeout_s=4.0, step_ms=250):
    deadline = time.time() + timeout_s
    n = _count_sel(frame, sel)
    while time.time() < deadline:
        if n >= target:
            return n
        try:
            frame.wait_for_timeout(step_ms)
        except Exception:
            time.sleep(step_ms / 1000.0)
        n = _count_sel(frame, sel)
    return n


def _open_doc_toolbar_dropdown(frame, page, kind):
    """문서 툴바의 인용구·구분선 '선택' 화살표를 열어 스타일 드롭다운을 연다. kind: quotation|horizontal-line."""
    prefix = "se-insert-quotation-" if kind == "quotation" else "se-insert-horizontal-line-"
    js = r"""(prefix) => {
        const vis = el => el && el.offsetParent !== null && el.getClientRects().length > 0;
        const mains = [...document.querySelectorAll('button[class*="' + prefix + '"]')].filter(vis);
        const good = []; const weak = [];
        for (const m of mains) {
            const sib = m.nextElementSibling;
            if (sib && sib.tagName === 'BUTTON' && /select-option/.test(String(sib.className || ''))) good.push(sib);
            const wrap = m.parentElement;
            if (wrap) wrap.querySelectorAll('button.se-document-toolbar-select-option-button').forEach(b => weak.push(b));
        }
        const uniq = [...new Set(good.concat(weak))].filter(vis);
        if (uniq.length) { uniq[0].click(); return 'ok-sibling'; }
        return '';
    }"""
    try:
        r = str(frame.evaluate(js, prefix) or "")
    except Exception as exc:
        log("드롭다운 열기 예외(%s): %s", kind, str(exc)[:100])
        r = ""
    if r:
        page.wait_for_timeout(450)
        return r
    name_rx = r"인용구\s*선택" if kind == "quotation" else r"구분선\s*선택"
    try:
        loc = frame.get_by_role("button", name=re.compile(name_rx))
        if loc.count() > 0:
            loc.first.click(timeout=3000)
            page.wait_for_timeout(450)
            return "ok-role"
    except UnsafeClick:
        raise
    except Exception as exc:
        log("드롭다운 role 클릭 실패(%s): %s", kind, str(exc)[:100])
    return ""


def _click_style_option(frame, page, selectors, data_value=None, text_label=None):
    """열린 드롭다운/속성 막대에서 보이는 스타일 옵션 버튼 1개를 클릭(JS click). 반환: 성공 문자열 or ''."""
    js = r"""({sels, dv, txt}) => {
        const vis = el => el && el.offsetParent !== null && el.getClientRects().length > 0;
        const seen = new Set(); const cands = [];
        const add = e => { if (e && !seen.has(e)) { seen.add(e); cands.push(e); } };
        for (const s of sels) { try { document.querySelectorAll(s).forEach(add); } catch (e) {} }
        if (dv) { try { document.querySelectorAll('button[data-value="' + dv + '"]').forEach(add); } catch (e) {} }
        for (const b of cands) {
            if (!vis(b)) continue;
            b.click();
            return 'ok ' + String(b.className || '').slice(0, 80);
        }
        if (txt) {
            for (const b of document.querySelectorAll('button')) {
                if (!vis(b)) continue;
                const t = (b.innerText || '').trim().split('\n')[0].trim();
                if (t === txt) { b.click(); return 'ok-text ' + t; }
            }
        }
        return '';
    }"""
    try:
        return str(frame.evaluate(js, {"sels": list(selectors or []), "dv": data_value or "", "txt": text_label or ""}) or "")
    except Exception as exc:
        log("스타일 옵션 클릭 예외: %s", str(exc)[:120])
        return ""


def _click_main_toolbar_button(frame, page, class_prefix):
    js = r"""(prefix) => {
        const vis = el => el && el.offsetParent !== null && el.getClientRects().length > 0;
        const l = [...document.querySelectorAll('button[class*="' + prefix + '"]')].filter(vis);
        if (!l.length) return '';
        l[0].click();
        return 'ok ' + String(l[0].className || '').slice(0, 80);
    }"""
    try:
        return str(frame.evaluate(js, class_prefix) or "")
    except Exception:
        return ""


def _quote_option_selectors(token):
    sels = []
    if token == "default":
        sels += [
            "button.se-toolbar-option-insert-quotation-default-button",
            "button[data-name='quotation'][data-value='default']",
            "button[data-name='quotation-layout'][data-value='default']",
        ]
    else:
        sels += [
            "button.se-toolbar-option-insert-quotation-%s-button" % token,
            "button[data-name='quotation'][data-value='%s']" % token,
            "button[data-name='quotation-layout'][data-value='%s']" % token,
            "button.se-insert-menu-sub-panel-button-quotation-%s" % token,
        ]
    sels.append("button.se-toolbar-option-icon-button[data-value='%s']" % token)
    return sels


def _divider_option_selectors(token):
    sels = []
    if token == "default":
        sels += [
            "button.se-toolbar-option-insert-horizontal-line-default-button",
            "button[data-name='horizontal-line'][data-value='default']",
        ]
    else:
        sels += [
            "button.se-toolbar-option-insert-horizontal-line-%s-button" % token,
            "button[data-name='horizontal-line'][data-value='%s']" % token,
            "button.se-insert-menu-sub-panel-button-horizontalLine-%s" % token,
        ]
    sels.append("button.se-toolbar-option-icon-button[data-value='%s']" % token)
    return sels


def _fix_component_style(frame, page, sel, idx, token, extra_sels, text_label=None):
    """방금 만든 컴포넌트의 스타일이 원하는 토큰이 아니면 속성 막대 버튼 → (최후) className 패치."""
    want = "se-l-" + token
    comp = frame.locator(sel).nth(idx)
    try:
        comp.scroll_into_view_if_needed(timeout=2000)
        safe_click(comp, "select-for-style")
        page.wait_for_timeout(450)
    except UnsafeClick:
        raise
    except Exception as exc:
        log("컴포넌트 선택 클릭 실패: %s", str(exc)[:80])
    picked = _click_style_option(frame, page, extra_sels or [], data_value=token, text_label=text_label)
    if picked:
        page.wait_for_timeout(350)
        try:
            if want in (comp.get_attribute("class") or ""):
                return True
        except Exception:
            pass
    # 최후 폴백 — className 만 교체(appblog 실측 방식, 이벤트 dispatch 안 함)
    try:
        res = frame.evaluate(r"""({sel, idx, token}) => {
            const el = [...document.querySelectorAll(sel)][idx];
            if (!el) return '';
            const cls = 'se-l-' + token;
            const fix = (x) => {
                let c = String(x.className || '');
                if (/se-l-[A-Za-z0-9_]+/.test(c)) c = c.replace(/se-l-[A-Za-z0-9_]+/g, cls);
                else c = (c.trim() + ' ' + cls).trim();
                x.className = c;
            };
            fix(el);
            el.querySelectorAll('.se-section').forEach(fix);
            return el.className;
        }""", {"sel": sel, "idx": idx, "token": token}) or ""
        log("스타일 className 폴백 적용: %s", str(res)[:90])
    except Exception as exc:
        log("className 폴백 실패: %s", str(exc)[:80])
    return False


def _exit_quote_to_below(frame, page, idx):
    """인용구 밖(바로 아래 본문 문단)으로 캐럿을 옮긴다. 성공 여부 반환."""
    if _cursor_outside_quote(frame):
        return True
    # 1) 인용구 다음 .se-component.se-text 문단 클릭
    try:
        hit = str(frame.evaluate(r"""(idx) => {
            const q = document.querySelectorAll('.se-component.se-quotation')[idx];
            if (!q) return '';
            let s = q.nextElementSibling;
            while (s && !(s.classList.contains('se-component') && s.classList.contains('se-text'))) s = s.nextElementSibling;
            if (!s) return '';
            const p = s.querySelector('.se-text-paragraph');
            if (!p) return '';
            p.setAttribute('data-v3-next', '1');
            return 'sibling';
        }""", idx) or "")
    except Exception:
        hit = ""
    if hit:
        try:
            loc = frame.locator('[data-v3-next="1"]').first
            loc.scroll_into_view_if_needed(timeout=2000)
            safe_click(loc, "after-quote-text")
            page.wait_for_timeout(150)
            page.keyboard.press("%s+End" % CTRL)
            page.wait_for_timeout(120)
        except UnsafeClick:
            raise
        except Exception as exc:
            log("인용구 다음 문단 클릭 실패: %s", str(exc)[:80])
        try:
            frame.evaluate("() => document.querySelectorAll('[data-v3-next]').forEach(e => e.removeAttribute('data-v3-next'))")
        except Exception:
            pass
        if _cursor_outside_quote(frame):
            return True
    # 2) 캔버스 하단('본문 추가') 클릭
    try:
        cb = frame.locator("div.se-canvas-bottom").first
        if cb.count() > 0:
            cb.click(force=True)
            page.wait_for_timeout(200)
            page.keyboard.press("%s+End" % CTRL)
            page.wait_for_timeout(120)
            if _cursor_outside_quote(frame):
                return True
    except UnsafeClick:
        raise
    except Exception as exc:
        log("인용구 탈출 canvas-bottom 실패: %s", str(exc)[:80])
    # 3) 키보드
    for _ in range(4):
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(60)
    page.keyboard.press("End")
    page.wait_for_timeout(120)
    if _cursor_outside_quote(frame):
        return True
    # 4) 인용구 박스 아래쪽 마우스 클릭
    try:
        box = frame.locator(".se-component.se-quotation").nth(idx).bounding_box()
        if box:
            page.mouse.click(box["x"] + box["width"] / 2.0, box["y"] + box["height"] + 18)
            page.wait_for_timeout(200)
            page.keyboard.press("%s+End" % CTRL)
            if _cursor_outside_quote(frame):
                return True
    except Exception:
        pass
    return _cursor_outside_quote(frame)


def ensure_cursor_ready(frame, page, label=""):
    """다음 컴포넌트(인용구·구분선·장소) 삽입 전 캐럿이 본문 빈 문단 안에 있도록 보장.

    문서 툴바의 인용구·구분선은 현재 문단을 변환할 수 있으므로,
    반드시 '비어 있는' 텍스트 문단에 캐럿이 있도록 만든다.
    """
    st = _cursor_state(frame)
    if st.get("inText") and not st.get("inQuote"):
        if st.get("empty"):
            return True
        try:
            page.keyboard.press("%s+End" % CTRL)
            page.wait_for_timeout(80)
            page.keyboard.press("Enter")
            page.wait_for_timeout(120)
        except Exception:
            pass
        st = _cursor_state(frame)
        if st.get("inText") and st.get("empty"):
            return True
    try:
        cb = frame.locator("div.se-canvas-bottom").first
        if cb.count() > 0:
            cb.click(force=True)
            page.wait_for_timeout(200)
            page.keyboard.press("%s+End" % CTRL)
            page.wait_for_timeout(120)
            st = _cursor_state(frame)
            if st.get("inText"):
                return True
    except UnsafeClick:
        raise
    except Exception as exc:
        log("ensure_cursor(%s) canvas-bottom 실패: %s", label, str(exc)[:80])
    for _ in range(4):
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(60)
    page.keyboard.press("End")
    page.wait_for_timeout(100)
    st = _cursor_state(frame)
    if st.get("inText"):
        return True
    try:
        paras = frame.locator(SEL_BODY_PARA)
        n = paras.count()
        if n > 0:
            paras.nth(n - 1).click()
            page.wait_for_timeout(150)
            page.keyboard.press("%s+End" % CTRL)
            return bool(_cursor_state(frame).get("inText"))
    except Exception as exc:
        log("ensure_cursor(%s) 마지막 문단 클릭 실패: %s", label, str(exc)[:80])
    return bool(_cursor_state(frame).get("inText"))


def insert_quote_block(frame, page, text, token="quotation_line"):
    """버티컬 인용구(quotation_line) 1개를 커서 자리에 삽입·텍스트 입력 후 인용구 밖으로 이동."""
    sel_q = ".se-component.se-quotation"
    before = _count_sel(frame, sel_q)
    opened = _open_doc_toolbar_dropdown(frame, page, "quotation")
    picked = ""
    if opened:
        picked = _click_style_option(
            frame, page, _quote_option_selectors(token), data_value=token,
            text_label=("인용구 2" if token == "quotation_line" else None),
        )
    if not picked:
        log("인용구 드롭다운 옵션 실패 — 기본 인용구 버튼 폴백")
        _click_main_toolbar_button(frame, page, "se-insert-quotation-")
    got = _wait_sel_count(frame, sel_q, before + 1, 4.0)
    if got < before + 1:
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        return False, "NO_NEW_QUOTE (before=%d got=%d)" % (before, got)
    q_loc = frame.locator(sel_q).nth(before)
    try:
        q_loc.scroll_into_view_if_needed(timeout=3000)
    except Exception:
        pass
    want = "se-l-" + token
    cls = ""
    try:
        cls = q_loc.get_attribute("class") or ""
    except Exception:
        pass
    if token != "default" and want not in cls:
        _fix_component_style(
            frame, page, sel_q, before, token,
            ["button[data-name='quotation-layout'][data-value='%s']" % token,
             "button[data-name='quotation'][data-value='%s']" % token,
             "button.se-quotation-%s-toolbar-button" % token],
        )
    qpara = q_loc.locator(".se-quote .se-text-paragraph").first
    inside = False
    for attempt in range(2):
        try:
            safe_click(qpara, "quote-para")
        except UnsafeClick:
            raise
        except Exception as exc:
            log("인용구 문단 클릭 실패(시도 %d): %s", attempt + 1, str(exc)[:80])
            try:
                box = qpara.bounding_box()
                if box:
                    page.mouse.click(box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0)
            except Exception:
                pass
        page.wait_for_timeout(250)
        try:
            inside = bool(frame.evaluate(r"""(idx) => {
                const q = document.querySelectorAll('.se-component.se-quotation')[idx];
                const sel = window.getSelection();
                if (!q || !sel || !sel.rangeCount) return false;
                let n = sel.anchorNode;
                if (n && n.nodeType === 3) n = n.parentElement;
                return !!(n && q.contains(n));
            }""", before))
        except Exception:
            inside = False
        if inside:
            break
    if not inside:
        log("인용구 내부 캐럿 진입 미확인 — 그래도 입력 시도")
    parts = str(text).split("\n")
    for i, part in enumerate(parts):
        if i > 0:
            page.keyboard.press("Shift+Enter")
            page.wait_for_timeout(80)
        if part:
            page.keyboard.insert_text(part)
            page.wait_for_timeout(50)
    page.wait_for_timeout(300)
    got_text = ""
    try:
        got_text = q_loc.locator(".se-quote").first.inner_text(timeout=2000)
    except Exception:
        pass
    text_ok = _norm(text) in _norm(got_text) if _norm(got_text) else False
    if not text_ok:
        log("인용구 텍스트 불일치: exp=%r got=%r", str(text)[:30], str(got_text)[:30])
    try:
        cls2 = q_loc.get_attribute("class") or ""
    except Exception:
        cls2 = ""
    if token != "default" and want not in cls2:
        _fix_component_style(
            frame, page, sel_q, before, token,
            ["button[data-name='quotation-layout'][data-value='%s']" % token,
             "button[data-name='quotation'][data-value='%s']" % token,
             "button.se-quotation-%s-toolbar-button" % token],
        )
        try:
            cls2 = q_loc.get_attribute("class") or ""
        except Exception:
            cls2 = ""
    ok_exit = _exit_quote_to_below(frame, page, before)
    return True, "cls=%s text_ok=%d exit=%d picked=%s" % (
        "line" if want in cls2 else (cls2[:40] or "?"), int(text_ok), int(ok_exit), (picked or "fallback")[:30])


def insert_divider_block(frame, page, token="line1"):
    """구분선(디자인 토큰 line1 = 구분선 2 = 가장 긴 선) 1개를 커서 자리에 삽입."""
    sel = ".se-component.se-horizontalLine"
    before = _count_sel(frame, sel)
    opened = _open_doc_toolbar_dropdown(frame, page, "horizontal-line")
    picked = ""
    if opened:
        picked = _click_style_option(
            frame, page, _divider_option_selectors(token), data_value=token,
            text_label=("구분선 2" if token == "line1" else None),
        )
    if not picked:
        log("구분선 드롭다운 옵션 실패 — 기본 구분선 버튼 폴백")
        _click_main_toolbar_button(frame, page, "se-insert-horizontal-line-")
    got = _wait_sel_count(frame, sel, before + 1, 3.5)
    if got < before + 1:
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        return False, "NO_NEW_DIVIDER (before=%d got=%d)" % (before, got)
    h_loc = frame.locator(sel).nth(before)
    want = "se-l-" + token
    cls = ""
    try:
        cls = h_loc.get_attribute("class") or ""
    except Exception:
        pass
    if want not in cls:
        _fix_component_style(
            frame, page, sel, before, token,
            ["button[data-name='horizontal-line-layout'][data-value='%s']" % token,
             "button.se-horizontal-line-%s-toolbar-button" % token],
            text_label=("구분선 2" if token == "line1" else None),
        )
        try:
            cls = h_loc.get_attribute("class") or ""
        except Exception:
            cls = ""
    return True, "cls=%s picked=%s" % ("ok" if want in cls else (cls[:40] or "?"), (picked or "fallback")[:30])


def _close_map_popup(frame, page):
    try:
        btn = frame.locator("div.se-popup-placesMap button.se-popup-close-button")
        if btn.count() > 0:
            btn.first.click(force=True)
            page.wait_for_timeout(300)
            return
    except Exception:
        pass
    try:
        frame.evaluate(r"""() => {
            document.querySelectorAll('div.se-popup-placesMap').forEach(e => e.remove());
            document.querySelectorAll('.se-popup-dim').forEach(e => e.remove());
        }""")
    except Exception:
        pass


def insert_map_block(frame, page, query):
    """툴바 '장소' → 검색 → 결과 hover → +추가 → 확인 → .se-component.se-placesMap 삽입."""
    sel_map = ".se-component.se-placesMap, .se-component.se-placeMap"
    before = _count_sel(frame, sel_map)
    btn = None
    for sel in ('button[data-name="place"]', 'button[data-name="map"]',
                'button.se-map-toolbar-button', 'button[class*="se-map-toolbar"]'):
        try:
            loc = frame.locator(sel)
            for i in range(min(loc.count(), 4)):
                if loc.nth(i).is_visible():
                    btn = loc.nth(i)
                    break
            if btn is not None:
                break
        except Exception:
            continue
    if btn is None:
        try:
            loc = frame.get_by_role("button", name=re.compile(r"장소\s*추가|^장소$"))
            if loc.count() > 0:
                btn = loc.first
        except Exception:
            pass
    if btn is None:
        return False, "MAP_BUTTON_NOT_FOUND"
    try:
        safe_click(btn, "map-toolbar")
    except UnsafeClick:
        raise
    except Exception as exc:
        return False, "MAP_BUTTON_CLICK_FAIL (%s)" % str(exc)[:80]
    popup = frame.locator("div.se-popup-placesMap")
    deadline = time.time() + 6
    while time.time() < deadline:
        try:
            if popup.count() > 0 and popup.first.is_visible():
                break
        except Exception:
            pass
        frame.wait_for_timeout(300)
    else:
        return False, "MAP_POPUP_NOT_FOUND"
    inp = None
    for sel in ("input[placeholder*='장소명']", "div.se-popup-placesMap input[type='text']", "div.se-popup-placesMap input"):
        try:
            loc = popup.locator(sel)
            if loc.count() > 0:
                inp = loc.first
                break
        except Exception:
            continue
    if inp is None:
        _close_map_popup(frame, page)
        return False, "MAP_INPUT_NOT_FOUND"
    try:
        inp.click()
        inp.fill(str(query))
        page.wait_for_timeout(250)
        page.keyboard.press("Enter")
    except Exception as exc:
        log("장소 검색 입력 예외: %s", str(exc)[:80])
    deadline = time.time() + 8
    items_info = []
    while time.time() < deadline:
        try:
            items_info = frame.evaluate(r"""() => [...document.querySelectorAll('li.se-place-map-search-result-item')]
                .map((e, i) => { const r = e.getBoundingClientRect(); return {i: i, x: r.x, y: r.y, w: r.width, h: r.height, text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 120)}; })
                .filter(o => o.w > 0 && o.h > 0)""") or []
        except Exception:
            items_info = []
        if items_info:
            break
        frame.wait_for_timeout(400)
    if not items_info:
        _close_map_popup(frame, page)
        return False, "MAP_NO_RESULTS"
    tokens = [t for t in re.split(r"\s+", str(query).strip()) if len(t) >= 2]
    pick = items_info[0]
    for tok in reversed(tokens):
        hit = next((o for o in items_info if tok in o["text"]), None)
        if hit:
            pick = hit
            break
    ox, oy = _frame_offset(frame)
    cx = ox + pick["x"] + pick["w"] / 2.0
    cy = oy + pick["y"] + pick["h"] / 2.0
    try:
        page.mouse.move(cx, cy)
    except Exception:
        pass
    page.wait_for_timeout(900)
    add = None
    try:
        add = frame.evaluate(r"""(idx) => {
            const items = [...document.querySelectorAll('li.se-place-map-search-result-item')];
            const it = items[idx];
            if (!it) return null;
            let btn = it.querySelector('.se-place-map-search-add-button-text');
            if (!btn) { const all = [...document.querySelectorAll('.se-place-map-search-add-button-text')].filter(b => b.offsetParent); btn = all[0] || null; }
            if (!btn) { const r = it.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2, via: 'item'}; }
            const b = btn.closest('button') || btn;
            const r = b.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) { const r2 = it.getBoundingClientRect(); return {x: r2.x + r2.width / 2, y: r2.y + r2.height / 2, via: 'item-fallback'}; }
            return {x: r.x + r.width / 2, y: r.y + r.height / 2, via: 'add'};
        }""", pick["i"])
    except Exception as exc:
        log("장소 추가버튼 좌표 조회 실패: %s", str(exc)[:80])
    if add:
        page.mouse.click(ox + add["x"], oy + add["y"])
    else:
        page.mouse.click(cx, cy)
    page.wait_for_timeout(900)
    clicked_confirm = False
    try:
        cf = popup.locator("button.se-popup-button-confirm")
        deadline = time.time() + 5
        while time.time() < deadline:
            if cf.count() > 0:
                try:
                    if cf.first.is_visible() and cf.first.is_enabled():
                        safe_click(cf.first, "map-confirm")
                        clicked_confirm = True
                        break
                except UnsafeClick:
                    raise
                except Exception:
                    pass
            frame.wait_for_timeout(250)
        if not clicked_confirm and cf.count() > 0:
            box = cf.first.bounding_box()
            if box:
                page.mouse.click(box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0)
                clicked_confirm = True
    except UnsafeClick:
        raise
    except Exception as exc:
        log("장소 확인 버튼 예외: %s", str(exc)[:80])
    got = _wait_sel_count(frame, sel_map, before + 1, 8.0)
    if got < before + 1:
        _close_map_popup(frame, page)
        return False, "MAP_NOT_INSERTED (before=%d got=%d confirm=%d via=%s)" % (
            before, got, int(clicked_confirm), (add or {}).get("via", "?"))
    return True, "MAP_OK (maps=%d via=%s)" % (got, (add or {}).get("via", "?"))


def set_font_size(frame, page, token):
    """글자 크기 드롭다운에서 token('fs16') 선택. 반환 (ok, detail).

    속성 막대(se-property-toolbar-*)의 같은 클래스 버튼을 우선 클릭하고,
    옵션은 실제 클릭(Playwright locator) 우선 → 안 되면 JS click 폴백.
    """
    if not token:
        return False, "no-token"
    clicked = False
    for sel in ('button.se-font-size-code-toolbar-button.se-property-toolbar-label-select-button:visible',
                'button.se-font-size-code-toolbar-button:visible',
                'button[data-name="font-size"]:visible',
                'button.se-toolbar-button-fontSize:visible'):
        try:
            loc = frame.locator(sel)
            if loc.count() > 0:
                safe_click(loc.first, "font-size-trigger")
                clicked = True
                break
        except UnsafeClick:
            raise
        except Exception:
            continue
    if not clicked:
        return False, "FONT_TRIGGER_NOT_FOUND"
    page.wait_for_timeout(350)
    # 1) 실제 클릭(Playwright) 우선
    try:
        opt = frame.locator('button.se-toolbar-option-text-button[data-value="%s"]:visible' % token)
        if opt.count() > 0:
            safe_click(opt.first, "font-size-option")
            page.wait_for_timeout(220)
            return True, "ok loc-click %s" % token
    except UnsafeClick:
        raise
    except Exception:
        pass
    # 2) JS click 폴백
    try:
        r = str(frame.evaluate(r"""(fs) => {
            const vis = e => e && e.offsetParent !== null && e.getClientRects().length > 0;
            const num = String(fs).replace(/^fs/, '');
            const cand = [];
            document.querySelectorAll('button.se-toolbar-option-font-size-code-' + fs + '-button').forEach(e => cand.push(e));
            document.querySelectorAll('button[data-value="' + fs + '"]').forEach(e => cand.push(e));
            document.querySelectorAll('.se-toolbar-option-font-size-code button, button[class*="se-toolbar-option-font-size-code-"]').forEach(e => cand.push(e));
            for (const b of cand) {
                if (!vis(b)) continue;
                const dv = b.getAttribute('data-value') || '';
                const first = (b.innerText || '').trim().split('\n')[0].trim();
                if (dv === fs || dv === num || first === num || String(b.className || '').indexOf('font-size-code-' + fs) >= 0) {
                    b.click();
                    return 'ok ' + String(b.className || '').slice(0, 70);
                }
            }
            return 'no-option';
        }""", token) or "")
    except Exception as exc:
        r = "exc " + str(exc)[:60]
    if not r.startswith("ok"):
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
    page.wait_for_timeout(220)
    return (r.startswith("ok"), r[:90])


def font_stats(frame, token):
    """본문 .se-component.se-text 문단의 글자 크기 적용 비율 — class(se-fs-fsN) 또는 계산 fontSize(px) 로 판정."""
    if not token:
        return {}
    try:
        return frame.evaluate(r"""(fs) => {
            const cls = 'se-fs-' + fs;
            const px = parseFloat(String(fs).replace(/^fs/, ''));
            const paras = [...document.querySelectorAll('.se-component.se-text .se-component-content .se-text-paragraph')]
                .filter(p => !p.closest('.se-documentTitle') && !p.closest('.se-caption') && !p.closest('[class*="caption"]')
                             && (p.innerText || '').replace(/[\s\u200b]/g, ''));
            let total = paras.length, ok = 0;
            const bad = [];
            for (const p of paras) {
                let hit = (p.innerHTML || '').indexOf(cls) >= 0;
                const sizes = [];
                for (const sp of p.querySelectorAll('span')) {
                    try {
                        const fz = Math.round(parseFloat(getComputedStyle(sp).fontSize));
                        if (sizes.indexOf(fz) < 0) sizes.push(fz);
                        if (fz === px) hit = true;
                    } catch (e) {}
                }
                if (hit) ok++;
                else if (bad.length < 6) {
                    const sp0 = p.querySelector('span');
                    bad.push(((p.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 24)) + ' | px=' + sizes.join(',') + ' | cls=' + String(sp0 ? sp0.className : '').slice(0, 40));
                }
            }
            return {total: total, ok: ok, bad: bad};
        }""", token) or {}
    except Exception:
        return {}


def fix_font_size_pass(frame, page, token, max_iter=40):
    """글자 크기가 안 붙은 본문 문단을 삼중클릭 선택 → fsN 적용으로 보정(문단당 1회 시도)."""
    fixed = 0
    for _ in range(max_iter):
        try:
            marked = str(frame.evaluate(r"""(fs) => {
                const cls = 'se-fs-' + fs;
                const px = parseFloat(String(fs).replace(/^fs/, ''));
                const okFont = (p) => {
                    if ((p.innerHTML || '').indexOf(cls) >= 0) return true;
                    for (const sp of p.querySelectorAll('span')) {
                        try { if (Math.round(parseFloat(getComputedStyle(sp).fontSize)) === px) return true; } catch (e) {}
                    }
                    return false;
                };
                document.querySelectorAll('[data-v3fix]').forEach(e => e.removeAttribute('data-v3fix'));
                const paras = [...document.querySelectorAll('.se-component.se-text .se-component-content .se-text-paragraph')]
                    .filter(p => !p.closest('.se-documentTitle') && !p.closest('.se-caption') && !p.closest('[class*="caption"]')
                                 && (p.innerText || '').replace(/[\s\u200b]/g, ''));
                const p = paras.find(x => !x.hasAttribute('data-v3try') && !okFont(x));
                if (!p) return '';
                p.setAttribute('data-v3fix', '1');
                p.setAttribute('data-v3try', '1');
                return (p.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 30);
            }""", token) or "")
        except Exception:
            break
        if not marked:
            break
        loc = frame.locator('[data-v3fix="1"]').first
        try:
            loc.scroll_into_view_if_needed(timeout=2000)
            box = loc.bounding_box()
            if box:
                page.mouse.click(box["x"] + min(box["width"] / 2.0, 40.0), box["y"] + box["height"] / 2.0, click_count=3)
            else:
                loc.click(click_count=3)
            page.wait_for_timeout(160)
            ok, _d = set_font_size(frame, page, token)
        except UnsafeClick:
            raise
        except Exception as exc:
            log("폰트 보정 클릭 실패: %s", str(exc)[:80])
            break
        try:
            frame.evaluate("() => document.querySelectorAll('[data-v3fix]').forEach(e => e.removeAttribute('data-v3fix'))")
        except Exception:
            pass
        if ok:
            fixed += 1
        page.wait_for_timeout(100)
    try:
        frame.evaluate("() => document.querySelectorAll('[data-v3try]').forEach(e => e.removeAttribute('data-v3try'))")
    except Exception:
        pass
    try:
        page.keyboard.press("ArrowRight")
    except Exception:
        pass
    return fixed


def _editor_component_stats(frame, fs_token=""):
    """인용구·구분선·지도·글자크기 컴포넌트 개수/텍스트/클래스 통계."""
    try:
        return frame.evaluate(r"""(fs) => {
            const z = s => (s || '').replace(/[\u200b\u200c\u200d\ufeff]/g, '');
            const quotes = [...document.querySelectorAll('.se-component.se-quotation')];
            const quoteTexts = quotes.map(q => { const m = q.querySelector('.se-quote'); return z(m ? m.innerText : '').replace(/\s+/g, ' ').trim(); });
            const quoteClasses = quotes.map(q => String(q.className || ''));
            const hls = [...document.querySelectorAll('.se-component.se-horizontalLine')];
            const hlClasses = hls.map(e => String(e.className || ''));
            const maps = [...document.querySelectorAll('.se-component.se-placesMap, .se-component.se-placeMap')];
            const mapTexts = maps.map(e => z(e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 200));
            const cls = fs ? ('se-fs-' + fs) : '';
            const px = fs ? parseFloat(String(fs).replace(/^fs/, '')) : 0;
            const paras = [...document.querySelectorAll('.se-component.se-text .se-component-content .se-text-paragraph')]
                .filter(p => !p.closest('.se-documentTitle') && !p.closest('.se-caption') && !p.closest('[class*="caption"]')
                             && z(p.innerText || '').replace(/\s+/g, ''));
            let fontTotal = paras.length, fontOk = 0;
            if (cls) {
                for (const p of paras) {
                    let hit = (p.innerHTML || '').indexOf(cls) >= 0;
                    if (!hit) {
                        for (const sp of p.querySelectorAll('span')) {
                            try { if (Math.round(parseFloat(getComputedStyle(sp).fontSize)) === px) { hit = true; break; } } catch (e) {}
                        }
                    }
                    if (hit) fontOk++;
                }
            }
            return {quotes: quotes.length, quoteTexts: quoteTexts, quoteClasses: quoteClasses,
                    hls: hls.length, hlClasses: hlClasses, maps: maps.length, mapTexts: mapTexts,
                    fontTotal: fontTotal, fontOk: fontOk};
        }""", fs_token or "") or {}
    except Exception:
        return {}


def fill_image_caption(frame, page, caption, img_index):
    """업로드된 이미지(img_index 번째) 캡션 영역에 문구 입력(베스트에포트)."""
    if not caption:
        return False
    try:
        handle = frame.evaluate_handle(
            """(i) => {
                const sels = ['img.se-image-resource', '.se-component-image img', '.se-image-resource'];
                let imgs = [];
                for (const s of sels) { const l = document.querySelectorAll(s); if (l.length) { imgs = Array.from(l); break; } }
                const img = imgs[i];
                if (!img) return null;
                const comp = img.closest('.se-component') || img.parentElement;
                if (!comp) return null;
                return comp.querySelector('.se-caption .se-text-paragraph, .se-caption [contenteditable="true"], .se-caption');
            }""",
            img_index,
        )
        el = handle.as_element()
        if el is None:
            return False
        safe_click(el, "image-caption")
        page.wait_for_timeout(150)
        page.keyboard.insert_text(caption)
        page.wait_for_timeout(200)
        return True
    except Exception as exc:
        log("사진 캡션 입력 실패: %s", str(exc)[:100])
        return False


def focus_body_end(frame, page, press_enter=False):
    """본문 맨 끝으로 커서 이동. press_enter=True 면 새 문단 하나를 만들어 커서를 둔다."""
    try:
        paras = frame.locator(SEL_BODY_PARA)
        n = paras.count()
        if n > 0:
            paras.nth(n - 1).click()
            page.wait_for_timeout(120)
    except Exception:
        pass
    try:
        page.keyboard.press("%s+End" % CTRL)
        page.wait_for_timeout(100)
    except Exception:
        pass
    if press_enter:
        try:
            page.keyboard.press("Enter")
            page.wait_for_timeout(120)
        except Exception:
            pass


def fill_text_group(ctx, frame, page, blocks, fmt):
    """텍스트 블록 묶음 입력(현재 커서 위치부터). fmt=html 이면 클립보드 서식 붙여넣기."""
    if fmt == "html":
        _paste_html_blocks(ctx, frame, page, blocks)
        page.wait_for_timeout(500)
        return
    lines = blocks_text(blocks)
    for i, line in enumerate(lines):
        if line:
            page.keyboard.insert_text(line)
            page.wait_for_timeout(40)
        if i < len(lines) - 1:
            page.keyboard.press("Enter")
            page.wait_for_timeout(70)
    page.wait_for_timeout(300)


def fill_body_rich(ctx, frame, page, blocks, fmt, opts=None):
    """v3 서식·사진 혼합 모드 — 텍스트 묶음·인용구·구분선·사진·장소를 문서 순서대로 입력한다.
    opts 가 비어 있으면 v2와 동일하게 동작한다."""
    opts = opts or {}
    fs_token = opts.get("font_size") or ""
    q_style = opts.get("quote_style") or ""
    d_style = opts.get("divider_style") or ""
    body = find_body_para(frame)
    if body is not None:
        safe_click(body, "body-first-para")
    else:
        safe_click(frame.locator(SEL_CONTENT).first, "content")
    page.wait_for_timeout(250)
    page.keyboard.press("%s+A" % CTRL)
    page.keyboard.press("Backspace")
    page.wait_for_timeout(150)
    ops = split_render_ops(blocks, opts)
    img_index = 0
    prev_kind = None
    for kind, item in ops:
        if kind == "text":
            cur_blocks = list(item)
            if prev_kind is not None:
                st_cur = _cursor_state(frame)
                if st_cur.get("inText") and st_cur.get("empty"):
                    # 컴포넌트 뒤 빈 문단 T0 위에 캐럿이 있음 — 그 빈 문단을 '빈 줄'로 남기고 다음 문단으로
                    if cur_blocks and (cur_blocks[0].get("type") or "").lower() == "blank":
                        cur_blocks = cur_blocks[1:]
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(90)
                else:
                    focus_body_end(frame, page, press_enter=True)
                    page.wait_for_timeout(120)
            if fs_token:
                ok_f, det_f = set_font_size(frame, page, fs_token)
                log("글자 크기 %s 설정(텍스트 묶음 시작): %s (%s)", fs_token, "OK" if ok_f else "FAIL", det_f)
            fill_text_group(ctx, frame, page, cur_blocks, fmt)
            prev_kind = "text"
        elif kind == "quote":
            if not ensure_cursor_ready(frame, page, "quote"):
                log("인용구 전 캐럿 준비 미확인 — 계속 시도")
            text = str(item.get("text") or "").strip("\n")
            ok, detail = insert_quote_block(frame, page, text, q_style)
            log("인용구 삽입(%s): %s — %s", q_style, "OK" if ok else "FAIL", detail)
            if not ok:
                # 안전 폴백: 텍스트 손실 없이 일반 문단으로
                try:
                    page.keyboard.insert_text(text)
                    page.keyboard.press("Enter")
                except Exception:
                    pass
            prev_kind = "quote"
            page.wait_for_timeout(200)
        elif kind == "divider":
            if not ensure_cursor_ready(frame, page, "divider"):
                log("구분선 전 캐럿 준비 미확인 — 계속 시도")
            ok, detail = insert_divider_block(frame, page, d_style)
            log("구분선 삽입(%s): %s — %s", d_style, "OK" if ok else "FAIL", detail)
            prev_kind = "divider"
            page.wait_for_timeout(200)
        elif kind == "image":
            if prev_kind == "image":
                focus_body_end(frame, page, press_enter=True)
                page.wait_for_timeout(120)
            ok, detail = insert_image(ctx, frame, page, item, img_index)
            if not ok:
                raise ImageInsertError(detail)
            cap = item.get("caption") or ""
            if cap and not fill_image_caption(frame, page, cap, img_index):
                item["_caption_failed"] = True
            img_index += 1
            prev_kind = "image"
            page.wait_for_timeout(400)
        elif kind == "map":
            if not ensure_cursor_ready(frame, page, "map"):
                log("장소 전 캐럿 준비 미확인 — 계속 시도")
            ok, detail = insert_map_block(frame, page, item.get("query") or "")
            log("장소(지도) 삽입: %s — %s", "OK" if ok else "FAIL", detail)
            prev_kind = "map"
            page.wait_for_timeout(300)


def read_editor_text(frame):
    """(제목 문단 텍스트, 전체 문단 목록) — 전체 문단 목록에는 제목이 포함된다."""
    try:
        title = frame.evaluate(
            """() => Array.from(document.querySelectorAll('.se-documentTitle .se-text-paragraph'))
                     .map(e => e.innerText || '').join('\n')"""
        ) or ""
    except Exception:
        title = ""
    try:
        paras = frame.evaluate(
            r"""() => Array.from(document.querySelectorAll('.se-component-content .se-text-paragraph'))
                     .filter(e => !e.closest('.se-caption') && !e.closest('[class*="caption"]') && !e.closest('.se-cite')
                                  && !/^사진\s*설명을\s*입력/.test((e.innerText || '').trim())
                                  && !/^출처.*(입력|선택)/.test((e.innerText || '').trim()))
                     .map(e => e.innerText || '')"""
        ) or []
    except Exception:
        paras = []
    return title, paras


def verify_text(frame, title, blocks, opts=None):
    """에디터에 실제로 들어간 제목·본문·사진·인용구·구분선·지도·글자크기를 페이로드와 대조."""
    opts = opts or {}
    got_title, paras = read_editor_text(frame)
    got_all = _norm("".join(paras))
    exp_all = expected_norm_text(title, blocks)
    exp_title = _norm(title)
    title_in_paras = bool(exp_title) and (exp_title in got_all[: len(exp_title) + 40])
    title_ok = (
        _norm(got_title) == exp_title
        or (bool(got_title) and exp_title in _norm(got_title))
        or title_in_paras
    )
    # 캡션은 에디터 구조에 따라 본문 문단으로 읽힐 수도/아닐 수도 있어 양쪽 모두 허용
    exp_nocap = _norm(title + "".join(
        blocks_text([dict(b, caption="") if (b.get("type") or "").lower() == "image" else b for b in blocks])
    ))
    body_ok = any(ev == got_all or (bool(ev) and ev in got_all) for ev in (exp_all, exp_nocap))
    exp_imgs = sum(1 for b in blocks if (b.get("type") or "").lower() == "image")
    got_imgs = _count_editor_images(frame)
    img_ok = (got_imgs >= exp_imgs) if exp_imgs else True

    q_style = opts.get("quote_style") or ""
    d_style = opts.get("divider_style") or ""
    fs_token = opts.get("font_size") or ""
    exp_quote_texts = [str(b.get("text") or "").strip("\n") for b in blocks
                       if q_style and (b.get("type") or "").lower() in ("h2", "quote")]
    exp_divs = sum(1 for b in blocks if d_style and (b.get("type") or "").lower() == "divider")
    map_queries = [str(b.get("query") or "") for b in blocks if (b.get("type") or "").lower() == "map"]
    exp_maps = len(map_queries)
    want_stats = bool(q_style or d_style or exp_maps or fs_token)
    st = _editor_component_stats(frame, fs_token) if want_stats else {}

    quote_ok = True
    got_quotes = 0
    if q_style and exp_quote_texts:
        qcls = st.get("quoteClasses") or []
        qtexts = st.get("quoteTexts") or []
        got_quotes = len(qcls)
        want_cls = "se-l-" + q_style
        quote_ok = (got_quotes == len(exp_quote_texts))
        if quote_ok:
            for i, exp in enumerate(exp_quote_texts):
                if want_cls not in str(qcls[i]) or _norm(exp) not in _norm(qtexts[i]):
                    quote_ok = False
                    break

    divider_ok = True
    got_divs = 0
    if d_style and exp_divs:
        hlcls = st.get("hlClasses") or []
        want_cls = "se-l-" + d_style
        got_divs = sum(1 for c in hlcls if want_cls in str(c))
        divider_ok = (len(hlcls) == exp_divs and got_divs == exp_divs)

    map_ok = True
    got_maps = 0
    if exp_maps:
        mtexts = st.get("mapTexts") or []
        got_maps = int(st.get("maps") or len(mtexts))
        joined = _norm(" ".join(mtexts))
        tokens = []
        for qv in map_queries:
            toks = [t for t in qv.split() if len(t) >= 2]
            tokens.append(toks[-1] if toks else "")
        map_ok = (got_maps >= exp_maps) and all((not tok) or _norm(tok) in joined for tok in tokens)

    font_ok = True
    font_ok_n = 0
    font_total = 0
    if fs_token:
        font_ok_n = int(st.get("fontOk") or 0)
        font_total = int(st.get("fontTotal") or 0)
        font_ok = (font_total > 0 and font_ok_n == font_total)

    return {
        "ok": bool(title_ok and body_ok and img_ok and quote_ok and divider_ok and map_ok and font_ok),
        "title_ok": bool(title_ok),
        "body_ok": bool(body_ok),
        "img_ok": bool(img_ok),
        "quote_ok": bool(quote_ok),
        "divider_ok": bool(divider_ok),
        "map_ok": bool(map_ok),
        "font_ok": bool(font_ok),
        "got_imgs": got_imgs,
        "exp_imgs": exp_imgs,
        "got_quotes": got_quotes,
        "exp_quotes": len(exp_quote_texts),
        "got_divs": got_divs,
        "exp_divs": exp_divs,
        "got_maps": got_maps,
        "exp_maps": exp_maps,
        "font_ok_n": font_ok_n,
        "font_total": font_total,
        "got_len": len(got_all),
        "exp_len": len(exp_all),
        "exp_nocap_len": len(exp_nocap),
        "got_paras": len([p for p in paras if (p or "").strip()]),
        "got_title": (got_title or "")[:80],
        "got_preview": " | ".join([p for p in paras if (p or "").strip()])[:400],
    }


def save_count_text(frame):
    try:
        loc = frame.locator(SEL_SAVE_COUNT)
        if loc.count() > 0:
            return " ".join((loc.first.inner_text() or "").split())
    except Exception:
        pass
    return ""


def click_draft_save(frame, page):
    """'임시저장' 버튼만 찾아 클릭. — 발행 버튼은 후보에서도 제외되고 safe_click 이 한 번 더 막는다."""
    candidates = []
    try:
        by_name = frame.get_by_role("button", name=re.compile(r"^\s*임시저장\s*$"))
        if by_name.count() > 0:
            candidates.append(("role-name", by_name.first))
    except Exception:
        pass
    try:
        by_text = frame.locator("button:has-text('임시저장')")
        if by_text.count() > 0:
            candidates.append(("has-text", by_text.first))
    except Exception:
        pass
    try:
        by_cls = frame.locator(SEL_SAVE_BTN_CLASS)
        if by_cls.count() > 0:
            candidates.append(("save_btn-class", by_cls.first))
    except Exception:
        pass
    if not candidates:
        return False, "SAVE_BUTTON_NOT_FOUND"
    before = save_count_text(frame)
    clicked = False
    for label, loc in candidates:
        fp = element_fingerprint(loc)
        low = fp.lower()
        if "발행" in fp or "publish" in low:
            log("후보 %s 는 발행 버튼이라 제외: %s", label, fp[:100])
            continue
        if "저장" not in fp and "save_btn" not in low:
            log("후보 %s 는 저장 버튼이 아니라 제외: %s", label, fp[:100])
            continue
        safe_click(loc, "draft-save:%s" % label)
        clicked = True
        log("임시저장 클릭(%s): %s", label, fp[:100])
        break
    if not clicked:
        return False, "SAVE_BUTTON_NOT_FOUND"
    page.wait_for_timeout(800)
    # 확인 팝업이 뜨는 빌드 대응 — '확인/저장' 계열만 클릭(발행 금지)
    try:
        dlg = frame.locator("[role='dialog'] button, .se-popup button")
        for i in range(min(dlg.count(), 8)):
            b = dlg.nth(i)
            fp = element_fingerprint(b)
            if "확인" in fp or "저장" in fp:
                if "발행" in fp or "publish" in fp.lower():
                    continue
                try:
                    safe_click(b, "dialog-confirm")
                    page.wait_for_timeout(700)
                except Exception:
                    pass
                break
    except Exception:
        pass
    # 저장 확인: 임시저장 개수 텍스트 변화 또는 '임시저장되었' 안내 문구
    confirmed = False
    detail = ""
    deadline = time.time() + 8
    while time.time() < deadline:
        after = save_count_text(frame)
        if after and after != before:
            confirmed = True
            detail = "count %r→%r" % (before, after)
            break
        try:
            txt = frame.evaluate("() => document.body ? (document.body.innerText || '') : ''") or ""
        except Exception:
            txt = ""
        if "임시저장되었" in txt or "임시저장 완료" in txt or "저장되었습니다" in txt:
            confirmed = True
            detail = "toast"
            break
        page.wait_for_timeout(500)
    if not confirmed:
        after = save_count_text(frame)
        detail = "count %r→%r (미확인)" % (before, after)
    return confirmed, detail


# ── v3.2: 발행 팝오버 열기 전용 probe (24차 P1 D안 · Phase 0 dry-run) ─────
def _find_tag_inputs(frame):
    """발행 팝오버의 태그 입력칸 후보(보이는 것만)."""
    sels = (
        "input[placeholder*='태그']",
        "textarea[placeholder*='태그']",
        "[contenteditable='true'][data-placeholder*='태그']",
        "input[class*='tag']",
        "input[id*='tag']",
    )
    found, seen = [], set()
    for sel in sels:
        try:
            loc = frame.locator(sel)
            n = int(loc.count())
        except Exception:
            n = 0
        for i in range(min(n, 10)):
            el = loc.nth(i)
            try:
                if not el.is_visible():
                    continue
                ph = el.get_attribute("placeholder") or ""
                cls = el.get_attribute("class") or ""
                eid = el.get_attribute("id") or ""
                k = (el.evaluate("e => e.tagName") or "", ph, cls[:80], eid[:40])
                if k in seen:
                    continue
                seen.add(k)
                found.append({"selector": sel, "tag": str(k[0]).lower(), "placeholder": ph,
                              "class": cls[:80], "id": eid[:40]})
            except Exception:
                continue
    return found


def _panel_roots(frame, page=None):
    """probe 탐색 root 목록 — 편집 프레임과 page(main frame)가 같은 문서면 한 번만.

    v3.2.1: 편집 프레임이 곧 main frame 인 경우 frame/page 두 root 가 같은 DOM 을
    두 번 세어 후보가 2배로 잡히던 문제(OPEN_BUTTON_COUNT=2)를 막는다.
    """
    roots = [("frame", frame)]
    if page is not None:
        same_doc = False
        try:
            same_doc = (frame is page.main_frame)
        except Exception:
            same_doc = False
        if not same_doc:
            roots.append(("page", page))
    return roots


def _publish_open_candidate_key(info):
    """발행 패널 열기 후보의 동일성 키 — 같은 문서·같은 위치·같은 라벨이면 같은 버튼."""
    if not isinstance(info, dict):
        return ()
    rect = info.get("rect")
    rect_key = tuple(rect) if isinstance(rect, (list, tuple)) else ()
    return (
        str(info.get("doc") or ""),
        rect_key,
        str(info.get("ca") or ""),
        str(info.get("tid") or ""),
        str(info.get("txt") or "").strip(),
        str(info.get("aria") or "").strip(),
    )


def _cand_brief(root_name, info):
    """OPEN_FAIL 진단용 후보 1줄 요약(좌표·라벨·문서)."""
    try:
        r = info.get("rect") or []
        return "%s[doc=%s rect=%s txt=%r aria=%r]" % (
            root_name, str(info.get("doc") or "-")[-6:], r, str(info.get("txt") or "")[:16],
            str(info.get("aria") or "")[:16])
    except Exception:
        return "%s[?]" % root_name


def _publish_panel_state(frame, page=None):
    """팝오버 열림 상태(편집 프레임 + 메인 프레임 병합): 태그 입력칸·최종 발행 후보(존재만·클릭 0)·정확히 '발행' 텍스트 버튼 수."""
    tags, finals = [], []
    exact_btn = 0
    for root_name, root in _panel_roots(frame, page):
        for t in _find_tag_inputs(root):
            tt = dict(t)
            tt["root"] = root_name
            tags.append(tt)
        for sel in FINAL_PUBLISH_SELECTORS:
            try:
                loc = root.locator(sel)
                n = int(loc.count())
            except Exception:
                n = 0
            for i in range(min(n, 5)):
                try:
                    if loc.nth(i).is_visible():
                        finals.append("%s:%s" % (root_name, sel))
                        break
                except Exception:
                    pass
        try:
            exact_btn += int(root.evaluate(r"""() => {
                let n = 0;
                for (const b of document.querySelectorAll("button, [role='button']")) {
                    const r = b.getBoundingClientRect();
                    if (!(r && r.width > 0 && r.height > 0)) continue;
                    const t = (b.innerText || '').trim();
                    const ca = b.getAttribute('data-click-area') || '';
                    if (t === '\ubc1c\ud589' && ca !== 'tpb.publish') n++;
                }
                return n;
            }""") or 0)
        except Exception:
            pass
    return {"tag_inputs": tags, "final_visible": finals, "exact_publish_text_buttons": exact_btn}


def _panel_dom_snapshot(frame, page=None):
    """팝오버 DOM 읽기 전용 덤프 — input/textarea/select/button/role/label/태그·카테고리 후보(보이는 것만)."""
    out = []
    js = r"""() => {
        const out = [];
        const sels = 'input, textarea, select, button, [role="listbox"], [role="option"], [role="button"], ' +
            '[role="combobox"], [role="radiogroup"], label, [contenteditable="true"], ' +
            '[class*="tag"], [class*="category"], [class*="publish"], [class*="layer"]';
        let i = 0;
        for (const e of document.querySelectorAll(sels)) {
            if (i >= 600) break;
            const r = e.getBoundingClientRect();
            if (!(r && r.width > 0 && r.height > 0)) continue;
            out.push({
                tag: e.tagName.toLowerCase(),
                type: e.getAttribute('type') || '',
                placeholder: e.getAttribute('placeholder') || '',
                aria: e.getAttribute('aria-label') || '',
                role: e.getAttribute('role') || '',
                id: e.id || '',
                name: e.getAttribute('name') || '',
                cls: String(e.className || '').slice(0, 140),
                text: (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80),
                clickArea: e.getAttribute('data-click-area') || '',
                testid: e.getAttribute('data-testid') || '',
                maxlength: e.getAttribute('maxlength') || '',
                value: String(e.value || '').slice(0, 60),
                rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
            });
            i++;
        }
        return out;
    }"""
    for root_name, root in _panel_roots(frame, page):
        try:
            items = root.evaluate(js) or []
        except Exception as exc:
            log("probe DOM 덤프 실패(%s): %s", root_name, str(exc)[:120])
            items = []
        for it in items:
            if isinstance(it, dict):
                it["root"] = root_name
                out.append(it)
    return out


def _save_probe_dump(req_id, obj):
    try:
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", str(req_id))[:60]
        p = SHOTS_DIR / ("%s_publish_panel_dom.json" % safe)
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
        return p.name
    except Exception as exc:
        log("probe dump 저장 실패: %s", exc)
        return ""


def open_publish_panel_only(frame, page, ctx=None):
    """발행 팝오버 '열기 전용' 예외 1개 — button[data-click-area="tpb.publish"] 정확히 1개만 클릭한다.

    v3.2.1: root 는 `_panel_roots`(같은 문서면 1개)로 훑고, 같은 문서·같은 위치·같은 라벨의
    후보는 중복으로 세지 않는다. 그래도 보이는 후보가 2개 이상(정말 다른 버튼 2개)이면
    안전 중단한다(OPEN_BUTTON_COUNT=n + 후보 요약).
    최종 발행(seOnePublishBtn · tpb*i.publish)은 _is_final_publish_element 로 하드 차단한다.
    """
    ctx = ctx if isinstance(ctx, dict) else {}
    raw = []
    for root_name, root in _panel_roots(frame, page):
        try:
            loc = root.locator(PUBLISH_PANEL_OPEN_SELECTOR)
            cnt = int(loc.count())
        except Exception:
            cnt = 0
        for i in range(min(cnt, 5)):
            el = loc.nth(i)
            try:
                info = el.evaluate(r"""e => {
                    const r = e.getBoundingClientRect();
                    let doc = null;
                    try {
                        doc = window.__office09ProbeDoc;
                        if (!doc) {
                            doc = Math.random().toString(36).slice(2, 10) + '-' + Date.now().toString(36);
                            window.__office09ProbeDoc = doc;
                        }
                    } catch (err) { doc = 'unknown'; }
                    return {
                        ca: e.getAttribute('data-click-area') || '',
                        tid: e.getAttribute('data-testid') || '',
                        txt: (e.innerText || '').trim(),
                        aria: e.getAttribute('aria-label') || '',
                        title: e.getAttribute('title') || '',
                        vis: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length),
                        rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
                        doc: doc
                    };
                }""") or {}
            except Exception:
                continue
            if str(info.get("ca") or "") != "tpb.publish":
                continue  # 부분 일치(tpb*i.publish 등)는 제외
            if not info.get("vis"):
                continue
            if _is_final_publish_meta(info):
                continue
            raw.append((root_name, el, info))
    cands, seen = [], set()
    deduped = 0
    for root_name, el, info in raw:
        key = _publish_open_candidate_key(info)
        if key in seen:
            deduped += 1
            continue
        seen.add(key)
        cands.append((root_name, el, info))
    if deduped:
        log("probe 후보 중복 %d개 제거(%d→%d)", deduped, len(raw), len(cands))
    if len(cands) != 1:
        brief = "; ".join(_cand_brief(rn, inf) for rn, _el, inf in cands[:4])
        return {"opened": False, "error": "OPEN_BUTTON_COUNT=%d%s" % (
            len(cands), (" [" + brief[:180] + "]") if brief else ""),
            "candidates": [{"root": rn, "txt": str(inf.get("txt") or "")[:30],
                            "rect": inf.get("rect"), "doc": str(inf.get("doc") or "")} for rn, _el, inf in cands[:4]],
            "deduped": deduped}
    root_name, el, info = cands[0]
    label = " ".join([str(info.get("txt") or ""), str(info.get("aria") or ""), str(info.get("title") or "")])
    if "발행" not in label:
        return {"opened": False, "error": "OPEN_BUTTON_LABEL=%s" % label.strip()[:30]}
    if _is_final_publish_element(el):
        return {"opened": False, "error": "FINAL_PUBLISH_ELEMENT"}
    ctx["publish_panel_open_clicks"] = int(ctx.get("publish_panel_open_clicks") or 0) + 1
    el.click()  # 유일한 예외 클릭(팝오버 열기 전용) — 위 검증을 통과했을 때만.
    page.wait_for_timeout(900)
    return {"opened": True, "root": root_name,
            "button": {"ca": info.get("ca"), "txt": info.get("txt")}}


def _close_publish_panel(frame, page):
    """Escape 로 팝오버 닫기 — 태그 입력칸·최종 발행 후보가 모두 사라져야 True."""
    for _ in range(2):
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        page.wait_for_timeout(500)
        st = _publish_panel_state(frame, page)
        if not st.get("tag_inputs") and not st.get("final_visible"):
            return True
    return False


def _run_publish_panel_probe(frame, page, req_id, p):
    """Phase 0 dry-run probe 1회: 임시저장 성공 확인 → 팝오버 열기(전용 예외 1개) → DOM 덤프·스크린샷
    → Esc 닫힘 확인 → 재임시저장. 최종 발행 클릭 0회(publish_clicks==0 단언)."""
    ctx = {"publish_panel_open_clicks": 0, "publish_clicks": 0}
    ok1, detail1 = click_draft_save(frame, page)
    if not ok1:
        shot = _shot(page, req_id + "_PROBE_SAVE1_FAIL")
        return "ERROR: PROBE_PUBLISH_PANEL SAVE_BEFORE_PANEL_FAIL (%s shot=%s)" % (str(detail1)[:60], shot or "-")
    op = open_publish_panel_only(frame, page, ctx)
    if not op.get("opened"):
        shot = _shot(page, req_id + "_PROBE_OPEN_FAIL")
        return "ERROR: PROBE_PUBLISH_PANEL OPEN_FAIL (%s shot=%s)" % (op.get("error"), shot or "-")
    page.wait_for_timeout(600)
    st = _publish_panel_state(frame, page)
    dom = _panel_dom_snapshot(frame, page)
    dump_name = _save_probe_dump(req_id, {
        "req_id": req_id, "blog_id": p.get("blog_id"), "opened": op,
        "publish_panel_open_clicks": ctx["publish_panel_open_clicks"],
        "publish_clicks": ctx["publish_clicks"],
        "state": st, "elements": dom,
    })
    shot = _shot(page, req_id + "_PUBLISH_PANEL")
    closed = _close_publish_panel(frame, page)
    if not closed:
        shot2 = _shot(page, req_id + "_PROBE_NOT_CLOSED")
        return "ERROR: PROBE_PUBLISH_PANEL PANEL_NOT_CLOSED (clicks=%d shot=%s)" % (
            ctx["publish_panel_open_clicks"], shot2 or "-")
    ok2, detail2 = click_draft_save(frame, page)
    shot3 = _shot(page, req_id + "_PROBE_DONE")
    if int(ctx.get("publish_clicks") or 0) != 0:
        raise UnsafeClick("probe 중 최종 발행 클릭 발생 — 중단")
    tags = st.get("tag_inputs") or []
    ph = str(tags[0].get("placeholder") or "") if tags else ""
    m = re.search(r"최대\s*(\d+)\s*개", ph)
    max_hint = m.group(1) if m else ""
    finals = [e for e in dom if (str(e.get("testid") or "") == "seOnePublishBtn"
                                 or re.match(r"^tpb.*i\.publish$", str(e.get("clickArea") or "")))]
    finalsel = ",".join(sorted(set(
        ("seOnePublishBtn" if str(e.get("testid")) == "seOnePublishBtn" else str(e.get("clickArea"))[:24]) for e in finals)))[:40]
    selects = [e for e in dom if e.get("tag") == "select"]
    cat_hits = [e for e in dom if "카테고리" in (str(e.get("text") or "") + " " + str(e.get("aria") or "") + " " + str(e.get("placeholder") or ""))]
    line = ("OK: PROBE_PUBLISH_PANEL tag_in=%d ph=%r max_hint=%s final=%d finalsel=%s exact_pub_btn=%d "
            "select=%d cat_hits=%d closed=1 open_clicks=%d pub_clicks=%d save1=%s save2=%s dom=%s shot=%s") % (
        len(tags), ph[:40], max_hint or "-", len(finals), finalsel or "-",
        int(st.get("exact_publish_text_buttons") or 0), len(selects), len(cat_hits),
        ctx["publish_panel_open_clicks"], int(ctx.get("publish_clicks") or 0),
        str(detail1)[:40], ("Y" if ok2 else "N:" + str(detail2)[:24]),
        dump_name or "-", shot or "-")
    return line


def _find_category_button(frame, page=None):
    """발행 패널의 카테고리 목록 버튼 1개(보이는 것)를 찾는다 — 버튼·메타 반환."""
    for root_name, root in _panel_roots(frame, page):
        for sel in CATEGORY_BUTTON_SELECTORS:
            try:
                loc = root.locator(sel)
                n = int(loc.count())
            except Exception:
                n = 0
            for i in range(min(n, 5)):
                el = loc.nth(i)
                try:
                    if not el.is_visible():
                        continue
                    info = el.evaluate(r"""e => {
                        const r = e.getBoundingClientRect();
                        return {
                            txt: (e.innerText || '').trim(),
                            aria: e.getAttribute('aria-label') || '',
                            ca: e.getAttribute('data-click-area') || '',
                            tid: e.getAttribute('data-testid') || '',
                            vis: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length),
                            rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]
                        };
                    }""") or {}
                    if not info.get("vis") or _is_final_publish_meta(info):
                        continue
                    return root_name, el, info
                except Exception:
                    continue
    return None, None, {}


def _category_display_text(frame, page=None):
    _rn, _el, info = _find_category_button(frame, page)
    return normalize_category_label(info.get("txt") or "") if info else ""


def _tag_input_meta(el):
    try:
        return el.evaluate(r"""e => ({
            tag: (e.tagName || '').toLowerCase(),
            placeholder: e.getAttribute('placeholder') || '',
            cls: String(e.className || '').slice(0, 80),
            id: e.id || ''
        })""") or {}
    except Exception:
        return {}


def _find_tag_input_locator(frame, page=None):
    """발행 패널의 태그 입력칸 1개(보이는 것) — (root_name, locator, meta)."""
    for root_name, root in _panel_roots(frame, page):
        for sel in TAG_INPUT_SELECTORS:
            try:
                loc = root.locator(sel)
                n = int(loc.count())
            except Exception:
                n = 0
            for i in range(min(n, 8)):
                el = loc.nth(i)
                try:
                    if not el.is_visible():
                        continue
                    return root_name, el, _tag_input_meta(el)
                except Exception:
                    continue
    return None, None, {}


def _parse_tag_max_hint(placeholder):
    m = re.search(r"최대\s*(\d+)\s*개", str(placeholder or ""))
    try:
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def _publish_panel_tag_chips(frame, page=None, wanted=None):
    """발행 패널에서 입력한 태그가 칩으로 보이는지 읽기 전용 수집(v3.3.1 확장).

    v3.3.0 은 `layer_publish`/`layer_popup` 루트 안의 정확 일치만 봤는데, 실제 칩 DOM(234957 스크린샷 7/7 표시)과
    불일치해 0개로 읽었다. v3.3.1 은 **문서 전체의 보이는 작은 요소**를 줄 단위로 보고, 태그 뒤에 삭제 표기(× 등)가
    붙은 줄도 태그로 인정한다. 발행 클릭은 전혀 하지 않는다.
    """
    wanted_list = [str(x).strip() for x in (wanted or []) if str(x).strip()]
    if not wanted_list:
        return []
    js = r"""(wanted) => {
        const want = new Set(wanted || []);
        const found = new Set();
        const vis = e => {
            const r = e.getBoundingClientRect();
            return !!(r && r.width > 0 && r.height > 0);
        };
        const els = document.querySelectorAll('span, button, li, div, a, strong, p, em, b, label');
        for (const e of els) {
            if (!vis(e)) continue;
            const tn = e.tagName || '';
            if (tn === 'INPUT' || tn === 'TEXTAREA' || tn === 'SCRIPT' || tn === 'STYLE') continue;
            const txt = (e.innerText || '').trim();
            if (!txt || txt.length > 300) continue;
            const lines = txt.split(/\n+/).map(s => s.trim()).filter(Boolean);
            for (const line of lines) {
                for (const w of want) {
                    if (line === w) { found.add(w); continue; }
                    if (line.startsWith(w) && line.length <= w.length + 6) { found.add(w); continue; }
                    if (line.endsWith(w) && line.length <= w.length + 6) { found.add(w); continue; }
                }
            }
            if (found.size >= want.size) break;
        }
        return Array.from(found);
    }"""
    found, seen = [], set()
    for _root_name, root in _panel_roots(frame, page):
        try:
            items = root.evaluate(js, wanted_list) or []
        except Exception:
            items = []
        for t in items:
            s = str(t or "").strip()
            if s and s not in seen:
                seen.add(s)
                found.append(s)
    return found


def _publish_panel_tag_dom_probe(frame, page=None, wanted=None):
    """v3.3.1 진단용 읽기 전용 — wanted 문구가 들어간 보이는 작은 요소 요약(최대 24개)."""
    wanted_list = [str(x).strip() for x in (wanted or []) if str(x).strip()]
    if not wanted_list:
        return []
    js = r"""(wanted) => {
        const out = [];
        const vis = e => { const r = e.getBoundingClientRect(); return !!(r && r.width > 0 && r.height > 0); };
        for (const e of document.querySelectorAll('span, button, li, div, a, strong, p, em, b, label')) {
            if (!vis(e)) continue;
            const tn = e.tagName || '';
            if (tn === 'INPUT' || tn === 'TEXTAREA' || tn === 'SCRIPT' || tn === 'STYLE') continue;
            const txt = (e.innerText || '').trim().replace(/\s+/g, ' ');
            if (!txt || txt.length > 120) continue;
            if (!wanted.some(w => txt.includes(w))) continue;
            const r = e.getBoundingClientRect();
            out.push({tag: tn.toLowerCase(), cls: String(e.className || '').slice(0, 70),
                      text: txt.slice(0, 80), rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]});
            if (out.length >= 24) break;
        }
        return out;
    }"""
    out, seen = [], set()
    for _root_name, root in _panel_roots(frame, page):
        try:
            items = root.evaluate(js, wanted_list) or []
        except Exception:
            items = []
        for it in items:
            if not isinstance(it, dict):
                continue
            key = (it.get("tag"), it.get("cls"), it.get("text"))
            if key in seen:
                continue
            seen.add(key)
            out.append(it)
    return out[:24]


def select_publish_category(frame, page, category):
    """발행 패널에서 카테고리 목록을 열고 정확히 일치하는 항목을 선택한다(최종 발행 클릭 0)."""
    wanted = " ".join(str(category or "").split())
    if not wanted:
        return {"ok": True, "skipped": True, "requested": "", "after": ""}
    _rn, btn, info = _find_category_button(frame, page)
    if btn is None:
        return {"ok": False, "error": "CATEGORY_BUTTON_NOT_FOUND", "requested": wanted}
    before = normalize_category_label(info.get("txt") or "")
    if category_label_matches(before, wanted):
        return {"ok": True, "already": True, "requested": wanted, "before": before, "after": before, "options": []}
    safe_click(btn, "category-open")
    page.wait_for_timeout(500)
    options, match_el = [], None
    for _root_name, root in _panel_roots(frame, page):
        for sel in CATEGORY_ITEM_SELECTORS:
            try:
                loc = root.locator(sel)
                n = int(loc.count())
            except Exception:
                n = 0
            for i in range(min(n, 40)):
                el = loc.nth(i)
                try:
                    if not el.is_visible():
                        continue
                    lab = normalize_category_label(el.evaluate("e => (e.innerText || '').trim()") or "")
                    if not lab:
                        continue
                    if lab not in options:
                        options.append(lab)
                    if match_el is None and category_label_matches(lab, wanted):
                        match_el = el
                except Exception:
                    continue
            if match_el is not None:
                break
        if match_el is not None:
            break
    if match_el is None:
        return {"ok": False, "error": "CATEGORY_NOT_FOUND", "requested": wanted, "before": before, "options": options[:20]}
    safe_click(match_el, "category-item")
    page.wait_for_timeout(500)
    after = _category_display_text(frame, page)
    ok = category_label_matches(after, wanted)
    return {"ok": ok, "already": False, "requested": wanted, "before": before,
            "after": after, "options": options[:20], "error": "" if ok else "CATEGORY_VERIFY_MISMATCH"}


def input_publish_tags(frame, page, tags):
    """발행 패널 태그 입력칸에 태그를 하나씩 넣고 Enter 로 칩을 만든 뒤 칩 개수를 확인한다."""
    wanted = list(tags or [])
    if not wanted:
        return {"ok": True, "skipped": True, "requested": [], "chips": [], "accepted": [], "missing": []}
    _rn, inp, meta = _find_tag_input_locator(frame, page)
    if inp is None:
        return {"ok": False, "error": "TAG_INPUT_NOT_FOUND", "requested": wanted, "chips": [], "accepted": [], "missing": wanted}
    placeholder = str(meta.get("placeholder") or "")
    max_hint = _parse_tag_max_hint(placeholder)
    accepted, rejected = [], []
    for t in wanted:
        try:
            safe_click(inp, "tag-input")
            inp.fill("")
            inp.fill(t)
            page.wait_for_timeout(120)
            try:
                focused = bool(inp.evaluate("e => document.activeElement === e"))
            except Exception:
                focused = False
            if not focused:
                try:
                    inp.focus()
                    page.wait_for_timeout(60)
                except Exception:
                    pass
            # v3.3.1: 페이지 전역 Enter 대신 입력칸 전용 키 입력(포커스 이동 시 발행·제출 오작동 방지)
            inp.press("Enter")
            page.wait_for_timeout(240)
            try:
                left = str(inp.input_value() or "").strip()
            except Exception:
                left = ""
            if left:
                rejected.append([t, "input_not_cleared"])
            else:
                accepted.append(t)
        except Exception as exc:
            rejected.append([t, "EXC:%s" % type(exc).__name__])
    page.wait_for_timeout(450)
    chips = _publish_panel_tag_chips(frame, page, wanted)
    missing = [t for t in wanted if t not in chips]
    ok = (len(missing) == 0)
    return {"ok": ok, "requested": wanted, "chips": chips, "chip_count": len(chips),
            "accepted": accepted, "rejected": rejected[:10], "missing": missing[:10],
            "placeholder": placeholder, "max_hint": max_hint, "official_unverified": TAG_UNVERIFIED_OFFICIAL,
            "error": "" if ok else "TAG_CHIP_MISMATCH"}


def _safe_json_name(tag):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(tag))[:80]


def _save_meta_dump(req_id, suffix, obj):
    try:
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        p = SHOTS_DIR / ("%s_%s.json" % (_safe_json_name(req_id), suffix))
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
        return p.name
    except Exception as exc:
        log("meta dump 저장 실패: %s", exc)
        return ""


def _load_saved_draft_for_readback(page, req_id, p):
    """새 글쓰기 화면에서 임시저장 목록을 열어 같은 제목의 글을 불러온다(삭제·발행 0)."""
    url = "https://blog.naver.com/%s/postwrite" % p["blog_id"]
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(2200)
    reason = detect_login_or_captcha(page)
    if reason:
        return None, reason
    fr = wait_editor(page, 20)
    if fr is None:
        return None, "EDITOR_NOT_FOUND"
    dismiss_autosave_popup(fr, page)
    count_btn = None
    for _root_name, root in _panel_roots(fr, page):
        try:
            loc = root.locator(SEL_SAVE_COUNT)
            n = int(loc.count())
        except Exception:
            n = 0
        for i in range(min(n, 3)):
            el = loc.nth(i)
            try:
                if el.is_visible():
                    count_btn = el
                    break
            except Exception:
                continue
        if count_btn is not None:
            break
    if count_btn is None:
        return None, "SAVE_COUNT_BUTTON_NOT_FOUND"
    safe_click(count_btn, "draft-list-open")
    page.wait_for_timeout(800)
    title_norm = " ".join(str(p.get("title") or "").split())
    key = title_norm[:18]
    seen_texts, full_matches, key_matches = [], {}, {}
    seen_ids = set()
    for sel in ("button[data-click-area='tpb*s.tlist']",
                "div[aria-label='임시저장 글 보기'] button",
                "ul[aria-label='임시저장된 글'] button[class*='article_button']",
                "button[class*='article_button']"):
        for _root_name, root in _panel_roots(fr, page):
            try:
                loc = root.locator(sel)
                n = int(loc.count())
            except Exception:
                n = 0
            for i in range(min(n, 30)):
                el = loc.nth(i)
                try:
                    if not el.is_visible():
                        continue
                    # v3.3.2: 여러 셀렉터가 같은 버튼을 중복 반환해도 DOM 요소 id 로 1개만 센다
                    eid = str(el.evaluate(
                        "e => { if (!e.__office09ReadbackId) e.__office09ReadbackId = 'rb' + Math.random().toString(36).slice(2); return e.__office09ReadbackId; }"
                    ) or "")
                    if not eid:
                        eid = "idx:%d" % i
                    if eid in seen_ids:
                        continue
                    seen_ids.add(eid)
                    txt = el.evaluate("e => (e.innerText || '').trim()") or ""
                    norm = " ".join(txt.split())
                    first = norm[:80]
                    if first and first not in seen_texts:
                        seen_texts.append(first)
                    if title_norm and title_norm in norm:
                        full_matches[eid] = el
                    elif key and key in norm:
                        key_matches[eid] = el
                except Exception:
                    continue
    if len(full_matches) > 1 or (not full_matches and len(key_matches) > 1):
        return None, "READBACK_AMBIGUOUS(full=%d key=%d items=%d)" % (len(full_matches), len(key_matches), len(seen_ids))
    match = next(iter(full_matches.values())) if len(full_matches) == 1 else (next(iter(key_matches.values())) if len(key_matches) == 1 else None)
    if match is None:
        return None, "DRAFT_ITEM_NOT_FOUND(items=%d)" % len(seen_texts)
    safe_click(match, "draft-load")
    page.wait_for_timeout(2200)
    fr2 = wait_editor(page, 15)
    if fr2 is None:
        return None, "DRAFT_EDITOR_NOT_FOUND"
    got_title = ""
    try:
        got_title = " ".join(str(fr2.locator(SEL_TITLE_PARA).first.inner_text() or "").split())
    except Exception:
        pass
    # v3.3.1: 제목 전체 정규화 일치만 인정(앞 18자 부분 일치 오인식 방지)
    if title_norm and got_title != title_norm:
        return None, "DRAFT_TITLE_MISMATCH(%r)" % got_title[:40]
    return fr2, "OK"


def _reopen_draft_meta_readback(page, req_id, p):
    """임시저장 후 대상을 다시 열어 카테고리·태그 칩 보존 여부를 읽기 전용으로 확인한다."""
    ctx = {"publish_panel_open_clicks": 0, "publish_clicks": 0}
    try:
        fr, why = _load_saved_draft_for_readback(page, req_id, p)
        if fr is None:
            return {"ok": False, "error": why}
        op = open_publish_panel_only(fr, page, ctx)
        if not op.get("opened"):
            return {"ok": False, "error": "OPEN_FAIL:%s" % str(op.get("error"))[:80]}
        page.wait_for_timeout(450)
        cat_display = _category_display_text(fr, page)
        wanted_tags = list(p.get("tags") or [])
        chips = _publish_panel_tag_chips(fr, page, wanted_tags)
        reopen_shot = _shot(page, req_id + "_V33_REOPEN")
        closed = _close_publish_panel(fr, page)
        dump = _save_meta_dump(req_id, "reopen_meta", {
            "req_id": req_id, "category_display": cat_display, "wanted_category": p.get("category") or "",
            "chips": chips, "wanted_tags": wanted_tags, "closed": bool(closed),
            "shot": reopen_shot,
            "open_clicks": ctx["publish_panel_open_clicks"], "publish_clicks": ctx["publish_clicks"],
        })
        if int(ctx.get("publish_clicks") or 0) != 0:
            raise UnsafeClick("재오픈 확인 중 최종 발행 클릭 발생 — 중단")
        cat_ok = True
        if p.get("category"):
            cat_ok = category_label_matches(cat_display, p.get("category"))
        tags_ok = all(t in chips for t in wanted_tags)
        return {"ok": bool(cat_ok and tags_ok and closed), "category": cat_display,
                "category_ok": bool(cat_ok), "chips": chips, "chip_count": len(chips),
                "tags_ok": bool(tags_ok), "closed": bool(closed),
                "open_clicks": ctx["publish_panel_open_clicks"],
                "publish_clicks": ctx["publish_clicks"], "dump": dump, "shot": reopen_shot}
    except UnsafeClick:
        raise
    except Exception as exc:
        return {"ok": False, "error": "EXC:%s:%s" % (type(exc).__name__, str(exc)[:100])}


def _run_publish_panel_meta(frame, page, req_id, p):
    """v3.3: category/tags 가 있을 때만 발행 패널을 열어 입력 → Escape → 임시저장만.

    최종 발행 버튼은 어떤 경로로도 클릭하지 않으며 publish_clicks==0 을 단언한다.
    """
    ctx = {"publish_panel_open_clicks": 0, "publish_clicks": 0}
    ok1, detail1 = click_draft_save(frame, page)
    if not ok1:
        shot = _shot(page, req_id + "_V33_SAVE1_FAIL")
        return "ERROR: PUBLISH_META SAVE_BEFORE_PANEL_FAIL (%s shot=%s)" % (str(detail1)[:60], shot or "-")
    op = open_publish_panel_only(frame, page, ctx)
    if not op.get("opened"):
        shot = _shot(page, req_id + "_V33_OPEN_FAIL")
        return "ERROR: PUBLISH_META OPEN_FAIL (%s shot=%s)" % (str(op.get("error"))[:80], shot or "-")
    page.wait_for_timeout(500)
    cat = {"ok": True, "skipped": True, "requested": p.get("category") or "", "after": ""}
    if p.get("category"):
        cat = select_publish_category(frame, page, p["category"])
        log("v3.3 카테고리: ok=%s requested=%r before=%r after=%r err=%s options=%d",
            cat.get("ok"), cat.get("requested"), cat.get("before"), cat.get("after"),
            cat.get("error") or "-", len(cat.get("options") or []))
    tag = {"ok": True, "skipped": True, "requested": list(p.get("tags") or []), "chips": [],
           "chip_count": 0, "missing": [], "max_hint": 0, "placeholder": ""}
    if p.get("tags"):
        if len(p["tags"]) > TAG_UNVERIFIED_OFFICIAL:
            log("v3.3 태그 상한 주의: 요청 %d개 > 공식 답변 %d개(미확인) — UI 문구 상한 %d개, 실측 로그로 확인",
                len(p["tags"]), TAG_UNVERIFIED_OFFICIAL, MAX_TAG_COUNT)
        tag = input_publish_tags(frame, page, p["tags"])
        log("v3.3 태그: ok=%s req=%d chips=%d missing=%s max_hint=%s ph=%r rejected=%s",
            tag.get("ok"), len(tag.get("requested") or []), int(tag.get("chip_count") or 0),
            tag.get("missing"), tag.get("max_hint") or "-", str(tag.get("placeholder") or "")[:32],
            tag.get("rejected"))
    tag_dom = _publish_panel_tag_dom_probe(frame, page, p.get("tags") or []) if p.get("tags") else []
    st = _publish_panel_state(frame, page)
    dump = _save_meta_dump(req_id, "tag_category_meta", {
        "req_id": req_id, "blog_id": p.get("blog_id"), "category": cat, "tags": tag,
        "tag_dom_probe": tag_dom,
        "panel_state": st, "open_clicks": ctx["publish_panel_open_clicks"],
        "publish_clicks": ctx["publish_clicks"],
    })
    shot = _shot(page, req_id + "_V33_META")
    closed = _close_publish_panel(frame, page)
    if not closed:
        shot2 = _shot(page, req_id + "_V33_NOT_CLOSED")
        return "ERROR: PUBLISH_META PANEL_NOT_CLOSED (cat_ok=%s tags_ok=%s shot=%s)" % (
            cat.get("ok"), tag.get("ok"), shot2 or "-")
    if int(ctx.get("publish_clicks") or 0) != 0:
        raise UnsafeClick("meta 처리 중 최종 발행 클릭 발생 — 중단")
    if not cat.get("ok") or not tag.get("ok"):
        return ("ERROR: PUBLISH_META_FAIL cat_ok=%s cat_err=%s cat_req=%r cat_after=%r options=%s "
                "tags_ok=%s tag_err=%s chips=%d/%d missing=%s closed=1 open_clicks=%d pub_clicks=%d dump=%s shot=%s") % (
            int(bool(cat.get("ok"))), cat.get("error") or "-", str(cat.get("requested") or "")[:30],
            str(cat.get("after") or "")[:30], "|".join(cat.get("options") or [])[:100] or "-",
            int(bool(tag.get("ok"))), tag.get("error") or "-", int(tag.get("chip_count") or 0),
            len(tag.get("requested") or []), ",".join(tag.get("missing") or [])[:80] or "-",
            ctx["publish_panel_open_clicks"], int(ctx.get("publish_clicks") or 0),
            dump or "-", shot or "-")
    ok2, detail2 = click_draft_save(frame, page)
    if int(ctx.get("publish_clicks") or 0) != 0:
        raise UnsafeClick("meta 임시저장 중 최종 발행 클릭 발생 — 중단")
    reopen = None
    if p.get("verify_reopen_meta", True):
        reopen = _reopen_draft_meta_readback(page, req_id, p)
        log("v3.3 재오픈 보존 확인: %s", json.dumps(reopen, ensure_ascii=False)[:300])
    shot3 = _shot(page, req_id + "_V33_DONE")
    line = ("OK: DRAFT_SAVED_META cat_req=%r cat_before=%r cat_after=%r cat_ok=%d cat_already=%d "
            "tags_req=%d chips=%d missing=%s tags_ok=%d max_hint=%s tag_limit_unverified=%s "
            "closed=1 open_clicks=%d pub_clicks=%d save1=%s save2=%s ") % (
        str(cat.get("requested") or "")[:30], str(cat.get("before") or "")[:30],
        str(cat.get("after") or _category_display_text(frame, page))[:30], int(bool(cat.get("ok"))),
        int(bool(cat.get("already"))), len(tag.get("requested") or []), int(tag.get("chip_count") or 0),
        ",".join(tag.get("missing") or [])[:60] or "-", int(bool(tag.get("ok"))),
        tag.get("max_hint") or "-", TAG_UNVERIFIED_OFFICIAL,
        ctx["publish_panel_open_clicks"], int(ctx.get("publish_clicks") or 0),
        str(detail1)[:32], ("Y" if ok2 else "N:" + str(detail2)[:24]))
    if reopen is not None:
        line += "reopen_ok=%d reopen_cat=%r reopen_chips=%d/%d reopen_err=%s " % (
            int(bool(reopen.get("ok"))), str(reopen.get("category") or "")[:30],
            int(reopen.get("chip_count") or 0), len(tag.get("requested") or []),
            str(reopen.get("error") or "-")[:50])
    line += "chips_list=%s dump=%s shot=%s" % (",".join(tag.get("chips") or [])[:100] or "-", dump or "-", shot3 or shot or "-")
    return line


def run_draft(payload, dry_run=False, show=False, probe_publish_panel=False):
    """페이로드 1건 → 결과 요약 문자열(OK: ... / ERROR: ...)."""
    bcfg = load_bridge_config()
    try:
        p = validate_payload(payload, bcfg["allowed_blog_ids"])
    except PayloadError as exc:
        return "ERROR: PAYLOAD_INVALID (%s)" % str(exc)[:180]
    ok_prep, prep_err = prepare_image_sources(p["blocks"])
    if not ok_prep:
        return "ERROR: %s" % prep_err
    req_id = p["req_id"] or ("draft-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    p["req_id"] = req_id
    try:
        from playwright.sync_api import sync_playwright  # noqa: WPS433
    except Exception:
        return "ERROR: PLAYWRIGHT_NOT_INSTALLED (PC에서 pip install playwright 1회 실행)"
    try:
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(
                str(PROFILE_DIR),
                channel=bcfg["chrome_channel"],
                headless=True,
                viewport={"width": 1440, "height": 950},
                locale="ko-KR",
                timezone_id="Asia/Seoul",
                ignore_default_args=["--enable-automation"],
                args=["--headless=new", "--disable-blink-features=AutomationControlled", "--no-first-run", "--no-default-browser-check"],
            )
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                page.set_default_timeout(PAGE_TIMEOUT_MS)
                url = "https://blog.naver.com/%s/postwrite" % p["blog_id"]
                log("#%s 글쓰기 화면 열기: %s", req_id, url)
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(2500)
                reason = detect_login_or_captcha(page)
                if reason:
                    shot = _shot(page, req_id + "_" + reason)
                    return "ERROR: %s (shot=%s)" % (reason, shot or "-")
                frame = wait_editor(page, 25)
                if frame is None:
                    reason = detect_login_or_captcha(page) or "EDITOR_NOT_FOUND"
                    shot = _shot(page, req_id + "_" + reason)
                    return "ERROR: %s (shot=%s)" % (reason, shot or "-")
                dismiss_autosave_popup(frame, page)
                fill_title(frame, page, p["title"])
                lines = blocks_text(p["blocks"])
                has_images = any((b.get("type") or "").lower() == "image" for b in p["blocks"])
                opts = {
                    "font_size": p.get("font_size") or "",
                    "quote_style": p.get("quote_style") or "",
                    "divider_style": p.get("divider_style") or "",
                }
                v3_active = bool(opts["font_size"] or opts["quote_style"] or opts["divider_style"] or p.get("map_count"))
                log("v3 옵션: font=%s quote=%s divider=%s map=%d", opts["font_size"] or "-", opts["quote_style"] or "-",
                    opts["divider_style"] or "-", int(p.get("map_count") or 0))
                if has_images or v3_active:
                    try:
                        fill_body_rich(ctx, frame, page, p["blocks"], p["format"], opts)
                    except ImageInsertError as exc:
                        shot = _shot(page, req_id + "_IMAGE_FAIL")
                        return "ERROR: IMAGE_INSERT_FAILED (%s shot=%s)" % (str(exc)[:140], shot or "-")
                elif p["format"] == "html":
                    fill_body_html(ctx, frame, page, p["blocks"])
                else:
                    fill_body_text(frame, page, lines)
                # 글자 크기 보정 패스(앞 단계 설정이 일부 문단에 안 붙었을 때만)
                if opts["font_size"]:
                    st0 = font_stats(frame, opts["font_size"])
                    try:
                        ftot0 = int(st0.get("total") or 0)
                        fok0 = int(st0.get("ok") or 0)
                    except Exception:
                        ftot0 = fok0 = 0
                    log("글자 크기 1차 확인: %d/%d 문단  bad=%s", fok0, ftot0, (st0.get("bad") or [])[:3])
                    if ftot0 and fok0 < ftot0:
                        fixed_n = fix_font_size_pass(frame, page, opts["font_size"])
                        st1 = font_stats(frame, opts["font_size"])
                        try:
                            fok1 = int(st1.get("ok") or 0)
                            ftot1 = int(st1.get("total") or 0)
                        except Exception:
                            fok1 = ftot1 = 0
                        log("글자 크기 보정 패스: %d개 문단 시도 → 최종 %d/%d  bad=%s",
                            fixed_n, fok1, ftot1, (st1.get("bad") or [])[:3])
                v = verify_text(frame, p["title"], p["blocks"], opts)
                if not v["ok"]:
                    shot = _shot(page, req_id + "_VERIFY_FAIL")
                    log("VERIFY 상세: title=%r got=%d exp=%d nocap=%d got_img=%d exp_img=%d quotes=%d/%d divs=%d/%d maps=%d/%d font=%d/%d preview=%r",
                        v.get("got_title"), v["got_len"], v["exp_len"], v.get("exp_nocap_len"),
                        v["got_imgs"], v["exp_imgs"], v.get("got_quotes", 0), v.get("exp_quotes", 0),
                        v.get("got_divs", 0), v.get("exp_divs", 0), v.get("got_maps", 0), v.get("exp_maps", 0),
                        v.get("font_ok_n", 0), v.get("font_total", 0), v.get("got_preview"))
                    return ("ERROR: VERIFY_MISMATCH (title_ok=%s body_ok=%s img_ok=%s quote_ok=%s divider_ok=%s map_ok=%s font_ok=%s "
                            "got=%d exp=%d got_img=%d exp_img=%d q=%d/%d d=%d/%d map=%d/%d font=%d/%d shot=%s)") % (
                        int(v["title_ok"]), int(v["body_ok"]), int(v["img_ok"]), int(v.get("quote_ok", True)),
                        int(v.get("divider_ok", True)), int(v.get("map_ok", True)), int(v.get("font_ok", True)),
                        v["got_len"], v["exp_len"], v["got_imgs"], v["exp_imgs"],
                        v.get("got_quotes", 0), v.get("exp_quotes", 0), v.get("got_divs", 0), v.get("exp_divs", 0),
                        v.get("got_maps", 0), v.get("exp_maps", 0), v.get("font_ok_n", 0), v.get("font_total", 0),
                        shot or "-")
                if probe_publish_panel or p.get("probe_publish_panel"):
                    return _run_publish_panel_probe(frame, page, req_id, p)
                if dry_run:
                    shot = _shot(page, req_id + "_DRYRUN")
                    return ("OK: DRY_RUN_OK title=%d자 body=%d자 img=%d q=%d/%d d=%d/%d map=%d/%d font=%d/%d paras=%d shot=%s") % (
                        len(p["title"]), p["total_chars"], v["got_imgs"], v.get("got_quotes", 0), v.get("exp_quotes", 0),
                        v.get("got_divs", 0), v.get("exp_divs", 0), v.get("got_maps", 0), v.get("exp_maps", 0),
                        v.get("font_ok_n", 0), v.get("font_total", 0), v["got_paras"], shot or "-")
                if p.get("category") or p.get("tags"):
                    return _run_publish_panel_meta(frame, page, req_id, p)
                ok, detail = click_draft_save(frame, page)
                shot = _shot(page, req_id + ("_SAVED" if ok else "_SAVE_UNCONFIRMED"))
                if not ok:
                    return "WARN: SAVE_CLICKED_UNCONFIRMED (%s shot=%s)" % (detail, shot or "-")
                return ("OK: DRAFT_SAVED title=%d자 body=%d자 fmt=%s img=%d q=%d/%d d=%d/%d map=%d/%d font=%d/%d (%s shot=%s)") % (
                    len(p["title"]), p["total_chars"], p["format"], v["got_imgs"],
                    v.get("got_quotes", 0), v.get("exp_quotes", 0), v.get("got_divs", 0), v.get("exp_divs", 0),
                    v.get("got_maps", 0), v.get("exp_maps", 0), v.get("font_ok_n", 0), v.get("font_total", 0),
                    detail, shot or "-")
            finally:
                if show:
                    try:
                        input("브라우저를 확인한 뒤 Enter 를 누르면 창이 닫힙니다...")
                    except Exception:
                        pass
                try:
                    ctx.close()
                except Exception:
                    pass
    except UnsafeClick as exc:
        return "ERROR: UNSAFE_CLICK_BLOCKED (%s)" % str(exc)[:160]
    except Exception as exc:
        log("run_draft 예외:\n%s", traceback.format_exc())
        return "ERROR: EXCEPTION %s: %s" % (type(exc).__name__, str(exc)[:160])


# ── 상태 파일 · 중복 방지 ────────────────────────────────────────────────
def load_state():
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("handled"), dict):
            return data
    except Exception:
        pass
    return {"handled": {}}


def save_state(st):
    handled = st.get("handled") or {}
    if len(handled) > MAX_HANDLED:
        keep = sorted(handled.items(), key=lambda kv: kv[1].get("at") or 0)[-MAX_HANDLED:]
        st["handled"] = dict(keep)
    try:
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(STATE_FILE))
    except Exception as exc:
        log("state 저장 실패: %s", exc)


def _pid_alive(pid):
    """PID 생존 확인. Windows 에서는 os.kill(pid, 0) 이 TerminateProcess 로 이어질 수 있어
    OpenProcess+GetExitCodeProcess(STILL_ACTIVE=259) 로만 본다(v3.2 안전 수정)."""
    try:
        pid = int(pid)
    except Exception:
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            k32 = ctypes.windll.kernel32
            k32.OpenProcess.restype = wintypes.HANDLE
            k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
            k32.CloseHandle.argtypes = [wintypes.HANDLE]
            h = k32.OpenProcess(0x1000 | 0x00100000, False, pid)  # QUERY_LIMITED_INFORMATION|SYNCHRONIZE
            if not h:
                return False
            try:
                code = wintypes.DWORD(0)
                if k32.GetExitCodeProcess(h, ctypes.byref(code)):
                    return int(code.value) == 259  # STILL_ACTIVE
                return True
            finally:
                k32.CloseHandle(h)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def acquire_lock():
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    if PID_FILE.exists():
        try:
            old = int(PID_FILE.read_text(encoding="utf-8").strip())
        except Exception:
            old = 0
        if old and old != os.getpid() and _pid_alive(old):
            raise RuntimeError("이미 다른 워커가 실행 중입니다 (PID %d)" % old)
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")


def release_lock():
    try:
        if PID_FILE.exists() and PID_FILE.read_text(encoding="utf-8").strip() == str(os.getpid()):
            PID_FILE.unlink()
    except Exception:
        pass


# ── 위키 요청 1건 처리 ───────────────────────────────────────────────────
def _one_line(s, limit=420):
    t = " ".join(str(s or "").split())
    return t if len(t) <= limit else t[: limit - 1] + "…"


def process_wiki_request(cfg, st, raw):
    """새 요청 1건이면 처리하고 True. 처리 대상 아니면 False."""
    req = parse_request(raw)
    if req is None:
        return False
    req_id = req.get("req_id")
    if not req_id:
        bad = "BADREQ-" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
        if bad in st["handled"]:
            return False
        msg = "DONE:%s | ERROR: INVALID_REQUEST_FORMAT" % bad
        try:
            wiki_save(cfg, msg)
        except Exception as exc:
            log("결과 기록 실패: %s", exc)
            return False
        st["handled"][bad] = {"phase": "done", "at": time.time(), "result": msg}
        save_state(st)
        log("형식 오류 요청 기록: %s", bad)
        return True
    ent = st["handled"].get(req_id)
    if ent:
        if ent.get("phase") == "dispatched":
            msg = "DONE:%s | ERROR: INTERRUPTED_RESTART" % req_id
            try:
                wiki_save(cfg, msg)
            except Exception as exc:
                log("결과 기록 실패: %s", exc)
                return False
            ent.update(phase="done", at=time.time(), result=msg)
            save_state(st)
            log("중단된 요청 재시작 감지 → 재실행 없이 기록: %s", req_id)
            return True
        return False  # 이미 처리한 req_id
    # 페이로드 확보
    payload = req.get("payload")
    if payload is None and req.get("artifact_id"):
        try:
            content = fetch_artifact(cfg, req["artifact_id"])
        except Exception as exc:
            log("아티팩트 조회 실패: %s", exc)
            return False
        if not content:
            msg = "DONE:%s | ERROR: ARTIFACT_NOT_FOUND (%s)" % (req_id, req["artifact_id"])
            wiki_save(cfg, msg)
            st["handled"][req_id] = {"phase": "done", "at": time.time(), "result": msg}
            save_state(st)
            return True
        try:
            payload = json.loads(content)
        except Exception as exc:
            msg = "DONE:%s | ERROR: ARTIFACT_NOT_JSON (%s)" % (req_id, str(exc)[:80])
            wiki_save(cfg, msg)
            st["handled"][req_id] = {"phase": "done", "at": time.time(), "result": msg}
            save_state(st)
            return True
    if payload is None:
        msg = "DONE:%s | ERROR: NO_PAYLOAD (artifact_id 필요)" % req_id
        wiki_save(cfg, msg)
        st["handled"][req_id] = {"phase": "done", "at": time.time(), "result": msg}
        save_state(st)
        return True
    st["handled"][req_id] = {"phase": "dispatched", "at": time.time(), "result": ""}
    save_state(st)
    log("요청 처리 시작: %s (blog=%s, fmt=%s)", req_id, payload.get("blog_id"), payload.get("format") or "text")
    result = run_draft(payload)
    msg = "DONE:%s | %s" % (req_id, _one_line(result))
    try:
        wiki_save(cfg, msg)
    except Exception as exc:
        log("결과 기록 실패(다음 폴링에 재시도되지 않음 — state 확인): %s", exc)
    st["handled"][req_id].update(phase="done", at=time.time(), result=_one_line(result))
    save_state(st)
    log("요청 결과: %s", _one_line(result))
    return True


def _file_mtime(p):
    try:
        return os.path.getmtime(str(p))
    except Exception:
        return 0.0


def _file_sha16(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
    except Exception:
        return ""


def _maybe_autoreload(self_path, last_mtime, settle_s=1.0):
    """코드 파일 mtime 변경 감지 → 안정화 대기 → py_compile 검증.

    반환 (should_reload, new_mtime). 예외를 밖으로 던지지 않아 워커가 죽지 않는다.
    py_compile 실패 시 구버전을 계속 실행하고 mtime 만 갱신해 로그 스팸을 막는다.
    """
    try:
        cur = _file_mtime(self_path)
        if cur <= 0 or cur == last_mtime:
            return False, last_mtime
        time.sleep(settle_s)  # 파일 쓰기 안정화
        cur2 = _file_mtime(self_path)
        if cur2 <= 0 or cur2 == last_mtime:
            return False, last_mtime
        try:
            py_compile.compile(str(self_path), doraise=True)
        except Exception as exc:
            log("자동 재로딩 보류: py_compile 실패 — 구버전 계속 실행 (%s)", str(exc)[:160])
            return False, cur2
        log("자동 재로딩 감지: %s 변경 (mtime %.0f→%.0f, sha16=%s) — 재시작",
            Path(self_path).name, last_mtime, cur2, _file_sha16(self_path))
        return True, cur2
    except Exception as exc:
        log("자동 재로딩 점검 예외(계속): %s", str(exc)[:120])
        return False, last_mtime


# ── v3.2: 무인 자동 갱신 (24차 P0 A안) ────────────────────────────────────
def _ulog(msg, *args):
    """자동 갱신 전용 로그(logs/update.log) + 워커 로그 한 줄."""
    text = (msg % args) if args else str(msg)
    line = "[%s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text)
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        with open(UPDATE_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    try:
        log("자동갱신: %s", text)
    except Exception:
        pass


def _read_json_file(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_json_atomic(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("%s.%d.%s.tmp" % (p.name, os.getpid(), secrets.token_hex(3)))
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(str(tmp), str(p))


def _sha256_file(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    except Exception:
        return ""


def _parse_version(v):
    """"3.2.0" / "3.2" → (3, 2, 0) · 해석 불가면 None."""
    m = re.fullmatch(r"\s*v?(\d{1,4}(?:\.\d{1,4}){0,3})\s*", str(v or ""))
    if not m:
        return None
    parts = [int(x) for x in m.group(1).split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def _version_lt(a, b):
    pa, pb = _parse_version(a), _parse_version(b)
    if pa is None or pb is None:
        return False   # 해석 불가 비교는 '미달 아님'(통과) — 차단은 manifest 검증이 따로 한다
    return pa < pb


def validate_update_manifest(obj):
    """manifest schema 검증 → 정규화 dict 또는 ValueError (a46-like 경로 탈출 0)."""
    if not isinstance(obj, dict):
        raise ValueError("not_object")
    if obj.get("schema") != 1:
        raise ValueError("schema!=1")
    if str(obj.get("name") or "") != UPDATE_NAME:
        raise ValueError("name_mismatch")
    seq = obj.get("deploy_seq")
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 1:
        raise ValueError("deploy_seq")
    ver = str(obj.get("code_version") or "").strip()
    if not ver or len(ver) > 40 or not re.fullmatch(r"[A-Za-z0-9._-]+", ver):
        raise ValueError("code_version")
    f = obj.get("file")
    if not isinstance(f, dict):
        raise ValueError("file")
    path = str(f.get("path") or "")
    if not UPDATE_PATH_RE.match(path) or ".." in path or path.startswith("/"):
        raise ValueError("file.path")
    sha = str(f.get("sha256") or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("file.sha256")
    size = f.get("size")
    if isinstance(size, bool) or not isinstance(size, int) or size <= 0 or size > UPDATE_MAX_BYTES:
        raise ValueError("file.size")
    mfv = str(obj.get("min_from_version") or "").strip()
    if mfv and _parse_version(mfv) is None:
        raise ValueError("min_from_version")
    if obj.get("selftest") is False:
        raise ValueError("selftest=false")
    sig = str(obj.get("sig") or "").strip()
    if sig:
        # Ed25519 공개키·검증기 미보관(2026-12-30) → 서명 있는 매니페스트는 검증 불가이므로 거부(가짜 검증 금지).
        raise ValueError("sig_present_but_no_verifier")
    return {
        "schema": 1,
        "deploy_seq": seq,
        "code_version": ver,
        "min_from_version": mfv,
        "path": path,
        "sha256": sha,
        "size": size,
        "selftest": True,
        "notes": str(obj.get("notes") or "")[:200],
        "sig": "",
        "sig_policy": str(obj.get("sig_policy") or "warn")[:20],
    }


def decide_update(manifest, state, current_version, current_sha256, now=None):
    """갱신 판정 순수 함수: apply | already | skip + reason."""
    now = time.time() if now is None else float(now)
    if not isinstance(manifest, dict):
        return {"action": "skip", "reason": "no_manifest"}
    mfv = manifest.get("min_from_version") or ""
    if mfv and _version_lt(current_version, mfv):
        return {"action": "skip", "reason": "min_from_version(current=%s<min=%s)" % (current_version, mfv)}
    last_seq = 0
    try:
        last_seq = int((state or {}).get("last_applied_seq") or 0)
    except Exception:
        last_seq = 0
    if int(manifest.get("deploy_seq") or 0) <= last_seq:
        return {"action": "skip", "reason": "deploy_seq<=last_applied_seq(%d<=%d)" % (int(manifest.get("deploy_seq") or 0), last_seq)}
    if current_sha256 and manifest.get("sha256") == current_sha256:
        return {"action": "already", "reason": "sha256_equals_current"}
    att = ((state or {}).get("attempts") or {}).get(str(manifest.get("sha256") or "")[:16]) or {}
    try:
        cnt = int(att.get("count") or 0)
        at = float(att.get("at") or 0)
    except Exception:
        cnt, at = 0, 0.0
    if cnt >= UPDATE_FAIL_LIMIT and (now - at) < UPDATE_FAIL_WINDOW:
        return {"action": "skip", "reason": "quarantined(attempts=%d)" % cnt}
    return {"action": "apply", "reason": "ok"}


def _record_update_attempt_in_state(state, sha, reason, now=None):
    now = time.time() if now is None else float(now)
    key = str(sha or "")[:16]
    att = state.setdefault("attempts", {})
    ent = att.get(key) or {}
    try:
        cnt = int(ent.get("count") or 0)
        at = float(ent.get("at") or 0)
    except Exception:
        cnt, at = 0, 0.0
    if now - at > UPDATE_FAIL_WINDOW:
        cnt = 0
    att[key] = {"count": cnt + 1, "at": now}
    state["last_error"] = str(reason or "")[:240]
    for k, v in list(att.items()):
        if k == key:
            continue
        try:
            if now - float((v or {}).get("at") or 0) > UPDATE_FAIL_WINDOW:
                del att[k]
        except Exception:
            pass
    return att[key]


def _update_state_mark_success(st, ver, sha, seq):
    st["current_version"] = str(ver)
    st["current_sha256"] = str(sha)
    st["last_applied_seq"] = int(seq)
    st["last_error"] = ""
    st["pending"] = None
    try:
        st.get("attempts", {}).pop(str(sha)[:16], None)
    except Exception:
        pass
    return st


def load_update_state():
    d = _read_json_file(UPDATE_STATE_FILE)
    if not isinstance(d, dict):
        d = {}
    d.setdefault("current_version", WORKER_VERSION)
    d.setdefault("current_sha256", _sha256_file(MAIN_WORKER_FILE))
    d.setdefault("last_applied_seq", 0)
    d.setdefault("last_check_at", 0)
    d.setdefault("last_error", "")
    d.setdefault("attempts", {})
    d.setdefault("pending", None)
    return d


def save_update_state(st):
    try:
        _write_json_atomic(UPDATE_STATE_FILE, st)
    except Exception as exc:
        log("update_state 저장 실패: %s", exc)


def auto_update_enabled():
    """킬스위치: env NAVER_AUTO_UPDATE=0 또는 logs/auto_update.off 파일."""
    try:
        if str(os.environ.get("NAVER_AUTO_UPDATE", "1")).strip() == "0":
            return False
    except Exception:
        pass
    try:
        if UPDATE_OFF_FILE.exists():
            return False
    except Exception:
        pass
    return True


def _update_skip_hashes():
    out = set()
    try:
        if UPDATE_SKIP_FILE.exists():
            for line in UPDATE_SKIP_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
                t = line.strip().split()[0][:16] if line.strip() else ""
                if t:
                    out.add(t)
    except Exception:
        pass
    return out


def _update_http_get(url, timeout=UPDATE_HTTP_TIMEOUT, max_bytes=UPDATE_MAX_MANIFEST_BYTES):
    sep = "&" if "?" in url else "?"
    full = url + sep + "t=%d" % int(time.time() * 1000)
    req = urllib.request.Request(full, headers={
        "User-Agent": "naver-draft-worker/%s" % WORKER_VERSION,
        "Cache-Control": "no-cache",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("response_too_large")
    return data


def fetch_update_manifest():
    """GitHub raw → 실패 시 Pages 미러 순서로 manifest 조회. 반환 (obj|None, base_url, err)."""
    cands = [UPDATE_MANIFEST_URL]
    if UPDATE_MANIFEST_FALLBACK_URL and UPDATE_MANIFEST_FALLBACK_URL not in cands:
        cands.append(UPDATE_MANIFEST_FALLBACK_URL)
    errs = []
    for i, url in enumerate(cands):
        try:
            raw = _update_http_get(url, UPDATE_HTTP_TIMEOUT, UPDATE_MAX_MANIFEST_BYTES)
            obj = json.loads(raw.decode("utf-8"))
            base = url.rsplit("/", 1)[0] + "/"
            return obj, base, ""
        except Exception as exc:
            errs.append("%s=%s:%s" % (("raw" if i == 0 else "pages"), type(exc).__name__, str(exc)[:60]))
    return None, "", " | ".join(errs)[:240]


def _verify_update_candidate(path, man):
    """새 파일 사전 검증(py_compile → WORKER_VERSION 리터럴 → --selftest). 통과면 ''. """
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        py_compile.compile(str(path), cfile=str(LOGS_DIR / "update_compile_check.pyc"), doraise=True)
    except Exception as exc:
        return "py_compile_fail: " + str(exc)[:120]
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return "read_fail: " + str(exc)[:80]
    m = re.search(r'^WORKER_VERSION\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if not m or m.group(1) != man.get("code_version"):
        return "version_literal_mismatch(%s!=%s)" % ((m.group(1) if m else "-"), man.get("code_version"))
    try:
        p = subprocess.run([sys.executable, str(path), "--selftest"], cwd=str(BRIDGE_DIR),
                           capture_output=True, timeout=UPDATE_SELFTEST_TIMEOUT)
    except Exception as exc:
        return "selftest_exec_fail: " + str(exc)[:120]
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    if p.returncode != 0 or "SELFTEST_OK" not in out:
        return "selftest_fail rc=%s tail=%s" % (p.returncode, " ".join(out.strip().split())[-120:])
    return ""


def _launch_detached(argv, cwd):
    kwargs = dict(cwd=str(cwd), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL, close_fds=True)
    if os.name == "nt":
        kwargs["creationflags"] = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                   | getattr(subprocess, "DETACHED_PROCESS", 0))
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(argv, **kwargs)


def _delegate_to_guardian(man):
    """txn 기록 → 현재 워커를 logs/update_guardian.py 로 복사 → detached 기동."""
    from_sha = _sha256_file(MAIN_WORKER_FILE)
    txn = {
        "txn_id": secrets.token_hex(6),
        "created_at": time.time(),
        "from_pid": os.getpid(),
        "from_version": WORKER_VERSION,
        "from_sha256": from_sha,
        "to_version": man["code_version"],
        "to_sha256": man["sha256"],
        "to_size": man["size"],
        "deploy_seq": man["deploy_seq"],
        "bridge_dir": str(BRIDGE_DIR),
        "main_file": str(MAIN_WORKER_FILE),
        "new_file": str(UPDATE_NEW_FILE),
        "bak_file": str(UPDATE_BAK_FILE),
        "pid_file": str(PID_FILE),
        "state_file": str(UPDATE_STATE_FILE),
        "beacon_file": str(UPDATE_BEACON_FILE),
        "txn_file": str(UPDATE_TXN_FILE),
        "update_log": str(UPDATE_LOG_FILE),
        "python_exe": sys.executable,
    }
    try:
        _write_json_atomic(UPDATE_TXN_FILE, txn)
        shutil.copyfile(str(MAIN_WORKER_FILE), str(UPDATE_GUARDIAN_FILE))
    except Exception as exc:
        _ulog("guardian 준비 실패: %s — txn 삭제, 현 버전 계속", str(exc)[:160])
        try:
            UPDATE_TXN_FILE.unlink()
        except Exception:
            pass
        return "guardian_prepare_fail"
    try:
        _launch_detached([sys.executable, str(UPDATE_GUARDIAN_FILE), "--apply-update", str(UPDATE_TXN_FILE)], BRIDGE_DIR)
    except Exception as exc:
        _ulog("guardian 기동 실패: %s — txn 삭제, 현 버전 계속", str(exc)[:160])
        try:
            UPDATE_TXN_FILE.unlink()
        except Exception:
            pass
        return "guardian_spawn_fail"
    _ulog("txn=%s guardian 기동 완료 — seq=%d ver=%s sha16=%s (guardian 가 교체·beacon·롤백 수행)",
          txn["txn_id"], man["deploy_seq"], man["code_version"], man["sha256"][:16])
    return "delegate"


def check_and_apply_update(now=None):
    """idle 1회 점검. 반환: disabled|interval|fetch_fail|invalid|skip|already|skipped|...
    'delegate' 이면 guardian 에게 교체를 맡겼으니 호출자(cmd_watch)가 락을 풀고 종료한다."""
    if not auto_update_enabled():
        return "disabled"
    now = time.time() if now is None else float(now)
    st = load_update_state()
    try:
        last = float(st.get("last_check_at") or 0)
    except Exception:
        last = 0.0
    if now - last < UPDATE_INTERVAL:
        return "interval"
    st["last_check_at"] = now
    save_update_state(st)
    obj, base, err = fetch_update_manifest()
    if obj is None:
        st["last_error"] = ("manifest_fetch: " + err)[:240]
        save_update_state(st)
        _ulog("manifest 조회 실패: %s", err[:200])
        return "fetch_fail"
    try:
        man = validate_update_manifest(obj)
    except ValueError as exc:
        st["last_error"] = ("manifest_invalid: " + str(exc))[:240]
        save_update_state(st)
        _ulog("manifest 검증 거부: %s", str(exc)[:160])
        return "invalid"
    cur_sha = _sha256_file(MAIN_WORKER_FILE)
    dec = decide_update(man, st, WORKER_VERSION, cur_sha, now)
    act = dec.get("action")
    _ulog("manifest 확인 seq=%d ver=%s sha16=%s → %s (%s) [현재 v%s]",
          man["deploy_seq"], man["code_version"], man["sha256"][:16], act, dec.get("reason"), WORKER_VERSION)
    if act == "skip":
        return "skip"
    if act == "already":
        _update_state_mark_success(st, man["code_version"], man["sha256"], man["deploy_seq"])
        save_update_state(st)
        return "already"
    if man["sha256"][:16] in _update_skip_hashes():
        _ulog("auto_update.skip 에 있는 해시 — 건너뜀 %s", man["sha256"][:16])
        return "skipped"
    try:
        data = _update_http_get(base + man["path"], UPDATE_FILE_TIMEOUT, UPDATE_MAX_BYTES)
    except Exception as exc:
        _record_update_attempt_in_state(st, man["sha256"], "file_fetch_fail: %s:%s" % (type(exc).__name__, str(exc)[:80]), now)
        save_update_state(st)
        _ulog("새 파일 다운로드 실패: %s %s", type(exc).__name__, str(exc)[:120])
        return "file_fetch_fail"
    got_sha = hashlib.sha256(data).hexdigest()
    if len(data) != man["size"] or got_sha != man["sha256"]:
        _record_update_attempt_in_state(st, man["sha256"], "integrity_mismatch len=%d/%d sha=%s" % (len(data), man["size"], got_sha[:16]), now)
        save_update_state(st)
        _ulog("무결성 불일치(거부): len=%d/%d sha16=%s(기대 %s)", len(data), man["size"], got_sha[:16], man["sha256"][:16])
        return "integrity_mismatch"
    try:
        tmp_new = UPDATE_NEW_FILE.with_name(UPDATE_NEW_FILE.name + ".tmp")
        with open(tmp_new, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(str(tmp_new), str(UPDATE_NEW_FILE))
    except Exception as exc:
        _record_update_attempt_in_state(st, man["sha256"], "new_write_fail: " + str(exc)[:120], now)
        save_update_state(st)
        _ulog("`.new` 저장 실패: %s", str(exc)[:120])
        return "new_write_fail"
    v_err = _verify_update_candidate(UPDATE_NEW_FILE, man)
    if v_err:
        try:
            UPDATE_NEW_FILE.unlink()
        except Exception:
            pass
        _record_update_attempt_in_state(st, man["sha256"], v_err, now)
        save_update_state(st)
        _ulog("사전 검증 거부: %s — 현 버전 계속", v_err[:160])
        return "verify_fail"
    st["pending"] = {"deploy_seq": man["deploy_seq"], "code_version": man["code_version"], "sha256": man["sha256"]}
    save_update_state(st)
    res = _delegate_to_guardian(man)
    if res != "delegate":
        st["pending"] = None
        try:
            UPDATE_NEW_FILE.unlink()
        except Exception:
            pass
        _record_update_attempt_in_state(st, man["sha256"], res, now)
        save_update_state(st)
    return res


def _write_update_beacon():
    try:
        _write_json_atomic(UPDATE_BEACON_FILE, {
            "version": WORKER_VERSION,
            "sha256": _sha256_file(MAIN_WORKER_FILE),
            "pid": os.getpid(),
            "at": time.time(),
        })
    except Exception as exc:
        log("beacon 기록 실패: %s", exc)


def _recover_update_txn_on_start():
    """전원 손실·크래시 복구: 시작 시 update_txn.json 잔존 정리(성공/실패/폐기)."""
    try:
        if not UPDATE_TXN_FILE.exists():
            return ""
        txn = _read_json_file(UPDATE_TXN_FILE) or {}
        my_sha = _sha256_file(MAIN_WORKER_FILE)
        to_sha = str(txn.get("to_sha256") or "")
        from_sha = str(txn.get("from_sha256") or "")
        st = load_update_state()
        tid = str(txn.get("txn_id") or "")[:8]
        if my_sha and my_sha == to_sha:
            _update_state_mark_success(st, str(txn.get("to_version") or WORKER_VERSION), to_sha, int(txn.get("deploy_seq") or 0))
            save_update_state(st)
            _ulog("txn 잔존 복구: 신 버전으로 기동 확인 → 성공 처리 txn=%s", tid)
        elif my_sha and my_sha == from_sha:
            _record_update_attempt_in_state(st, to_sha, "txn_leftover_old_code_running")
            save_update_state(st)
            _ulog("txn 잔존 복구: 구 버전으로 기동 확인 → 실패 기록 txn=%s", tid)
        else:
            _ulog("txn 잔존 폐기: 현재 해시가 txn 과 불일치 txn=%s", tid)
        UPDATE_TXN_FILE.unlink()
    except Exception as exc:
        log("txn 잔존 복구 예외(계속): %s", str(exc)[:160])
    return ""


def _guardian_gl(log_path, txn_id, msg):
    line = "[%s] [guardian %s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), str(txn_id or "")[:8], msg)
    try:
        with open(str(log_path), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _guardian_terminate(pid):
    try:
        if pid and _pid_alive(int(pid)):
            os.kill(int(pid), 15)
            time.sleep(0.5)
            if _pid_alive(int(pid)):
                os.kill(int(pid), 9)
    except Exception:
        pass


def cmd_guardian_apply(txn_path):
    """독립 guardian: 구 PID 종료 확인 → .bak → os.replace → 신 워커 기동 → beacon 30초 →
    성공 state 기록 / 실패 .bak 롤백·구 코드 재기동. 반환 0=성공, 그 외 실패 코드."""
    txn_path = Path(txn_path)
    txn = _read_json_file(txn_path) or {}
    if not txn.get("main_file") or not txn.get("to_sha256"):
        return 2
    log_path = txn.get("update_log") or txn_path.parent / "update.log"
    tid = txn.get("txn_id")
    def gl(msg):
        _guardian_gl(log_path, tid, msg)

    main = Path(txn["main_file"])
    new = Path(txn["new_file"])
    bak = Path(txn["bak_file"])
    pid_file = Path(txn["pid_file"])
    state_file = Path(txn["state_file"])
    beacon_file = Path(txn["beacon_file"])
    txn_file = Path(txn.get("txn_file") or txn_path)
    bridge = Path(txn["bridge_dir"])
    py = txn.get("python_exe") or sys.executable
    to_sha = str(txn["to_sha256"])
    to_ver = str(txn.get("to_version") or "")
    seq = int(txn.get("deploy_seq") or 0)
    from_pid = int(txn.get("from_pid") or 0)
    from_sha = str(txn.get("from_sha256") or "")
    gl("시작 from_pid=%s → seq=%d ver=%s sha16=%s" % (from_pid, seq, to_ver, to_sha[:16]))

    def load_state_raw():
        d = _read_json_file(state_file)
        if not isinstance(d, dict):
            d = {}
        d.setdefault("current_version", txn.get("from_version") or WORKER_VERSION)
        d.setdefault("current_sha256", from_sha)
        d.setdefault("last_applied_seq", 0)
        d.setdefault("last_check_at", 0)
        d.setdefault("last_error", "")
        d.setdefault("attempts", {})
        d.setdefault("pending", None)
        return d

    def save_state_raw(st):
        try:
            _write_json_atomic(state_file, st)
        except Exception as exc:
            gl("state 저장 실패: %s" % str(exc)[:120])

    def relaunch(label):
        try:
            p = _launch_detached([py, str(main), "--watch"], bridge)
            gl("%s 기동 pid=%s" % (label, getattr(p, "pid", None)))
            return p
        except Exception as exc:
            gl("%s 기동 실패: %s" % (label, str(exc)[:120]))
            return None

    # 1) 구 워커 PID 종료 대기(최대 15초)
    deadline = time.time() + 15
    while time.time() < deadline and from_pid and _pid_alive(from_pid):
        time.sleep(0.25)
    if from_pid and _pid_alive(from_pid):
        gl("중단: 구 워커 PID %d 가 15초 안에 종료되지 않음 — 파일 무변경" % from_pid)
        return 3
    # 다른 살아있는 워커 PID 가 있으면 중단(중복 인스턴스 차단)
    other = 0
    try:
        if pid_file.exists():
            other = int((pid_file.read_text(encoding="utf-8").strip() or "0"))
    except Exception:
        other = 0
    if other and other != from_pid and _pid_alive(other):
        gl("중단: 다른 살아있는 워커 PID %d 발견 — 중복 위험, 파일 무변경" % other)
        return 3
    if other == from_pid:
        try:
            pid_file.unlink()
        except Exception:
            pass

    # 2) .new 검증
    if not new.exists() or _sha256_file(new) != to_sha:
        gl("실패: .new 없음/해시 불일치 — 구 버전 유지·재기동")
        try:
            txn_file.unlink()
        except Exception:
            pass
        relaunch("구 버전")
        return 4

    # 3) .bak 생성(직전 정상본 1개 보존)
    try:
        tmp_bak = bak.with_name(bak.name + ".tmp")
        shutil.copyfile(str(main), str(tmp_bak))
        os.replace(str(tmp_bak), str(bak))
    except Exception as exc:
        gl("백업 실패(계속): %s" % str(exc)[:120])

    # 4) 원자적 교체(같은 볼륨)
    try:
        os.replace(str(new), str(main))
    except Exception as exc:
        gl("교체 실패: %s — 구 파일 그대로 재기동" % str(exc)[:160])
        st = load_state_raw()
        _record_update_attempt_in_state(st, to_sha, "replace_failed: " + str(exc)[:100])
        save_state_raw(st)
        try:
            txn_file.unlink()
        except Exception:
            pass
        relaunch("구 버전(교체 실패 복구)")
        return 5
    gl("교체 완료 os.replace(new→main)")

    # 5) 신 워커 기동 + beacon 30초 대기
    proc = relaunch("신 버전")
    ok = False
    bc = None
    deadline = time.time() + UPDATE_BEACON_WAIT
    while time.time() < deadline:
        bc = _read_json_file(beacon_file) or {}
        try:
            ok = (bc.get("sha256") == to_sha and str(bc.get("version") or "") == to_ver
                  and isinstance(bc.get("pid"), int) and _pid_alive(bc["pid"]))
        except Exception:
            ok = False
        if ok:
            break
        if proc is not None and proc.poll() is not None and not ok:
            # 자식이 이미 종료 — 더 기다리지 않는다
            break
        time.sleep(0.5)

    if ok:
        gl("성공: beacon 확인 pid=%s ver=%s sha16=%s" % (bc.get("pid"), bc.get("version"), to_sha[:16]))
        st = load_state_raw()
        _update_state_mark_success(st, to_ver, to_sha, seq)
        save_state_raw(st)
        try:
            txn_file.unlink()
        except Exception:
            pass
        return 0

    # 6) 실패 → 자식 종료 · .bak 복원 · 구 코드 재기동
    gl("실패: beacon %d초 미확인 — 롤백 시작" % UPDATE_BEACON_WAIT)
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    bc = _read_json_file(beacon_file) or {}
    try:
        bpid = int(bc.get("pid") or 0)
        if bpid and bpid != from_pid and _pid_alive(bpid):
            _guardian_terminate(bpid)
    except Exception:
        pass
    restored = False
    try:
        if bak.exists() and _sha256_file(bak) == from_sha:
            tmp_rs = main.with_name(main.name + ".restore.tmp")
            shutil.copyfile(str(bak), str(tmp_rs))
            os.replace(str(tmp_rs), str(main))
            restored = True
        else:
            gl("롤백 주의: .bak 없음/해시 불일치 — main 그대로 둠")
    except Exception as exc:
        gl("롤백 복원 실패: %s" % str(exc)[:120])
    try:
        if pid_file.exists():
            pid_file.unlink()
    except Exception:
        pass
    st = load_state_raw()
    _record_update_attempt_in_state(st, to_sha, "beacon_timeout_rollback restored=%s" % restored)
    st["pending"] = None
    save_state_raw(st)
    try:
        txn_file.unlink()
    except Exception:
        pass
    relaunch("구 버전(롤백 후)")
    return 6


def cmd_watch(once=False):
    acquire_lock()
    if not once:
        # v3.2: guardian 교체 중 크래시·전원손실 대비 txn 정리 + 기동 beacon(첫 네트워크 폴링 전)
        _recover_update_txn_on_start()
        _write_update_beacon()
    log("네이버 임시저장 워커 시작 (v%s, pid=%d, poll=%.0fs, profile=%s)",
        WORKER_VERSION, os.getpid(), POLL_SECONDS, PROFILE_DIR)
    st = load_state()
    self_path = Path(__file__).resolve()
    last_mtime = _file_mtime(self_path)
    log("자동 재로딩 감시: %s mtime=%.0f sha16=%s", self_path.name, last_mtime, _file_sha16(self_path))
    room_cache = {"cfg": None, "at": 0.0}
    try:
        while True:
            try:
                if room_cache["cfg"] is None or (time.time() - room_cache["at"]) > 300:
                    cfg, _src = load_room()
                    room_cache["cfg"] = cfg
                    room_cache["at"] = time.time()
                cfg = room_cache["cfg"]
                try:
                    raw = wiki_get(cfg, REQ_TOPIC)
                except Exception:
                    room_cache["cfg"] = None  # 터널 주소가 바뀌었을 수 있음 → 다음 폴링에서 재해석
                    raise
                if raw:
                    process_wiki_request(cfg, st, raw)
                try:
                    process_media_messages(cfg, st)
                except Exception as exc:
                    log("미디어 인박스 오류(계속): %s: %s", type(exc).__name__, str(exc)[:160])
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                log("폴링 오류(계속): %s: %s", type(exc).__name__, str(exc)[:200])
            # ── 자동 재로딩: 요청 처리 중이 아닌 이 시점에만 검사 ──
            try:
                reload_now, last_mtime = _maybe_autoreload(self_path, last_mtime)
                if reload_now:
                    release_lock()
                    try:
                        os.execv(sys.executable, [sys.executable] + sys.argv)
                    except Exception as exc:
                        log("자동 재로딩 execv 실패(구버전 계속 실행): %s", str(exc)[:160])
                        try:
                            acquire_lock()
                        except Exception:
                            pass
            except Exception as exc:
                log("자동 재로딩 처리 예외(계속): %s", str(exc)[:120])
            # ── v3.2 무인 자동 갱신: idle(요청 처리 직후) 5분마다 manifest 확인 ──
            if not once:
                try:
                    upd = check_and_apply_update()
                    if upd == "delegate":
                        log("자동 갱신 교체 위임 완료 — guardian 에 넘기고 종료")
                        return
                except Exception as exc:
                    log("자동 갱신 점검 예외(계속): %s: %s", type(exc).__name__, str(exc)[:160])
            if once:
                break
            time.sleep(POLL_SECONDS)
    finally:
        release_lock()
        log("네이버 임시저장 워커 종료")


# ── 로그인 · 환경 점검 ───────────────────────────────────────────────────
def cmd_login():
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("FAIL: playwright 가 설치돼 있지 않습니다. 먼저  pip install playwright  를 실행하세요.")
        return 1
    bcfg = load_bridge_config()
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    print("전용 Chrome 프로필: %s" % PROFILE_DIR)
    print("열린 창에서 네이버에 로그인하세요(1회). 로그인이 확인되면 자동으로 닫힙니다. 최대 10분 대기.")
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            str(PROFILE_DIR),
            channel=bcfg["chrome_channel"],
            headless=False,
            viewport={"width": 1280, "height": 900},
            locale="ko-KR",
            timezone_id="Asia/Seoul",
            ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled", "--no-first-run", "--no-default-browser-check"],
        )
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://nid.naver.com/nidlogin.login", wait_until="domcontentloaded", timeout=45000)
            ok = False
            deadline = time.time() + 600
            while time.time() < deadline:
                try:
                    cookies = ctx.cookies("https://blog.naver.com")
                except Exception:
                    cookies = []
                names = {c.get("name") for c in cookies}
                url = page.url or ""
                if ("NID_AUT" in names and "NID_SES" in names) and "nid.naver.com" not in url:
                    ok = True
                    break
                page.wait_for_timeout(1500)
            if ok:
                print("LOGIN_OK: 로그인 세션(NID_AUT·NID_SES) 확인. 프로필에 저장됐습니다.")
                page.wait_for_timeout(1500)
            else:
                print("LOGIN_TIMEOUT: 로그인 세션이 확인되지 않았습니다. 다시 --login 하세요.")
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    return 0 if ok else 1


def cmd_check():
    """브라우저 실행 없이 환경 점검."""
    print("== naver_draft_bridge 환경 점검 ==")
    print("python      : %s (%s)" % (sys.version.split()[0], sys.executable))
    print("worker ver  : %s  (auto_update=%s, manifest=%s)" % (
        WORKER_VERSION, "ON" if auto_update_enabled() else "OFF(킬스위치)", UPDATE_MANIFEST_URL))
    _ust = load_update_state()
    print("update state: ver=%s seq=%s last_check=%s last_error=%s attempts=%d" % (
        _ust.get("current_version"), _ust.get("last_applied_seq"),
        datetime.fromtimestamp(float(_ust.get("last_check_at") or 0)).strftime("%Y-%m-%d %H:%M:%S")
        if float(_ust.get("last_check_at") or 0) > 0 else "-",
        str(_ust.get("last_error") or "-")[:80], len(_ust.get("attempts") or {})))
    print("bridge dir  : %s" % BRIDGE_DIR)
    print("profile dir : %s  -> %s" % (PROFILE_DIR, "있음(로그인 이력 가능)" if PROFILE_DIR.is_dir() else "없음(첫 --login 필요)"))
    print("office dir  : %s  -> %s" % (OFFICE_ADB_DIR, "있음" if (OFFICE_ADB_DIR / "pickle_quick_reply.py").is_file() else "없음"))
    # playwright
    try:
        import playwright  # noqa: F401
        from playwright._repo_version import version as pw_ver  # type: ignore
        print("playwright  : OK (%s)" % pw_ver)
    except Exception as exc:
        print("playwright  : 없음 (%s) ->  pip install playwright  실행 필요" % type(exc).__name__)
    # Chrome 설치 확인
    ch = load_bridge_config()["chrome_channel"]
    if ch == "chrome":
        cands = [
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", r"C:\Users\user\AppData\Local")) / "Google/Chrome/Application/chrome.exe",
        ]
        hit = next((c for c in cands if c.is_file()), None)
        print("chrome exe  : %s" % (hit if hit else "기본 경로에서 못 찾음 — Chrome 설치 확인 필요(channel=chrome)"))
    else:
        print("chrome chan : %s" % ch)
    # room 연결(읽기 전용)
    try:
        cfg, src = load_room()
        raw = wiki_get(cfg, REQ_TOPIC)
        st = load_state()
        print("office-09   : OK (%s) · %s" % (src, "위키 _naver_req 있음(%s)" % _one_line(raw, 80) if raw else "위키 _naver_req 비어 있음/미생성"))
        print("state       : 처리 기록 %d건 · 마지막 결과 %s" % (
            len(st.get("handled") or {}),
            (sorted((st.get("handled") or {}).items(), key=lambda kv: kv[1].get("at") or 0)[-1][1].get("result") or "-")[:100]
            if st.get("handled") else "-"))
    except Exception as exc:
        print("office-09   : FAIL (%s: %s)" % (type(exc).__name__, str(exc)[:160]))
    bcfg = load_bridge_config()
    print("allowed     : %s" % ",".join(bcfg["allowed_blog_ids"]))
    return 0


# ── 오프라인 자체 점검 ───────────────────────────────────────────────────
def cmd_selftest():
    # v3.2.2: Windows(cp949) 콘솔·파이프에서도 --selftest 출력이 UnicodeEncodeError 로 죽지 않게 UTF-8 재설정
    for _stream_name in ("stdout", "stderr"):
        try:
            getattr(sys, _stream_name).reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sample = {
        "req_id": "selftest-1",
        "blog_id": "shinwoo-tool",
        "title": "테스트 제목",
        "blocks": [
            {"type": "p", "text": "첫 문단입니다."},
            {"type": "blank"},
            {"type": "h2", "text": "소제목"},
            {"type": "quote", "text": "인용구 문장"},
            {"type": "bullet", "text": "목록 1"},
            {"type": "divider"},
            {"type": "p", "text": "끝 문단."},
        ],
        "tags": ["테스트"],
        "format": "text",
    }
    p = validate_payload(sample)
    assert p["blog_id"] == "shinwoo-tool" and p["total_chars"] > 0
    assert p["tags"] == ["테스트"] and p["category"] == ""
    # v3.3: 태그·카테고리 정규화·상한·매칭
    assert normalize_tags(["#쏘재연마", " 쏘재연마 ", "톱날재연마", "", "#원형톱날"]) == ["쏘재연마", "톱날재연마", "원형톱날"]
    assert normalize_tags("#단일태그") == ["단일태그"] and normalize_tags(None) == []
    assert normalize_tags(["Abc", "abc", "ABC "]) == ["Abc"]
    assert normalize_category_label("하위 카테고리\n작업 사례") == "작업 사례"
    assert normalize_category_label(" 작업 사례 ") == "작업 사례"
    assert category_label_matches("작업 사례", "작업  사례") is True
    assert category_label_matches("작업 사례", "다른") is False
    assert _parse_tag_max_hint("태그 입력 (최대 30개)") == 30 and _parse_tag_max_hint("") == 0
    pt = validate_payload({"blog_id": "shinwoo-tool", "title": "t", "category": " 작업  사례 ",
                           "tags": ["#쏘재연마", "쏘재연마", " 톱날재연마 ", ""],
                           "blocks": [{"type": "p", "text": "x"}]})
    assert pt["category"] == "작업 사례" and pt["tags"] == ["쏘재연마", "톱날재연마"], pt
    assert pt["tag_limit_hint"] == 30 and pt["tag_official_unverified"] == 10
    for bad_meta in (
        {"blog_id": "shinwoo-tool", "title": "t", "tags": ["t%d" % i for i in range(31)],
         "blocks": [{"type": "p", "text": "x"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "tags": ["x" * 51],
         "blocks": [{"type": "p", "text": "x"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "category": "x" * 61,
         "blocks": [{"type": "p", "text": "x"}]},
    ):
        try:
            validate_payload(bad_meta)
            raise AssertionError("PayloadError 기대(meta): %r" % (bad_meta,))
        except PayloadError:
            pass
    lines = blocks_text(p["blocks"])
    assert lines[1] == "" and lines[3] == "인용구 문장", lines
    html = blocks_html(p["blocks"])
    assert "<h2>소제목</h2>" in html and "<blockquote>" in html and "<ul><li>목록 1</li></ul>" in html
    assert expected_norm_text(p["title"], p["blocks"]).startswith("테스트제목첫문단입니다")
    for bad in (
        {"blog_id": "other-blog", "title": "x", "blocks": [{"type": "p", "text": "y"}]},
        {"blog_id": "shinwoo-tool", "title": "", "blocks": [{"type": "p", "text": "y"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": []},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "img", "text": "y"}]},
        {"blog_id": "bad id!", "title": "t", "blocks": [{"type": "p", "text": "y"}]},
    ):
        try:
            validate_payload(bad)
            raise AssertionError("PayloadError 기대: %r" % (bad,))
        except PayloadError:
            pass
    # v2 이미지 블록 (하위 호환 + 경로 탈출 차단 + 세그먼트)
    img_sample = {
        "req_id": "selftest-2",
        "blog_id": "shinwoo-tool",
        "title": "사진 테스트",
        "format": "html",
        "blocks": [
            {"type": "p", "text": "앞 문단"},
            {"type": "blank"},
            {"type": "image", "path": "media/saw-c40/01-workhead-saw-enhanced.jpg", "caption": "워커헤드"},
            {"type": "blank"},
            {"type": "image", "path": "saw-c40/04.png"},
            {"type": "divider"},
            {"type": "p", "text": "끝 문단"},
        ],
    }
    pi = validate_payload(img_sample)
    assert pi["image_count"] == 2 and pi["total_chars"] > 0
    ib = [b for b in pi["blocks"] if b["type"] == "image"]
    assert ib[0]["path"] == "media/saw-c40/01-workhead-saw-enhanced.jpg" and ib[0]["caption"] == "워커헤드", ib
    assert ib[1]["path"] == "media/saw-c40/04.png"
    html2 = blocks_html(pi["blocks"])
    assert "<h2>" not in html2 and "워커헤드" not in html2 and "앞 문단" in html2
    assert "워커헤드" in "".join(blocks_text(pi["blocks"]))
    segs = split_block_segments(pi["blocks"])
    assert [k for k, _ in segs].count("image") == 2 and segs[0][0] == "text" and segs[-1][0] == "text"
    assert safe_media_relpath("media/saw-c40/a.jpg") == "saw-c40/a.jpg"
    assert safe_media_relpath("media/../secret.jpg") is None
    assert safe_media_relpath("/etc/x.jpg") is None
    assert safe_media_relpath("C:\\x.jpg") is None
    assert safe_media_relpath("saw-c40/a.exe") is None
    assert safe_media_relpath("media/.hidden/a.jpg") is None
    for bad_img in (
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "image"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "image", "path": "../x.jpg"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "image", "path": "C:\\x.jpg"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "image", "path": "media/x.svg"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "image", "url": "http://example.com/a.jpg"}]},
    ):
        try:
            validate_payload(bad_img)
            raise AssertionError("PayloadError 기대: %r" % (bad_img,))
        except PayloadError:
            pass
    po = validate_payload({"blog_id": "shinwoo-tool", "title": "사진만", "blocks": [{"type": "image", "path": "media/a.jpg"}]})
    assert po["image_count"] == 1
    # v3 서식 옵션·인용구·구분선·지도 블록 (하위 호환 포함)
    assert normalize_quote_style("vertical") == "quotation_line"
    assert normalize_quote_style("버티컬 라인") == "quotation_line"
    assert normalize_quote_style("") == ""
    assert normalize_divider_style("line1") == "line1"
    assert normalize_divider_style("2") == "line1"
    assert normalize_divider_style("구분선 2") == "line1"
    assert normalize_divider_style("longest") == "line1"
    assert normalize_divider_style("line2") == "line1"   # brief 관례(구분선2를 line2로 쓴 경우) → 실제 토큰 line1
    assert normalize_divider_style("구분선 3") == "line2"
    assert normalize_divider_style("") == ""
    assert normalize_font_size(16) == "fs16" and normalize_font_size("16pt") == "fs16" and normalize_font_size(None) == ""
    assert _norm("가\u200b나") == "가나"
    v3_sample = {
        "req_id": "selftest-3", "blog_id": "shinwoo-tool", "title": "v3 테스트",
        "font_size": 16, "quote_style": "vertical", "divider_style": "line2",
        "blocks": [
            {"type": "p", "text": "첫 문단"},
            {"type": "divider"},
            {"type": "h2", "text": "소제목"},
            {"type": "blank"},
            {"type": "bullet", "text": "• 목록"},
            {"type": "divider"},
            {"type": "map", "query": "대구광역시 북구 노원로 139-13 신우정밀"},
        ],
    }
    pv3 = validate_payload(v3_sample)
    assert pv3["font_size"] == "fs16" and pv3["quote_style"] == "quotation_line" and pv3["divider_style"] == "line1", pv3
    assert pv3["map_count"] == 1 and pv3["quote_count"] == 1 and pv3["divider_count"] == 2, pv3
    v3_opts = {"font_size": pv3["font_size"], "quote_style": pv3["quote_style"], "divider_style": pv3["divider_style"]}
    v3_ops = split_render_ops(pv3["blocks"], v3_opts)
    assert [k for k, _ in v3_ops] == ["text", "divider", "quote", "text", "divider", "map"], [k for k, _ in v3_ops]
    assert blocks_text(pv3["blocks"])[-1] == ""
    # divider 별칭: divider=true → 구분선 2(line1)
    assert validate_payload({"blog_id": "shinwoo-tool", "title": "t", "divider": True,
                            "blocks": [{"type": "divider"}, {"type": "p", "text": "x"}]})["divider_style"] == "line1"
    # v1/v2 하위 호환: 옵션 없으면 h2/divider 는 토큰을 묶음으로
    pl = validate_payload({"blog_id": "shinwoo-tool", "title": "t", "blocks": [
        {"type": "h2", "text": "h"}, {"type": "divider"}, {"type": "p", "text": "p"}]})
    assert pl["quote_style"] == "" and pl["divider_style"] == "" and pl["font_size"] == ""
    assert [k for k, _ in split_render_ops(pl["blocks"], {"quote_style": "", "divider_style": ""})] == ["text"]
    for bad_map in (
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "map"}]},
        {"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "map", "query": "x" * 121}]},
    ):
        try:
            validate_payload(bad_map)
            raise AssertionError("PayloadError 기대(map): %r" % (bad_map,))
        except PayloadError:
            pass
    assert decode_image_data_url("data:image/png;base64," + base64.b64encode(b"abc").decode()) == b"abc"
    assert decode_image_data_url("data:image/png;base64,@@@") in (b"", None)
    assert decode_image_data_url("http://x/a.png") is None
    assert parse_request("DONE:x | OK") is None
    assert parse_request("{}")["req_id"] is None
    r = parse_request('{"req_id":"a1","artifact_id":"art-9"}')
    assert r["artifact_id"] == "art-9" and r["req_id"] == "a1"
    r = parse_request("REQ:r2 ART:art-7")
    assert r["req_id"] == "r2" and r["artifact_id"] == "art-7"
    r = parse_request(json.dumps(sample, ensure_ascii=False))
    assert r["payload"]["title"] == "테스트 제목"
    assert any(w in "발행" for w in FORBIDDEN_CLICK_WORDS)
    # 자동 재로딩 판정 로직 (임시 파일 — settle_s 만 줄여서 시험)
    import tempfile
    td = tempfile.mkdtemp(prefix="v3autoreload_")
    fp = Path(td) / "dummy_worker.py"
    fp.write_text("print(1)\n", encoding="utf-8")
    mt0 = _file_mtime(fp)
    assert _maybe_autoreload(fp, mt0, settle_s=0.05) == (False, mt0)
    fp.write_text("print(2)\n", encoding="utf-8")
    os.utime(str(fp), (mt0 + 5, mt0 + 5))
    r1, nm1 = _maybe_autoreload(fp, mt0, settle_s=0.05)
    assert r1 is True and nm1 > mt0, (r1, nm1, mt0)
    fp.write_text("def broken(:\n", encoding="utf-8")
    os.utime(str(fp), (nm1 + 5, nm1 + 5))
    r2, nm2 = _maybe_autoreload(fp, nm1, settle_s=0.05)
    assert r2 is False and nm2 > nm1, (r2, nm2, nm1)
    r3, nm3 = _maybe_autoreload(fp, nm2, settle_s=0.05)
    assert r3 is False and nm3 == nm2
    # ── v3.2: 무인 자동 갱신 순수 함수 (T14) ──
    assert WORKER_VERSION == "3.3.2"
    # v3.2.1: 편집 프레임 == main frame 이면 root 중복 제거(같은 DOM 2배 계수 방지)
    class _FakePage(object):
        def __init__(self, mf):
            self.main_frame = mf
    _mf = object()
    assert _panel_roots(_mf, _FakePage(_mf)) == [("frame", _mf)]
    _sub = object()
    _pg = _FakePage(_mf)
    assert _panel_roots(_sub, _pg) == [("frame", _sub), ("page", _pg)]
    assert _panel_roots(_mf, None) == [("frame", _mf)]
    _k1 = _publish_open_candidate_key({"doc": "a", "rect": [1, 2, 3, 4], "ca": "tpb.publish", "txt": "발행"})
    assert _k1 == _publish_open_candidate_key({"doc": "a", "rect": (1, 2, 3, 4), "ca": "tpb.publish", "txt": "발행 ", "aria": ""})
    assert _k1 != _publish_open_candidate_key({"doc": "b", "rect": [1, 2, 3, 4], "ca": "tpb.publish", "txt": "발행"})
    assert _k1 != _publish_open_candidate_key({"doc": "a", "rect": [1, 2, 3, 5], "ca": "tpb.publish", "txt": "발행"})
    assert _k1 != _publish_open_candidate_key({"doc": "a", "rect": [1, 2, 3, 4], "ca": "tpb.publish", "txt": "다른"})
    assert _parse_version("3.2.0") == (3, 2, 0) and _parse_version("3.1") == (3, 1, 0)
    assert _parse_version("bad") is None
    assert _version_lt("3.1.9", "3.2.0") is True and _version_lt("3.2.0", "3.2.0") is False
    assert _version_lt("3.2.0", "3.1.0") is False
    good_sha = "a" * 64
    good_man = {
        "schema": 1, "name": "naver_draft_bridge", "deploy_seq": 5, "code_version": "3.3.0",
        "min_from_version": "3.2.0",
        "file": {"path": "releases/3.3.0/naver_draft_worker.py", "sha256": good_sha, "size": 1000},
        "selftest": True, "sig": "", "notes": "t",
    }
    vm = validate_update_manifest(good_man)
    assert vm["deploy_seq"] == 5 and vm["sha256"] == good_sha and vm["path"].startswith("releases/")
    for bad in (
        dict(good_man, schema=2), dict(good_man, name="other"), dict(good_man, deploy_seq=0),
        dict(good_man, deploy_seq=True), dict(good_man, code_version="bad ver"),
        dict(good_man, file={"path": "releases/../../x/naver_draft_worker.py", "sha256": good_sha, "size": 1}),
        dict(good_man, file={"path": "releases/3.3.0/other.py", "sha256": good_sha, "size": 1}),
        dict(good_man, file={"path": "/releases/3.3.0/naver_draft_worker.py", "sha256": good_sha, "size": 1}),
        dict(good_man, file={"path": "releases/a/b/naver_draft_worker.py", "sha256": good_sha, "size": 1}),
        dict(good_man, file={"path": "releases/3.3.0/naver_draft_worker.py", "sha256": "xyz", "size": 1}),
        dict(good_man, file={"path": "releases/3.3.0/naver_draft_worker.py", "sha256": good_sha, "size": 0}),
        dict(good_man, file={"path": "releases/3.3.0/naver_draft_worker.py", "sha256": good_sha, "size": 1}, sig="fakesig"),
        dict(good_man, min_from_version="v-bad"),
        dict(good_man, selftest=False),
    ):
        try:
            validate_update_manifest(bad)
            raise AssertionError("ValueError 기대: %r" % (bad,))
        except ValueError:
            pass
    st0 = {"last_applied_seq": 4, "attempts": {}}
    assert decide_update(vm, st0, "3.2.0", "b" * 64, now=1000)["action"] == "apply"
    assert decide_update(vm, {"last_applied_seq": 5, "attempts": {}}, "3.2.0", "b" * 64, now=1000)["action"] == "skip"
    assert decide_update(vm, {"last_applied_seq": 6, "attempts": {}}, "3.2.0", "b" * 64, now=1000)["action"] == "skip"
    assert decide_update(vm, st0, "3.2.0", good_sha, now=1000)["action"] == "already"
    assert decide_update(dict(vm, min_from_version="3.3.0"), st0, "3.2.0", "b" * 64, now=1000)["action"] == "skip"
    stq = {"last_applied_seq": 0, "attempts": {good_sha[:16]: {"count": 3, "at": 1000}}}
    assert decide_update(vm, stq, "3.2.0", "b" * 64, now=1000 + 3600)["action"] == "skip"       # 24h 내 격리
    assert decide_update(vm, stq, "3.2.0", "b" * 64, now=1000 + 25 * 3600)["action"] == "apply" # 24h 경과 해제
    stq2 = {"last_applied_seq": 0, "attempts": {}}
    for i in range(3):
        _record_update_attempt_in_state(stq2, good_sha, "fail%d" % i, now=1000 + i)
    assert stq2["attempts"][good_sha[:16]]["count"] == 3
    assert decide_update(vm, stq2, "3.2.0", "b" * 64, now=1010)["action"] == "skip"
    assert _is_final_publish_meta({"ca": "tpb.publish"}) is False
    assert _is_final_publish_meta({"ca": "tpb.abcdefi.publish"}) is True
    assert _is_final_publish_meta({"tid": "seOnePublishBtn"}) is True
    pr = validate_payload({"blog_id": "shinwoo-tool", "title": "t", "probe_publish_panel": True,
                           "blocks": [{"type": "p", "text": "x"}]})
    assert pr["probe_publish_panel"] is True
    pr2 = validate_payload({"blog_id": "shinwoo-tool", "title": "t", "blocks": [{"type": "p", "text": "x"}]})
    assert pr2["probe_publish_panel"] is False
    print("SELFTEST_OK - validate/blocks/text/html/parse/guard/v3(font,quote,divider,map)/autoreload/"
          "v3.2(auto-update,manifest,decide,quarantine,probe-flag)/v3.2.1(probe-root-dedup)/v3.2.2(cp949-safe)/"
          "v3.3(tags,category,meta) all pass")
    return 0


# ── CLI ─────────────────────────────────────────────────────────────────
def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description="네이버 블로그 임시저장 전용 브리지 워커 (v3.3.2)")
    ap.add_argument("--check", action="store_true", help="환경 점검(브라우저 실행 없음)")
    ap.add_argument("--login", action="store_true", help="전용 Chrome 프로필로 네이버 1회 로그인")
    ap.add_argument("--watch", action="store_true", help="상시 감시(기본)")
    ap.add_argument("--once", action="store_true", help="위키 1회 확인 후 처리하고 종료")
    ap.add_argument("--file", help="페이로드 JSON 파일로 바로 실행(방 위키 사용 안 함)")
    ap.add_argument("--dry-run", action="store_true", help="--file 과 함께: 입력·검증·스크린샷만, 임시저장 클릭 안 함")
    ap.add_argument("--show", action="store_true", help="--file 과 함께: 닫기 전 Enter 대기")
    ap.add_argument("--probe-publish-panel", action="store_true",
                    help="--file 과 함께만: 발행 팝오버 열기 전용 dry-run probe 1회(최종 발행 클릭 0)")
    ap.add_argument("--apply-update", help="(내부) guardian: update_txn.json 경로로 교체·beacon·롤백 수행")
    ap.add_argument("--selftest", action="store_true", help="오프라인 자체 점검")
    a = ap.parse_args(args)
    if a.apply_update:
        return cmd_guardian_apply(a.apply_update)
    if a.selftest:
        return cmd_selftest()
    if a.check:
        return cmd_check()
    if a.login:
        return cmd_login()
    if a.probe_publish_panel and not a.file:
        print("ERROR: --probe-publish-panel 는 --file 과 함께만 사용합니다")
        return 2
    if a.file:
        path = Path(a.file)
        if not path.is_absolute():
            path = (BRIDGE_DIR / path) if (BRIDGE_DIR / path).is_file() else Path.cwd() / path
        payload = json.loads(path.read_text(encoding="utf-8"))
        if a.probe_publish_panel:
            payload["probe_publish_panel"] = True
        res = run_draft(payload, dry_run=a.dry_run, show=a.show, probe_publish_panel=a.probe_publish_panel)
        print("RESULT:", res)
        return 0 if str(res).startswith("OK:") else 1
    if a.once:
        cmd_watch(once=True)
        return 0
    # 기본: --watch 또는 인자 없음
    cmd_watch(once=False)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("중지 요청")
        raise SystemExit(130)
