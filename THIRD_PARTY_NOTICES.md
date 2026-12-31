# Third-party notices

**English** · [한국어](THIRD_PARTY_NOTICES.ko.md)

[Decky Eclipse user guide](README.md)

The [MIT License](LICENSE) covers the original Decky Eclipse plugin code. The components and mods listed below have their own terms.

## 7-Zip 26.05

Copyright (C) 1999-2026 Igor Pavlov.

The plugin includes the unmodified Linux x86-64 static console executable `bin/7zzs`. See [the license file](bin/License.txt) for the LGPL, BSD and unRAR restrictions and [the upstream documentation](bin/readme.txt) for usage details.

[Official distribution](https://github.com/ip7z/7zip/releases/download/26.05/7z2605-linux-x64.tar.xz) · [Corresponding source](https://github.com/ip7z/7zip/tree/26.05) · [7-Zip downloads](https://www.7-zip.org/download.html)

## ECLIPSE mods

The plugin downloads mods directly from [Steam Deck Base](https://www.steamdeckbase.org/optimization) at your request. The installation ZIP excludes mod files. All mod rights remain with their authors.

## certifi

The plugin includes the unmodified Mozilla CA bundle distributed by certifi as `certs/cacert.pem`, retrieved on 2026-10-25. This bundle supplements system CA stores for Decky’s embedded Python. Certificate and hostname verification remain enabled.

[Source](https://github.com/certifi/python-certifi/blob/master/certifi/cacert.pem) · [Mozilla Public License 2.0 and notices](certs/LICENSE.certifi)
