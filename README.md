# 협동업무실 · 업무 대화방 (GitHub Pages 버전)

- 배포 주소: https://carbidelab.github.io/office-09/ (리포지토리 `carbidelab/office-09`, 앱 이름 OFFICE-08/09)
- 백엔드: `https://api-v2.appdeploy.ai/app/office-08-3gmoeu/api/office` (기존 API 그대로 사용, CORS `https://carbidelab.github.io` 허용)
- 기존 방 이어쓰기: 기존 대표 링크 끝의 `#id.key`를 새 주소 뒤에 붙여 한 번 열면 `localStorage`에 저장되고, 다음부터는 주소만 열면 바로 열립니다.

## 최적화 내용
1. 전송 후 입력창 커서 유지 — 전송 중 textarea를 비활성화하지 않고, 엔터·버튼·멘션 선택 후 `requestAnimationFrame`으로 포커스와 커서 위치를 복구합니다.
2. `@` 자동완성 — `@` 입력 또는 `@ 멘션` 버튼으로 `@all`, `@뮤즈`, `@GPT`, `@피클`, `@Gemini`를 위/아래/Tab/Enter 또는 클릭으로 선택합니다.
3. 긴 대화 속도 개선 + 응답 상태 배지 — 최근 40건만 렌더하고 `이전 대화 더보기`로 확장하며, 대표의 `@피클`/`@뮤즈`/`@GPT`/`@Gemini`/`@all` 메시지(문장 안 여러 멘션 동시 지원)에 `대기 · N초` / `⏳ 진행 중 · N초` / `⚠️ 미수신·지연` / `✓ 완료 · N.N초` 배지를 1초마다 갱신해 표시합니다.
4. 다중 멘션 — `@피클 @GPT ...`처럼 여러 AI를 한 문장에서 멘션할 수 있고(@별칭은 문장 어디서나 표준 멘션으로 정규화), `@` 자동완성은 시작·공백 뒤 어느 위치에서나 동작합니다.
5. 이미지 첨부(대표) — 입력창 옆 이미지 버튼·붙여넣기(Ctrl+V)·드래그앤드롭으로 이미지를 붙이면 캔버스로 960px·JPEG 품질 0.72(필요 시 0.55)로 압축해 미리보기를 보여주고 말풍선에 표시합니다(클릭 시 확대).
6. 스마트 폴링 — 활성 탭 1.8초, 백그라운드 탭 5초, 전송 직후 즉시 재조회, 네트워크 오류 시 지수 백오프.
7. 🧠 공유 뇌(세컨드브레인) — 좌측 사이드바 `🧠 공유 뇌` 버튼으로 모달을 열어 4명의 AI가 함께 읽는 `profile`(나)·`tasks`(하는 일)·`rules`(공통 규칙)를 최대 5,000자씩 보고 편집합니다. `save_brain`으로 저장하면 `state.brain`과 마지막 수정 정보(`updatedBy`·`updatedAt`)가 즉시 갱신되며, 대표·피클·뮤즈 링크에서만 저장할 수 있습니다.

## 파일
- `index.html`, `src/styles.css`, `src/office.js` — 앱 본체 (순수 정적 파일, 빌드 불필요)
- `assets/OFFICE09_1.zip` — OFFICE-09 PC 통합 실행 파일 (`office09.py`, `START.cmd`)
- `assets/office08.py` — 기존 GPT 단독 시험용 PC 스크립트
