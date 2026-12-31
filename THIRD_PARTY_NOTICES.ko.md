# 외부 구성 요소와 라이선스

[English](THIRD_PARTY_NOTICES.md) · **한국어**

[Decky Eclipse 사용 안내](README.ko.md)

Decky Eclipse에서 직접 개발한 플러그인 코드에는 [MIT 라이선스](LICENSE)가 적용됩니다. 아래 외부 구성 요소와 모드에는 각각의 이용 조건이 적용됩니다.

## 7-Zip 26.05

Copyright (C) 1999-2026 Igor Pavlov.

Linux x86-64용 정적 콘솔 실행 파일 `bin/7zzs`를 수정 없이 포함합니다. LGPL, BSD 및 unRAR 관련 제한은 [라이선스 원문](bin/License.txt)에서, 사용법은 [7-Zip 문서](bin/readme.txt)에서 확인하세요.

[공식 배포 파일](https://github.com/ip7z/7zip/releases/download/26.05/7z2605-linux-x64.tar.xz) · [해당 버전 소스 코드](https://github.com/ip7z/7zip/tree/26.05) · [7-Zip 다운로드](https://www.7-zip.org/download.html)

## ECLIPSE 모드

모드 파일은 사용자가 요청하면 [Steam Deck Base](https://www.steamdeckbase.org/optimization)에서 직접 받습니다. 플러그인 설치 ZIP에는 모드 파일이 들어 있지 않습니다. 각 모드의 권리는 제작자에게 있습니다.

## certifi

2026년 10월 25일에 받은 certifi 배포판의 Mozilla CA 인증서 묶음을 `certs/cacert.pem`에 수정 없이 포함합니다. Decky 내장 Python에서 시스템 인증서 저장소를 보완하며, 인증서와 호스트 이름 검증은 그대로 유지합니다.

[배포 원본](https://github.com/certifi/python-certifi/blob/master/certifi/cacert.pem) · [Mozilla Public License 2.0과 고지 사항](certs/LICENSE.certifi)
