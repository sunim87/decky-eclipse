import { column, language } from "./language";

type Messages = Record<string, [string, string, string, string]>;

// The backend joins simultaneous refresh failures with a space.
const refresh: Messages = {
  "갱신 기록을 초기화하지 못했습니다.": ["Couldn't reset the refresh history.", "更新履歴をリセットできませんでした。", "无法重置刷新记录。", "無法重設重新整理記錄。"],
  "저장된 설치 규칙을 사용합니다.": ["Using saved install rules.", "保存済みのインストールルールを使用します。", "使用已保存的安装规则。", "使用已儲存的安裝規則。"],
  "저장된 배포 목록을 사용합니다.": ["Using the saved catalog.", "保存済みの配布リストを使用します。", "使用已保存的发布列表。", "使用已儲存的發佈清單。"],
  "갱신 기록을 저장하지 못했습니다.": ["Can't save update history.", "更新履歴を保存できません。", "无法保存更新记录。", "無法儲存更新紀錄。"],
  "설치 또는 복구가 끝난 뒤 다시 시도하세요.": ["Wait for installation or recovery to finish and try again.", "インストールまたは復元の完了後に再試行してください。", "请等待安装或恢复完成后重试。", "請等待安裝或復原完成後重試。"],
  "배포 목록 캐시를 읽을 수 없어 동봉 목록을 사용합니다.": ["Can't read the catalog cache. Using the bundled list.", "配布リストのキャッシュを読み込めないため、同梱の一覧を使用します。", "无法读取列表缓存，将使用内置列表。", "無法讀取清單快取，將使用內建清單。"],
  "배포 목록을 읽을 수 없습니다. 설치 기록을 이용한 복구만 가능합니다.": ["Can't read the catalog. Only recovery from install records is available.", "配布リストを読み込めません。インストール記録からの復元のみ可能です。", "无法读取发布列表。只能从安装记录恢复。", "無法讀取發佈清單。只能從安裝紀錄復原。"],
};

