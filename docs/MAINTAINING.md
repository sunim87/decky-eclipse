# 유지보수 안내

## 일반 빌드

런타임 Python 코드는 표준 라이브러리만 사용합니다. Node.js 24와 Python 3.11 이상에서 README의 검사·빌드 명령을 실행하세요. 필요한 Linux x86-64용 `bin/7zzs`와 라이선스는 저장소에 포함되어 있습니다.

설치 ZIP은 플러그인 실행에 필요한 파일만 포함합니다. `research`, `node_modules`, 테스트 임시 파일, 개발용 스크립트, 원본 모드 압축 파일은 포함하지 않습니다.

## 표시 문구

화면 문구는 `src/locale/ui.ts`, 시작 옵션과 시간 초과 안내는 `launch.ts`, Python 메시지와 배포본별 안내는 `backend.ts`에서 관리합니다. 각 한국어 원문에 영어, 일본어, 간체, 번체 순으로 번역을 추가합니다. 게임명이나 경로처럼 사용자에게서 받은 값은 번역하지 않습니다.

## 배포 자료 갱신

아래 개발 스크립트는 Windows와 Bandizip 콘솔 도구(`C:/Program Files/Bandizip/bz.exe`)를 사용하는 별도 감사 작업입니다. 일반 빌드와 GitHub Actions에는 필요하지 않습니다. 원본 모드와 추가 텍스처를 다운로드하므로 충분한 공간이 필요합니다.

1. `python scripts/audit_all.py`: 사이트 설명 및 다운로드 가능한 일반·서드파티 배포본의 목록·해시 수집. 설치 보류 항목은 제외
2. `python scripts/audit_texture.py`: Starfield 필수 텍스처 추가 파일 검사
3. `python scripts/resolve_steam.py`: 공식 Steam 검색에서 AppID 확인 자료 수집
4. 실제 압축 파일의 Readme와 경로를 검토하고 `scripts/build_recipes.py`의 프리셋·설치 조건을 갱신
5. `python scripts/build_recipes.py`: 검토한 자료로 `catalog.json`, `recipes.json` 생성
6. `python scripts/verify_archives.py --synthetic`으로 전체 경로를 검사합니다. 옵션을 생략하면 로컬 원본이 필요합니다. `--online --slug stellar-blade`처럼 지정하면 선택한 압축 파일을 내려받아 검사합니다. `--report research/result.json`으로 별도 기록을 저장할 수 있습니다. SteamOS는 동봉 도구, Windows는 research/7zip-win/7z.exe 또는 PATH의 7z를 사용합니다.
7. `docs/SUPPORTED_GAMES.md`, `docs/archive-validation.json`, 변경 내역 갱신

기존 승인 규칙은 유지합니다. 주소·크기·분류·해시가 달라진 배포본이나 새 서드파티 항목은 명시적 검토와 규칙 갱신이 필요합니다. 생성기만 실행해 설치 지원을 선언하지 마세요. 실제 압축 구조, 정품/기기별 프리셋, 지원 버전, 추가 파일과 시작 옵션을 확인해야 합니다. 감사용 파일은 `.gitignore`의 `research/`에 보관합니다.

## 릴리스

독립형 소스와 설치 ZIP은 `sunim87/decky-eclipse`에 게시합니다. v0.2.9부터 새로고침은 [Decky Proton FSR의 설치 규칙](https://github.com/sunim87/decky-proton-fsr/blob/main/eclipse_mod/recipes.json)을 사용합니다. 독립형의 `recipes.json`과 `catalog.json`은 동봉용이며, 릴리스 전에 통합본의 검증된 자료와 대조하세요.
새 배포본의 압축 해시, 파일 경로, 지원 빌드, 설치·복구를 검증하고 규칙과 배포 목록을 함께 갱신하세요.
기존 형식으로 설치할 수 있는 모드의 추가·교체는 플러그인 릴리스 없이 배포할 수 있습니다.

1. `package.json`과 `package-lock.json`의 버전을 함께 변경합니다.
2. `CHANGELOG.md`와 지원 목록을 갱신합니다.
3. 검사 후 커밋하고 `v0.2.13` 형태의 태그를 푸시합니다.
4. Release workflow가 검사·빌드 후 ZIP과 SHA-256을 게시합니다. Actions와 Release 결과를 확인하세요.

라이선스가 적용되는 외부 실행 파일과 CA 묶음을 바꾸면 출처·라이선스도 함께 갱신해야 합니다. ECLIPSE 모드 자체는 Git 저장소와 릴리스 ZIP에 포함하지 않습니다.
