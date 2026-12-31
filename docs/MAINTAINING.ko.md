# Decky Eclipse 유지보수 안내

[English](MAINTAINING.md) · **한국어**

## 독립형 플러그인 빌드와 검사

Node.js 24, npm, Python 3.11 이상을 준비한 뒤 저장소 루트에서 [README의 검사·빌드 명령](../README.ko.md)을 실행하세요. 플러그인의 Python 코드는 표준 라이브러리만 사용합니다. 저장소에는 Linux x86-64용 `bin/7zzs`와 라이선스가 포함되어 있습니다.

설치 ZIP에는 플러그인과 문서, 라이선스가 들어갑니다. `research/`, `node_modules/`, 테스트 임시 파일, 개발용 스크립트, 원본 모드 압축 파일은 제외합니다.

## 표시 문구 번역

`src/locale/` 폴더에서 화면 문구는 `ui.ts`, 시작 옵션과 시간 초과 안내는 `launch.ts`, Python 메시지와 배포본별 안내는 `backend.ts`에서 관리합니다. 각 한국어 원문에 영어, 일본어, 중국어 간체, 중국어 번체 순으로 번역을 추가합니다. 게임명이나 파일 경로처럼 사용자가 입력한 값은 그대로 유지합니다.

## 배포 목록과 설치 규칙 갱신

전체 배포본을 검사할 때는 Windows와 Bandizip 콘솔 도구(`C:/Program Files/Bandizip/bz.exe`)를 사용합니다. 일반 빌드와 GitHub Actions에서는 이 검사를 생략합니다. 원본 모드와 추가 텍스처를 내려받을 공간을 충분히 확보하세요. 검사용 파일은 Git 추적에서 제외된 `research/`에 보관합니다.

1. `python scripts/audit_all.py`로 사이트 설명과 다운로드 가능한 일반·서드파티 배포본의 파일 목록, SHA-256 해시를 수집합니다. 설치 보류 항목은 제외합니다.
2. `python scripts/audit_texture.py`로 Starfield의 필수 텍스처 압축 파일을 검사합니다.
3. `python scripts/resolve_steam.py`로 Steam 공식 검색에서 앱 ID를 확인합니다.
4. 각 압축 파일 안의 Readme와 경로를 검토합니다. 지원 빌드, 정품·기기별 프리셋, 추가 파일과 시작 옵션을 확인하고 `scripts/build_recipes.py`의 프리셋과 설치 조건을 갱신합니다.
5. `python scripts/build_recipes.py`로 `catalog.json`과 `recipes.json`을 생성합니다. 생성기는 기존 승인 규칙을 유지합니다. 새 서드파티 배포본과 주소·크기·분류·해시가 달라진 배포본은 직접 검토한 뒤 규칙을 갱신하세요.
6. `python scripts/verify_archives.py --synthetic`으로 샘플 파일을 사용해 설치와 복구 경로를 검사합니다. `--synthetic`을 생략하면 로컬 원본을 사용합니다. `--online --slug stellar-blade`처럼 지정하면 선택한 배포본을 내려받아 검사합니다. `--report research/result.json`으로 결과를 저장할 수 있습니다. 실제 압축 파일을 풀 때 SteamOS에서는 동봉 도구를, Windows에서는 `research/7zip-win/7z.exe` 또는 `PATH`에 있는 `7zz`나 `7z`를 사용합니다.
7. 새 배포본을 지원 목록에 올리기 전에 실제 압축 파일로 설치와 원상 복구를 확인하세요. [v0.2.8 검사 기록](archive-validation.json)처럼 실제 검사와 모의 검사를 구분해 기록합니다. [지원 게임 목록](SUPPORTED_GAMES.ko.md)과 [변경 내역](../CHANGELOG.ko.md)은 영어판과 한국어판을 함께 갱신합니다. 게임 수와 배포본 수를 구분하고, 배포본별 파일 수에는 필수 추가 파일도 합산합니다.

## 릴리스

독립형 소스와 설치 ZIP은 [sunim87/decky-eclipse](https://github.com/sunim87/decky-eclipse)에 게시합니다. v0.2.9부터 **새로고침**을 누르면 [Decky Proton FSR의 main 브랜치에서 설치 규칙](https://github.com/sunim87/decky-proton-fsr/blob/main/eclipse_mod/recipes.json)을 받습니다. 설치 규칙과 배포 목록을 함께 갱신하고, 릴리스 전에 독립형에 동봉할 `recipes.json`과 `catalog.json`을 통합본의 검증된 자료와 대조하세요. 기존 설치 방식으로 추가·교체한 모드는 플러그인을 업데이트하지 않아도 새로고침으로 받을 수 있습니다.

1. `package.json`과 `package-lock.json`의 버전을 동일하게 변경합니다.
2. [CHANGELOG.md](../CHANGELOG.md)와 [CHANGELOG.ko.md](../CHANGELOG.ko.md)에 `## v0.2.13`처럼 같은 버전의 제목을 추가하고 지원 게임 목록도 두 언어로 갱신합니다. `python scripts/release_notes.py v0.2.13`에서 버전을 새 태그로 바꿔 실행하고 영어와 한국어 릴리스 노트를 미리 확인합니다.
3. `plugin.json`의 소개와 검색 태그가 최신 기능을 반영하는지 확인합니다. 검사 후 변경 사항을 커밋하고 버전에 맞는 태그를 푸시합니다.
4. **Release** 워크플로는 빌드한 ZIP에 [DeckyHub 공식 검사](https://github.com/mazillka/deckyhub-registry/blob/main/PLUGIN_AUTHORS.md#check-a-release)를 실행하고 SHA-256 체크섬을 확인한 뒤 GitHub 빌드 증명을 생성합니다. 설치 ZIP 한 개와 체크섬, 영어와 한국어 릴리스 노트를 게시합니다. 마지막 단계에서는 수동으로 게시한 릴리스를 포함해 공개된 배포 파일을 검사합니다.
5. [워크플로 실행 결과](https://github.com/sunim87/decky-eclipse/actions)와 [게시된 릴리스](https://github.com/sunim87/decky-eclipse/releases)를 확인하세요. 워크플로에서 만든 ZIP은 `gh attestation verify <파일명.zip> --repo sunim87/decky-eclipse`에 내려받은 파일명을 넣어 빌드 출처를 검증할 수 있습니다. DeckyHub에 표시되는 소개나 아이콘은 [등록 정보 수정](https://github.com/mazillka/deckyhub-registry/blob/main/PLUGIN_AUTHORS.md#getting-listed-and-fixing-your-listing)을 별도로 요청해야 합니다.

외부 실행 파일이나 CA 인증서 묶음을 교체할 때는 [출처와 라이선스](../THIRD_PARTY_NOTICES.ko.md)도 갱신합니다. ECLIPSE 모드 파일은 Git 저장소와 릴리스 ZIP에서 제외합니다.