const messages: Messages = {
  ...refresh,
  "다른 작업이 진행 중입니다.": ["Another task is in progress.", "別の処理が進行中です。", "其他任务正在进行。", "其他工作正在進行。"],
  "시작 옵션 작업을 확인할 수 없습니다.": ["Can't verify the launch options task.", "起動オプションの処理を確認できません。", "无法检查启动选项任务。", "無法檢查啟動選項工作。"],
  "최대 3개 게임을 동시에 받을 수 있습니다. 다운로드 완료 후 다시 시도하세요.": ["You can download up to 3 games at once. Wait for a download to finish.", "同時にダウンロードできるのは 3 件までです。完了後に再試行してください。", "最多可同时下载 3 个游戏。请等待下载完成后重试。", "最多可同時下載 3 個遊戲。請等待下載完成後重試。"],
  "배포본을 확인할 수 없습니다. 목록을 새로고침하세요.": ["Can't verify this release. Refresh the list.", "配布版を確認できません。一覧を更新してください。", "无法验证此版本。请刷新列表。", "無法驗證此版本。請重新整理清單。"],
  "배포 정보가 변경되었습니다. 목록을 새로고침하세요.": ["Release details changed. Refresh the list.", "配布情報が変わりました。一覧を更新してください。", "发布信息已更改。请刷新列表。", "發佈資訊已變更。請重新整理清單。"],
  "이미 진행 중인 게임 또는 파일입니다.": ["This game or file is already in progress.", "このゲームまたはファイルは既に処理中です。", "此游戏或文件正在处理中。", "此遊戲或檔案正在處理中。"],
  "동시에 최대 3개 게임을 다운로드할 수 있습니다.": ["You can download up to 3 games at once.", "同時にダウンロードできるのは 3 件までです。", "最多可同时下载 3 个游戏。", "最多可同時下載 3 個遊戲。"],
  "동시 다운로드를 위한 저장 공간이 부족합니다.": ["Not enough space for concurrent downloads.", "同時ダウンロードに必要な空き容量が不足しています。", "空间不足，无法同时下载。", "空間不足，無法同時下載。"],
  "다운로드 준비 중": ["Preparing download", "ダウンロード準備中", "正在准备下载", "正在準備下載"],
  "다운로드 완료 · 설치할 수 있습니다.": ["Downloaded · Ready to install", "ダウンロード完了 · インストール可能", "下载完成 · 可以安装", "下載完成 · 可以安裝"],
  "설치 보류 · 배포본에서 보안 경고가 발생했습니다. 기존 설치는 원상 복구할 수 있습니다.": ["Installation on hold due to a security warning for this release. Existing installations can be restored.", "配布版にセキュリティ警告が出たため、インストールを保留しています。既存のインストールは元に戻せます。", "该版本触发了安全警告，已暂停安装。仍可还原现有安装。", "該版本觸發了安全性警告，已暫停安裝。仍可還原現有安裝。"],
  "안전하지 않은 파일 경로:": ["Unsafe file path:", "安全でないファイルパス：", "不安全的文件路径：", "不安全的檔案路徑："],
  "심볼릭 링크 경로는 지원하지 않습니다:": ["Symbolic links aren't supported:", "シンボリックリンクは使用できません：", "不支持符号链接路径：", "不支援符號連結路徑："],
  "게임 폴더를 벗어나는 경로입니다.": ["The path is outside the game folder.", "ゲームフォルダーの外を指すパスです。", "路径超出游戏文件夹范围。", "路徑超出遊戲資料夾範圍。"],
  "배포 목록 수신이 중단되었습니다.": ["Catalog transfer interrupted.", "配布リストの受信が中断されました。", "下载发布列表时中断。", "下載發佈清單時中斷。"],
  "배포 목록 조각이 손상되었습니다.": ["Damaged catalog segment.", "配布リストの一部が破損しています。", "发布列表片段已损坏。", "發佈清單片段已損壞。"],
  "사이트의 목록 형식이 바뀌었거나 목록이 비어 있습니다.": ["The site's catalog format changed or the list is empty.", "サイトの一覧形式が変わったか、一覧が空です。", "网站的列表格式已更改或列表为空。", "網站的清單格式已變更或清單為空。"],
  "배포 목록 항목이 손상되었습니다.": ["Damaged catalog entry.", "配布リストの項目が破損しています。", "发布列表条目已损坏。", "發佈清單條目已損壞。"],
  "허용되지 않은 다운로드 주소입니다.": ["Download URL not allowed.", "許可されていないダウンロード URL です。", "不允许使用此下载地址。", "不允許使用此下載位址。"],
  "설치 규칙 형식이 올바르지 않습니다.": ["Invalid install rule format.", "インストールルールの形式が無効です。", "安装规则格式无效。", "安裝規則格式無效。"],
  "목록 응답이 너무 큽니다.": ["Catalog response too large.", "配布リストの応答が大きすぎます。", "列表响应过大。", "清單回應過大。"],
  "대기 중": ["Waiting", "待機中", "等待中", "等待中"],
  "Decky Proton FSR에 이 게임의 복구 기록이 있습니다. 통합본에서 먼저 원상 복구하세요.": ["Decky Proton FSR has a backup record for this game. Restore the game there first.", "Decky Proton FSR にこのゲームの復元記録があります。先にそちらで元に戻してください。", "Decky Proton FSR 中有此游戏的还原记录。请先在那里还原游戏。", "Decky Proton FSR 中有此遊戲的還原記錄。請先在該外掛中還原遊戲。"],
  "설치 기록을 읽을 수 없습니다. 백업을 보존했습니다.": ["Can't read the install record. Backup kept.", "インストール記録を読み込めません。バックアップは保持しました。", "无法读取安装记录。已保留备份。", "無法讀取安裝紀錄。已保留備份。"],
  "배포 목록에서 이 게임의 ECLIPSE 모드를 찾지 못했습니다.": ["No ECLIPSE mod for this game in the catalog.", "配布リストにこのゲームの ECLIPSE MOD がありません。", "发布列表中没有此游戏的 ECLIPSE 模组。", "發佈清單中沒有此遊戲的 ECLIPSE 模組。"],
  "배포 사이트에 다운로드 링크가 아직 없습니다.": ["The site has no download link yet.", "配布サイトにダウンロードリンクがまだありません。", "发布网站尚未提供下载链接。", "發佈網站尚未提供下載連結。"],
  "새 배포본의 설치 규칙을 검증 중입니다. 나중에 배포 목록을 새로고침하세요.": ["Install rules for the new release are under review. Refresh the catalog later.", "新版のインストールルールを検証中です。後で配布リストを更新してください。", "正在验证新版本的安装规则。请稍后刷新发布列表。", "正在驗證新版本的安裝規則。請稍後重新整理發佈清單。"],
  "설치된 빌드와 지원 빌드가 다릅니다. 지원 빌드:": ["The installed build differs. Supported build:", "インストール済みのビルドが異なります。対応ビルド：", "已安装的构建版本不符。支持的构建版本：", "已安裝的組建版本不符。支援的組建版本："],
  "자동 다운로드 및 설치를 지원합니다.": ["Automatic download and installation supported.", "自動ダウンロードとインストールに対応しています。", "支持自动下载和安装。", "支援自動下載和安裝。"],
  "사이트 설명의 빌드와 다릅니다. 검증한 압축 파일의 지원 빌드를 표시합니다.": ["The build on the site differs. Showing the build supported by the verified archive.", "サイトの記載と異なるため、検証済みアーカイブが対応するビルドを表示します。", "与网站说明的构建版本不同。此处显示已验证压缩包支持的构建版本。", "與網站說明的組建版本不同。此處顯示已驗證壓縮檔支援的組建版本。"],
  "새 배포본 {0} · 검증 대기": ["New release {0} · Pending verification", "新版 {0} · 検証待ち", "新版本 {0} · 待验证", "新版本 {0} · 待驗證"],
  "새 배포본 · 검증 대기": ["New release · Awaiting verification", "新しい配布版 · 検証待ち", "新版本 · 等待验证", "新版本 · 等待驗證"],
  "잘못된 Steam AppID입니다.": ["Invalid Steam AppID.", "Steam AppID が無効です。", "Steam AppID 无效。", "Steam AppID 無效。"],
  "게임을 완전히 종료한 뒤 다시 시도하세요.": ["Fully exit the game and try again.", "ゲームを完全に終了して再試行してください。", "请完全退出游戏后重试。", "請完全結束遊戲後重試。"],
  "압축 해제 중": ["Extracting", "展開中", "正在解压", "正在解壓縮"],
  "RAR 압축 해제용 7zz 또는 7z가 필요합니다. README의 설치 안내를 확인하세요.": ["RAR extraction requires 7zz or 7z. See the README for installation steps.", "RAR の展開には 7zz または 7z が必要です。README のインストール手順を確認してください。", "解压 RAR 需要 7zz 或 7z。请查看 README 中的安装说明。", "解壓縮 RAR 需要 7zz 或 7z。請查看 README 中的安裝說明。"],
  "압축 파일에 심볼릭 링크가 있습니다.": ["The archive contains a symbolic link.", "アーカイブにシンボリックリンクが含まれます。", "压缩包中含有符号链接。", "壓縮檔中含有符號連結。"],
  "압축 해제 크기 제한을 초과했습니다.": ["Extracted size exceeds the limit.", "展開後のサイズが上限を超えています。", "解压后大小超出限制。", "解壓縮後大小超出限制。"],
  "같은 파일을 받고 있거나 다운로드 3개가 진행 중입니다. 완료 후 다시 시도하세요.": ["This file is downloading or 3 downloads are active. Wait and try again.", "同じファイルのダウンロード中か、既に 3 件をダウンロード中です。完了後に再試行してください。", "正在下载同一文件，或已有 3 个下载任务。请等待完成后重试。", "正在下載同一檔案，或已有 3 個下載工作。請等待完成後重試。"],
  "Proton 프리픽스가 없습니다. 게임을 한 번 실행한 뒤 종료하고 설치하세요.": ["Missing Proton prefix. Launch the game once and exit before installing.", "Proton プレフィックスがありません。一度ゲームを起動し、終了してからインストールしてください。", "找不到 Proton 前缀。请先启动一次游戏并退出，再进行安装。", "找不到 Proton 前綴。請先啟動一次遊戲並結束，再進行安裝。"],
  "대소문자가 충돌하는 Proton 파일입니다:": ["Proton file names differ only in case:", "Proton ファイル名の大文字と小文字が競合しています：", "Proton 文件名存在大小写冲突：", "Proton 檔名存在大小寫衝突："],
  "허용되지 않은 설치 영역입니다.": ["Installation isn't allowed here.", "ここにはインストールできません。", "不允许安装到此位置。", "不允許安裝到此位置。"],
  "중복된 설치 대상입니다:": ["Duplicate install target:", "重複するインストール先：", "重复的安装目标：", "重複的安裝目標："],
  "OptiScaler 설치 기록을 확인하세요.": ["Check the OptiScaler install record.", "OptiScaler のインストール記録を確認してください。", "请检查 OptiScaler 安装记录。", "請檢查 OptiScaler 安裝紀錄。"],
  "OptiScaler 설치 기록을 읽지 못했습니다.": ["Can't read the OptiScaler install record.", "OptiScaler のインストール記録を読み込めません。", "无法读取 OptiScaler 安装记录。", "無法讀取 OptiScaler 安裝紀錄。"],
  "OptiScaler와 같은 파일을 사용합니다. 다른 설치 파일명을 선택하세요:": ["File shared with OptiScaler. Choose a different install filename:", "OptiScaler と同じファイルを使います。別のインストールファイル名を選んでください：", "与 OptiScaler 使用同一文件。请选择其他安装文件名：", "與 OptiScaler 使用同一檔案。請選擇其他安裝檔名："],
  "압축 파일 구성이 검증된 목록과 다릅니다. 누락 {0}개, 추가 {1}개.": ["Archive differs from the verified list. Missing: {0}, extra: {1}.", "アーカイブが検証済みの一覧と異なります。不足 {0} 件、余分 {1} 件。", "压缩包内容与已验证的列表不符。缺少 {0} 个，多出 {1} 个。", "壓縮檔內容與已驗證的清單不符。缺少 {0} 個，多出 {1} 個。"],
  "설치 조건이 변경되었습니다. 목록을 새로고침하세요.": ["Installation requirements changed. Refresh the list.", "インストール条件が変わりました。一覧を更新してください。", "安装条件已更改。请刷新列表。", "安裝條件已變更。請重新整理清單。"],
  "작업 중 게임 빌드 또는 설치 위치가 변경되었습니다. 목록을 새로고침하세요.": ["The game build or install path changed during this task. Refresh the list.", "処理中にゲームのビルドまたはインストール先が変わりました。一覧を更新してください。", "任务期间游戏构建版本或安装位置已更改。请刷新列表。", "工作期間遊戲組建版本或安裝位置已變更。請重新整理清單。"],
  "작업 중 Proton 프리픽스 위치가 변경되었습니다.": ["Proton prefix location changed during this task.", "処理中に Proton プレフィックスの場所が変わりました。", "任务期间 Proton 前缀位置已更改。", "工作期間 Proton 前綴位置已變更。"],
  "게임의 필수 파일을 찾을 수 없습니다:": ["Missing required game file:", "ゲームの必須ファイルが見つかりません：", "找不到游戏所需文件：", "找不到遊戲所需檔案："],
  "게임 설치 구조가 다릅니다:": ["Unexpected game folder structure:", "ゲームのフォルダー構成が異なります：", "游戏文件夹结构不符：", "遊戲資料夾結構不符："],
  "작업 중 대상 파일이 변경되었습니다:": ["Target file changed during this task:", "処理中に対象ファイルが変更されました：", "任务期间目标文件已更改：", "工作期間目標檔案已變更："],
  "잘못된 설치 기록입니다.": ["Invalid install record.", "インストール記録が無効です。", "安装记录无效。", "安裝紀錄無效。"],
  "게임 및 설치 조건 확인 중": ["Checking game and install requirements", "ゲームとインストール条件を確認中", "正在检查游戏和安装条件", "正在檢查遊戲和安裝條件"],
  "선택한 게임과 모드가 일치하지 않습니다.": ["The selected mod doesn't match the game.", "選択した MOD がゲームと一致しません。", "所选游戏与模组不匹配。", "所選遊戲與模組不相符。"],
  "배포 파일과 검증된 설치 규칙이 일치하지 않습니다. 배포 목록을 새로고침하세요.": ["Release file doesn't match the verified rules. Refresh the catalog.", "配布ファイルが検証済みルールと一致しません。配布リストを更新してください。", "发布文件与已验证的安装规则不符。请刷新发布列表。", "發佈檔案與已驗證的安裝規則不符。請重新整理發佈清單。"],
  "설치된 게임 빌드가 다릅니다. 지원 빌드:": ["Installed game build differs. Supported build:", "ゲームのビルドが異なります。対応ビルド：", "已安装的游戏构建版本不符。支持的构建版本：", "已安裝的遊戲組建版本不符。支援的組建版本："],
  "기존 백업이 있습니다. 먼저 원상 복구하세요.": ["A backup exists. Restore it first.", "バックアップがあります。先に復元してください。", "已有备份。请先还原。", "已有備份。請先還原。"],
  "Steam 시작 옵션을 읽지 못했습니다. 게임을 수정하지 않았습니다.": ["Can't read Steam launch options. The game was left unchanged.", "Steam の起動オプションを読み取れません。ゲームには変更を加えていません。", "无法读取 Steam 启动选项。未更改游戏。", "無法讀取 Steam 啟動選項。未變更遊戲。"],
  "RAR 압축 해제 도구를 찾을 수 없습니다.": ["RAR extraction tool not found.", "RAR 展開ツールが見つかりません。", "找不到 RAR 解压工具。", "找不到 RAR 解壓縮工具。"],
  "작업 폴더가 심볼릭 링크입니다.": ["The working folder is a symbolic link.", "作業フォルダーがシンボリックリンクです。", "工作文件夹是符号链接。", "工作資料夾是符號連結。"],
  "모드 다운로드와 압축 해제를 위한 공간이 부족합니다.": ["Not enough space to download and extract the mod.", "MOD のダウンロードと展開に必要な空き容量が不足しています。", "空间不足，无法下载和解压模组。", "空間不足，無法下載和解壓縮模組。"],
  "설치 파일 검사 중": ["Checking installation files", "インストールファイルを確認中", "正在检查安装文件", "正在檢查安裝檔案"],
  "대상 경로가 파일이 아닙니다:": ["Target path isn't a file:", "対象パスはファイルではありません：", "目标路径不是文件：", "目標路徑不是檔案："],
  "원본 백업을 저장할 공간이 부족합니다.": ["Not enough space to back up the original files.", "元のファイルのバックアップに必要な空き容量が不足しています。", "空间不足，无法备份原始文件。", "空間不足，無法備份原始檔案。"],
  "게임 폴더에 모드를 저장할 공간이 부족합니다.": ["Not enough space in the game folder for the mod.", "ゲームフォルダーに MOD を保存する空き容量がありません。", "游戏文件夹空间不足，无法保存模组。", "遊戲資料夾空間不足，無法儲存模組。"],
  "같은 저장 장치에 모드와 원본 백업을 함께 저장할 공간이 부족합니다.": ["Not enough space for both the mod and backup on this drive.", "同じドライブに MOD とバックアップの両方を保存する空き容量がありません。", "同一存储设备上没有足够空间同时保存模组和原始备份。", "同一儲存裝置上沒有足夠空間同時儲存模組和原始備份。"],
  "원본 파일 백업 중": ["Backing up original files", "元のファイルをバックアップ中", "正在备份原始文件", "正在備份原始檔案"],
  "원본 백업 중 ·": ["Backing up originals ·", "元のファイルをバックアップ中 ·", "正在备份原始文件 ·", "正在備份原始檔案 ·"],
  "원본 백업 검증 실패:": ["Original backup verification failed:", "元のファイルのバックアップ検証に失敗しました：", "原始备份验证失败：", "原始備份驗證失敗："],
  "기존 파일이나 링크를 보호하기 위해 변경하지 않습니다.": ["No changes made to protect the existing file or link.", "既存のファイルやリンクを保護するため、変更しません。", "为保护现有文件或链接，未作更改。", "為保護現有檔案或連結，未作變更。"],
  "게임 폴더에 복사 중": ["Copying to game folder", "ゲームフォルダーにコピー中", "正在复制到游戏文件夹", "正在複製到遊戲資料夾"],
  "원본 파일 제외 중 ·": ["Excluding originals ·", "元のファイルを除外中 ·", "正在排除原始文件 ·", "正在排除原始檔案 ·"],
  "복사 중 ·": ["Copying ·", "コピー中 ·", "正在复制 ·", "正在複製 ·"],
  "Steam 시작 옵션 적용 중": ["Applying Steam launch options", "Steam 起動オプションを適用中", "正在应用 Steam 启动选项", "正在套用 Steam 啟動選項"],
  "모드 적용 완료": ["Mod applied", "MOD 適用完了", "模组已应用", "模組已套用"],
  "원본으로 복구했습니다.": ["Restored original files.", "元のファイルを復元しました。", "已还原原始文件。", "已還原原始檔案。"],
  "복구가 필요합니다:": ["Recovery required:", "復元が必要です：", "需要恢复：", "需要復原："],
  "게임 설치 위치가 변경되었습니다. 백업을 보존했습니다.": ["Game location changed. Backup kept.", "ゲームのインストール先が変わりました。バックアップは保持しました。", "游戏安装位置已更改。已保留备份。", "遊戲安裝位置已變更。已保留備份。"],
  "Proton 프리픽스 위치가 변경되었습니다. 백업을 보존했습니다.": ["Proton prefix location changed. Backup kept.", "Proton プレフィックスの場所が変わりました。バックアップは保持しました。", "Proton 前缀位置已更改。已保留备份。", "Proton 前綴位置已變更。已保留備份。"],
  "복구 파일 검사 중": ["Checking recovery files", "復元ファイルを確認中", "正在检查恢复文件", "正在檢查復原檔案"],
  "복구할 백업이 없습니다.": ["No backup to restore.", "復元するバックアップがありません。", "没有可还原的备份。", "沒有可還原的備份。"],
  "이클립스를 설치한 Steam 계정에서 복구하세요.": ["Use the Steam account that installed Eclipse to restore.", "Eclipse をインストールした Steam アカウントで復元してください。", "请使用安装 Eclipse 时的 Steam 账号还原。", "請使用安裝 Eclipse 時的 Steam 帳號還原。"],
  "백업 내용이 변경되었습니다. 새로고침 후 다시 확인하세요.": ["Backup changed. Refresh and check again.", "バックアップ内容が変わりました。更新して再確認してください。", "备份内容已更改。请刷新后重新检查。", "備份內容已變更。請重新整理後重新檢查。"],
  "Steam 시작 옵션 원상 복구 중": ["Restoring Steam launch options", "Steam 起動オプションを復元中", "正在还原 Steam 启动选项", "正在還原 Steam 啟動選項"],
  "지원하지 않는 백업 경로입니다.": ["Unsupported backup path.", "非対応のバックアップパスです。", "不支持的备份路径。", "不支援的備份路徑。"],
  "자동 복구 기록을 확인하세요. 백업을 보존했습니다.": ["Check the automatic recovery log. Your backup was kept.", "自動復元の記録を確認してください。バックアップは保持されています。", "请检查自动还原记录。已保留备份。", "請檢查自動還原記錄。已保留備份。"],
  "다른 프로그램이 변경한 심볼릭 링크입니다:": ["Another program changed this symbolic link:", "別のプログラムが変更したシンボリックリンクです：", "其他程序更改了此符号链接：", "其他程式變更了此符號連結："],
  "게임 업데이트 또는 다른 모드가 변경한 파일입니다:": ["A game update or another mod changed this file:", "ゲームの更新または別の MOD が変更したファイルです：", "游戏更新或其他模组更改了此文件：", "遊戲更新或其他模組變更了此檔案："],
  "백업 파일 검증 실패:": ["Backup file verification failed:", "バックアップファイルの検証に失敗しました：", "备份文件验证失败：", "備份檔案驗證失敗："],
  "게임 빌드가 변경되어 이전 파일을 복원할 수 없습니다. 백업을 보존했습니다. Steam에서 게임 파일 무결성을 확인하세요.": ["Game build changed. Can't restore old files. Backup kept. Verify game file integrity in Steam.", "ビルドが変わったため古いファイルを復元できません。バックアップは保持しました。Steam でゲームファイルの整合性を確認してください。", "游戏构建版本已更改，无法还原旧文件。已保留备份。请在 Steam 中验证游戏文件完整性。", "遊戲組建版本已變更，無法還原舊檔案。已保留備份。請在 Steam 中驗證遊戲檔案完整性。"],
  "복구 중 게임 빌드가 변경되었습니다. 백업을 보존했습니다.": ["Game build changed during recovery. Backup kept.", "復元中にゲームのビルドが変わりました。バックアップは保持しました。", "恢复期间游戏构建版本已更改。已保留备份。", "復原期間遊戲組建版本已變更。已保留備份。"],
  "원본 복구 중": ["Restoring originals", "元のファイルを復元中", "正在还原原始文件", "正在還原原始檔案"],
  "원본 복사 중 ·": ["Copying originals ·", "元のファイルをコピー中 ·", "正在复制原始文件 ·", "正在複製原始檔案 ·"],
  "원본 복구 파일 검증 실패:": ["Restored file verification failed:", "復元したファイルの検証に失敗しました：", "还原后的文件验证失败：", "還原後的檔案驗證失敗："],
  "작업 중 원본이 변경되어 백업을 보존했습니다:": ["The original changed during this task. Backup kept for:", "処理中に元のファイルが変更されたため、バックアップを保持しました：", "操作期间原文件已更改，已保留备份：", "操作期間原始檔案已變更，已保留備份："],
  "원상 복구 완료": ["Restored", "復元完了", "已还原", "已還原"],
  "시작 옵션 기록의 게임 ID가 다릅니다.": ["Game ID differs from the launch options record.", "起動オプションの記録とゲーム ID が異なります。", "游戏 ID 与启动选项记录不符。", "遊戲 ID 與啟動選項紀錄不符。"],
  "시작 옵션 작업이 변경되었습니다. 현재 작업을 다시 확인하세요.": ["Launch options task changed. Check the current task again.", "起動オプションの処理が変わりました。現在の処理を再確認してください。", "启动选项任务已更改。请重新检查当前任务。", "啟動選項工作已變更。請重新檢查目前工作。"],
  "모드 및 시작 옵션 적용 완료": ["Mod and launch options applied", "MOD と起動オプションを適用しました", "已应用模组和启动选项", "已套用模組和啟動選項"],
  "파일 및 시작 옵션 원상 복구 완료": ["Files and launch options restored", "ファイルと起動オプションを復元しました", "已还原文件和启动选项", "已還原檔案和啟動選項"],
  "진행 중인 시작 옵션 작업이 없습니다.": ["No launch options task in progress.", "実行中の起動オプション処理はありません。", "没有正在进行的启动选项任务。", "沒有正在進行的啟動選項工作。"],
  "다운로드 크기 또는 검증 정보를 확인하세요.": ["Check the download size and verification details.", "ダウンロードサイズと検証情報を確認してください。", "请检查下载大小和验证信息。", "請檢查下載大小和驗證資訊。"],
  "다운로드를 취소했습니다.": ["Download canceled.", "ダウンロードをキャンセルしました。", "已取消下载。", "已取消下載。"],
  "취소 중": ["Canceling", "キャンセル中", "正在取消", "正在取消"],
  "일시정지": ["Paused", "一時停止中", "已暂停", "已暫停"],
  "다운로드 중": ["Downloading", "ダウンロード中", "正在下载", "正在下載"],
  "다운로드 임시 파일을 확인하세요.": ["Check temporary download files.", "ダウンロード用の一時ファイルを確認してください。", "请检查临时下载文件。", "請檢查暫存下載檔案。"],
  "다운로드 구간 또는 파일 크기가 변경되었습니다.": ["Download range or file size changed.", "ダウンロード範囲またはファイルサイズが変わりました。", "下载范围或文件大小已更改。", "下載範圍或檔案大小已變更。"],
  "서버가 다운로드 구간을 거절했습니다.": ["Server rejected the requested download range.", "サーバーが指定のダウンロード範囲を拒否しました。", "服务器拒绝了请求的下载范围。", "伺服器拒絕了請求的下載範圍。"],
  "배포 파일 크기가 변경되었습니다.": ["Release file size changed.", "配布ファイルのサイズが変わりました。", "发布文件大小已更改。", "發佈檔案大小已變更。"],
  "다운로드 크기 제한을 초과했습니다.": ["Download size exceeds the limit.", "ダウンロードサイズが上限を超えています。", "下载大小超出限制。", "下載大小超出限制。"],
  "저장 공간을 확인하세요.": ["Check free space.", "空き容量を確認してください。", "请检查可用空间。", "請檢查可用空間。"],
  "다운로드가 완전하지 않습니다.": ["Download incomplete.", "ダウンロードが完了していません。", "下载不完整。", "下載不完整。"],
  "배포 파일의 크기 또는 구간 응답이 다릅니다.": ["Release file size or range response differs.", "配布ファイルのサイズまたは範囲の応答が異なります。", "发布文件大小或范围响应不符。", "發佈檔案大小或範圍回應不符。"],
  "다운로드 저장 경로를 확인하세요.": ["Check the download path.", "ダウンロード先を確認してください。", "请检查下载保存路径。", "請檢查下載儲存路徑。"],
  "다운로드 파일 검사 중": ["Verifying download", "ダウンロードファイルを検証中", "正在验证下载文件", "正在驗證下載檔案"],
  "배포 파일이 변경되었거나 손상되었습니다. 다시 다운로드하세요.": ["The release file changed or is damaged. Download it again.", "配布ファイルが変更または破損しています。再度ダウンロードしてください。", "发布文件已更改或损坏。请重新下载。", "發佈檔案已變更或損壞。請重新下載。"],
  "최초 설치 전 원본 게임의 셰이더 컴파일을 완료하고 게임을 종료하세요.": ["Before the first install, let the unmodified game finish compiling shaders and exit.", "初回インストール前に、未改造のゲームでシェーダーのコンパイルを完了し、ゲームを終了してください。", "首次安装前请在未修改的游戏中完成着色器编译，然后退出游戏。", "首次安裝前請在未修改的遊戲中完成著色器編譯，然後結束遊戲。"],
  "제작자는 해상도 스케일링에 TSR 사용을 권장합니다.": ["The author recommends TSR for resolution scaling.", "作者は解像度スケーリングに TSR を推奨しています。", "作者建议使用 TSR 进行分辨率缩放。", "作者建議使用 TSR 進行解析度縮放。"],
  "Steam 빌드 ID가 명시되지 않은 배포본입니다. 설치 전 위 지원 버전과 게임 버전을 확인하세요.": ["This release doesn't specify a Steam build ID. Compare your game version with the supported version above before installing.", "この配布版には Steam ビルド ID の記載がありません。インストール前に上記の対応バージョンとゲームのバージョンを照合してください。", "此版本未注明 Steam 构建 ID。安装前请核对上方支持版本与游戏版本。", "此版本未註明 Steam 組建 ID。安裝前請核對上方支援版本與遊戲版本。"],
  "Steam Deck용 기본 Mod 프리셋을 설치합니다. 제작자는 SDWEAK 사용 및 게임 내 그래픽 프리셋을 Medium→Low로 변경할 것을 안내합니다.": ["Installs the default Mod preset for Steam Deck. The author recommends SDWEAK and changing the in-game graphics preset from Medium to Low.", "Steam Deck 用の標準 Mod プリセットをインストールします。作者は SDWEAK を使い、ゲーム内のグラフィックを Medium から Low に変更するよう案内しています。", "将安装 Steam Deck 的默认 Mod 预设。作者建议使用 SDWEAK 并将游戏内图形预设从 Medium 改为 Low。", "將安裝 Steam Deck 的預設 Mod 組態。作者建議使用 SDWEAK 並將遊戲內圖形預設從 Medium 改為 Low。"],
  "SteamOS·Proton 버전에 종속되는 사전 생성 셰이더 캐시는 설치하지 않습니다. 게임에서 자체 생성합니다.": ["Skips the prebuilt shader cache tied to specific SteamOS and Proton versions. The game will generate its own.", "SteamOS や Proton のバージョンに依存する作成済みシェーダーキャッシュはインストールしません。ゲームが自動生成します。", "不安装依赖特定 SteamOS 和 Proton 版本的预生成着色器缓存。游戏会自行生成。", "不安裝依賴特定 SteamOS 和 Proton 版本的預先產生著色器快取。遊戲會自行產生。"],
  "Steam Deck용 동적 해상도 30 FPS 프리셋을 설치합니다.": ["Installs the 30 FPS dynamic resolution preset for Steam Deck.", "Steam Deck 用の動的解像度 30 FPS プリセットをインストールします。", "将安装 Steam Deck 的动态分辨率 30 FPS 预设。", "將安裝 Steam Deck 的動態解析度 30 FPS 預設。"],
  "제작자는 비정품 1.0.0.0 기준으로 안내합니다. 정품 호환성은 확인되지 않았습니다. Legion Go 전용 변형은 제외합니다.": ["The author's instructions are for an unofficial 1.0.0.0 copy. Compatibility with the official release is unverified. The Legion Go variant is excluded.", "作者の案内は非正規版 1.0.0.0 を対象とし、正規版との互換性は未確認です。Legion Go 専用版は除外します。", "作者的说明针对非正版 1.0.0.0，尚未确认正版兼容性。不安装 Legion Go 专用变体。", "作者的說明針對非正版 1.0.0.0，尚未確認正版相容性。不安裝 Legion Go 專用版本。"],
  "정품용 v1(67% 렌더 해상도) 프리셋을 설치합니다.": ["Installs the v1 preset for the official game at 67% render resolution.", "正規版用の v1 プリセット（レンダリング解像度 67%）をインストールします。", "将为正版游戏安装 v1 预设（67% 渲染分辨率）。", "將為正版遊戲安裝 v1 預設（67% 算繪解析度）。"],
  "먼저 원본 게임을 한 번 실행해 자체 파일 검사를 완료하세요.": ["Launch the unmodified game once and let it finish checking its files.", "先に未改造のゲームを一度起動し、ファイルの自動チェックを完了してください。", "请先启动一次未修改的游戏，完成游戏自带的文件检查。", "請先啟動一次未修改的遊戲，完成遊戲內建的檔案檢查。"],
  "동봉된 dxgi.dll이 Proton에서도 로드되도록 dxgi DLL 오버라이드를 자동 설정합니다.": ["Automatically sets a dxgi DLL override so Proton loads the bundled dxgi.dll.", "Proton で同梱の dxgi.dll が読み込まれるよう、dxgi の DLL オーバーライドを自動設定します。", "自动设置 dxgi DLL 覆盖，以便 Proton 加载内置的 dxgi.dll。", "自動設定 dxgi DLL 覆寫，讓 Proton 載入內建的 dxgi.dll。"],
  "성능 우선 정품 v2와 제작자가 필수로 지정한 약 8.9 GB 추가 텍스처를 함께 설치합니다. 충분한 다운로드·백업 공간이 필요합니다.": ["Installs the performance v2 preset for the official game and about 8.9 GB of extra textures required by the author. Allow enough space for downloads and backups.", "正規版用の性能優先 v2 と作者指定の必須追加テクスチャ約 8.9 GB をインストールします。ダウンロードとバックアップに十分な空き容量が必要です。", "将为正版游戏安装性能优先的 v2 和作者要求的约 8.9 GB 额外纹理。请预留足够的下载和备份空间。", "將為正版遊戲安裝效能優先的 v2 和作者要求的約 8.9 GB 額外材質。請預留足夠的下載和備份空間。"],
  "Steam 2.1 최적화 프리셋을 설치합니다. 설치 후 첫 실행에서 셰이더 컴파일을 완료하세요.": ["Installs the Steam 2.1 optimization preset. Let shader compilation finish on first launch after installation.", "Steam 2.1 最適化プリセットをインストールします。インストール後の初回起動時にシェーダーのコンパイルを完了してください。", "将安装 Steam 2.1 优化预设。安装后首次启动时，请完成着色器编译。", "將安裝 Steam 2.1 最佳化預設。安裝後首次啟動時，請完成著色器編譯。"],
  "Steam Deck 화면에 맞는 16:10 프리셋을 설치합니다.": ["Installs the 16:10 preset for the Steam Deck display.", "Steam Deck の画面に合う 16:10 プリセットをインストールします。", "将安装适合 Steam Deck 屏幕的 16:10 预设。", "將安裝適合 Steam Deck 螢幕的 16:10 預設。"],
  "제작자는 비정품 1.5.0.0 기준으로 안내합니다. 정품 호환성은 확인되지 않았습니다.": ["The author's instructions are for an unofficial 1.5.0.0 copy. Compatibility with the official release is unverified.", "作者の案内は非正規版 1.5.0.0 を対象とし、正規版との互換性は未確認です。", "作者的说明针对非正版 1.5.0.0，尚未确认正版兼容性。", "作者的說明針對非正版 1.5.0.0，尚未確認正版相容性。"],
  "정품 Steam Deck 프리셋입니다. 제작자는 NPC 감소로 일부 진행 문제가 생길 수 있다고 안내합니다. 문제가 생기면 원상 복구하세요.": ["Steam Deck preset for the official game. The author warns that fewer NPCs may block progress. Restore the original files if this happens.", "正規版用の Steam Deck プリセットです。作者によると NPC の削減で進行に支障が出る場合があります。その際は元に戻してください。", "适用于正版游戏的 Steam Deck 预设。作者提醒，减少 NPC 可能导致进度受阻。如有问题请还原。", "適用於正版遊戲的 Steam Deck 預設。作者提醒，減少 NPC 可能導致進度受阻。如有問題請還原。"],
  "데칼을 끄는 성능 우선 v2를 설치합니다. 게임 설정에서 AMD 동시 멀티스레딩을 끄는 것은 직접 설정해야 합니다.": ["Installs performance v2 with decals disabled. Turn off AMD simultaneous multithreading manually in the game settings.", "デカールを無効にする性能優先 v2 をインストールします。ゲーム設定で AMD 同時マルチスレッディングを手動でオフにしてください。", "将安装关闭贴花的性能优先 v2。请在游戏设置中手动关闭 AMD 同步多线程。", "將安裝關閉貼花的效能優先 v2。請在遊戲設定中手動關閉 AMD 同步多執行緒。"],
  "사이트 표기는 2.31이지만 실제 압축 파일의 Readme는 2.3을 지정합니다. 해당 버전을 확인하세요.": ["The site lists 2.31, but the archive's Readme specifies 2.3. Check your version.", "サイトは 2.31 と表記していますが、アーカイブ内の Readme は 2.3 を指定しています。バージョンを確認してください。", "网站标注为 2.31，但压缩包内的 Readme 指定为 2.3。请确认版本。", "網站標示為 2.31，但壓縮檔內的 Readme 指定為 2.3。請確認版本。"],
  "Steam에 추가한 비 Steam 게임 바로가기도 인식합니다. 바로가기 이름은 Alan Wake 2, 실행 파일은 실제 AlanWake2.exe로 지정하세요.": ["Non-Steam shortcuts added to Steam are supported. Name the shortcut Alan Wake 2 and point it to the actual AlanWake2.exe.", "Steam に追加した非 Steam ゲームのショートカットにも対応します。名前は Alan Wake 2、実行ファイルは実際の AlanWake2.exe にしてください。", "支持添加到 Steam 的非 Steam 游戏快捷方式。请将名称设为 Alan Wake 2，并指向实际的 AlanWake2.exe。", "支援新增至 Steam 的非 Steam 遊戲捷徑。請將名稱設為 Alan Wake 2，並指向實際的 AlanWake2.exe。"],
  "SSGI Off 프리셋입니다. 제작자는 비정품 1.0.0.0 기준으로 안내하며, 정품 호환성은 확인되지 않았습니다.": ["SSGI Off preset. The author used an unofficial 1.0.0.0 copy. Compatibility with the official release is unverified.", "SSGI Off プリセットです。作者の案内は非正規版 1.0.0.0 が対象で、正規版との互換性は未確認です。", "SSGI Off 预设。作者的说明针对非正版 1.0.0.0，尚未确认正版兼容性。", "SSGI Off 預設。作者的說明針對非正版 1.0.0.0，尚未確認正版相容性。"],
  "성능 우선 Variant 2(옷 물리 끔)를 설치합니다. 게임을 다시 켠 뒤 Temporal Upsampling 설정을 한 번 전환해야 합니다.": ["Installs performance Variant 2 with cloth physics off. Toggle Temporal Upsampling once after restarting the game.", "衣服の物理演算を無効にする性能優先 Variant 2 をインストールします。ゲームの再起動後、Temporal Upsampling を一度切り替えてください。", "将安装性能优先的 Variant 2（关闭衣物物理）。重启游戏后须切换一次 Temporal Upsampling 设置。", "將安裝效能優先的 Variant 2（關閉衣物物理）。重新啟動遊戲後須切換一次 Temporal Upsampling 設定。"],
  "Steam 2.51 전용 비공식 모드입니다. 전역 조명과 데칼을 끄는 v2를 적용합니다. 다른 버전에는 설치하지 마세요.": ["Unofficial mod for Steam 2.51 only. Applies v2 with global illumination and decals off. Do not install on other versions.", "Steam 2.51 専用の非公式 MOD です。グローバルイルミネーションとデカールを無効にする v2 を適用します。他のバージョンにはインストールしないでください。", "仅适用于 Steam 2.51 的非官方模组。将应用关闭全局光照和贴花的 v2。请勿在其他版本上安装。", "僅適用於 Steam 2.51 的非官方模組。將套用關閉全域光照和貼花的 v2。請勿在其他版本上安裝。"],
  "기존 weather.archive는 충돌 방지를 위해 백업 후 제외합니다. 게임 설정에서 AMD 동시 멀티스레딩(SMT)을 직접 끄세요.": ["The existing weather.archive is backed up and excluded to avoid conflicts. Manually disable AMD simultaneous multithreading (SMT) in the game settings.", "競合を防ぐため既存の weather.archive はバックアップ後に除外します。ゲーム設定で AMD 同時マルチスレッディング（SMT）を手動でオフにしてください。", "将备份并排除现有 weather.archive 以避免冲突。请在游戏设置中手动关闭 AMD 同步多线程（SMT）。", "將備份並排除現有 weather.archive 以避免衝突。請在遊戲設定中手動關閉 AMD 同步多執行緒（SMT）。"],
  "Steam DX12 배포본입니다. 게임에서 모드(mod.io)를 끄고, FSR 품질과 동적 해상도 등 그래픽 옵션은 배포 안내에 따라 설정하세요. 복구 후에는 게임 내 그래픽 프리셋을 다시 선택하세요.": ["Steam DX12 release. Turn off in-game mods (mod.io) and follow the release notes for FSR quality, dynamic resolution and other graphics settings. Reselect the in-game graphics preset after restoring.", "Steam DX12 版です。ゲーム内 MOD（mod.io）をオフにし、FSR 品質や動的解像度などは配布元の案内に従ってください。復元後はゲーム内のグラフィックプリセットを選び直してください。", "Steam DX12 版本。请关闭游戏内模组（mod.io），并按发布说明设置 FSR 质量、动态分辨率等图形选项。还原后请重新选择游戏内图形预设。", "Steam DX12 版本。請關閉遊戲內模組（mod.io），並依發佈說明設定 FSR 品質、動態解析度等圖形選項。還原後請重新選擇遊戲內圖形預設。"],
  "Steam 정품용 비공식 포트입니다. 동적 해상도 30 FPS 목표 프리셋을 적용합니다.": ["Unofficial port for the official Steam release. Applies a dynamic resolution preset targeting 30 FPS.", "Steam 正規版用の非公式移植です。30 FPS を目標とする動的解像度プリセットを適用します。", "适用于 Steam 正版游戏的非官方移植版。将应用目标为 30 FPS 的动态分辨率预设。", "適用於 Steam 正版遊戲的非官方移植版。將套用目標為 30 FPS 的動態解析度預設。"],
  "포트 제작자가 지정한 내부 빌드는 265636입니다. 게임 버전이 1.1.0 패치 3인지 확인하세요.": ["The port author specifies internal build 265636. Check that your game is version 1.1.0 patch 3.", "移植作者の指定する内部ビルドは 265636 です。ゲームが 1.1.0 パッチ 3 か確認してください。", "移植作者指定的内部构建为 265636。请确认游戏版本为 1.1.0 补丁 3。", "移植作者指定的內部組建為 265636。請確認遊戲版本為 1.1.0 修補程式 3。"],
  "제작자는 Steam Deck에서 그래픽 설정을 최소로 낮추고 환경 지오메트리 세부 수준(Environment Geometry Detail)을 켜는 것을 권장합니다.": ["On Steam Deck, the author recommends minimum graphics settings with Environment Geometry Detail enabled.", "Steam Deck ではグラフィック設定を最低にし、Environment Geometry Detail（環境ジオメトリ詳細）を有効にするよう作者が推奨しています。", "作者建议在 Steam Deck 上将图形设置调至最低，并开启环境几何细节（Environment Geometry Detail）。", "作者建議在 Steam Deck 上將圖形設定調至最低，並開啟環境幾何細節（Environment Geometry Detail）。"],
  "일시정지됨": ["Paused", "一時停止中", "已暂停", "已暫停"],
};

// Only interpret complete, known messages. Paths, release versions and other
// variable fields are data, even when they happen to match a translated phrase.
export function backendMessage(value: string): string {
  const lang = language();
  if (lang === "ko" || !value || !/[가-힣]/.test(value)) return value;
  const col = column[lang];
  const get = (key: string) => messages[key]?.[col];

  function single(text: string): string {
    const exact = get(text);
    if (exact) return exact;
    const pending = /^새 배포본 (.+) · 검증 대기$/.exec(text);
    if (pending) return get("새 배포본 {0} · 검증 대기").replace("{0}", () => pending[1]);
    const count = /^압축 파일 구성이 검증된 목록과 다릅니다\. 누락 (\d+)개, 추가 (\d+)개\.$/.exec(text);
    if (count) return get("압축 파일 구성이 검증된 목록과 다릅니다. 누락 {0}개, 추가 {1}개.")
      .replace("{0}", count[1]).replace("{1}", count[2]);
    const transfer = /^(다운로드 중|취소 중|일시정지됨?) · /.exec(text);
    if (transfer) return get(transfer[1]) + text.slice(transfer[1].length);
    const split = text.search(/: | · /);
    if (split > 0) {
      const end = split + (text[split] === ":" ? 1 : 2);
      const prefix = get(text.slice(0, end));
      if (prefix) return prefix + text.slice(end);
    }
    return text;
  }

  const prefix = value.startsWith("Error: ") ? "Error: " : "";
  const text = value.slice(prefix.length);
  // Copy progress can contain any filename, including rollback text.
  if (/^(원본 백업 중|원본 파일 제외 중|복사 중|원본 복사 중) · /.test(text))
    return prefix + single(text);
  const restored = " 원본으로 복구했습니다.";
  const recover = " 복구가 필요합니다: ";
  const at = text.indexOf(recover);
  if (at > 0)
    return prefix + single(text.slice(0, at)) + " " + get(recover.trim()) + " " + single(text.slice(at + recover.length));
  if (text.endsWith(restored))
    return prefix + single(text.slice(0, -restored.length)) + " " + get(restored.trim());
  if (text.includes(". ")) {
    let remaining = text;
    let result = prefix;
    for (const key of Object.keys(refresh)) {
      if (remaining.startsWith(key + " ")) {
        result += get(key) + " ";
        remaining = remaining.slice(key.length + 1);
      }
    }
    if (remaining !== text) return result + single(remaining);
  }
  return prefix + single(text);
}
