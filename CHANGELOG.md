# Decky Eclipse · Standalone changelog

**English** · [한국어](CHANGELOG.ko.md)

## v0.2.14 — 2026-12-31

- Fixed dialogs closing immediately in Quick Access when confirming a build mismatch, restoring a game, cancelling a download or choosing a language.
- Restoring an interrupted installation now leaves Steam launch options alone if the plugin stopped before requesting a change.
- Fixed handling of quoted text, similar-looking game arguments and multiple DLL overrides when adding required launch options.
- Resuming downloads now frees space left by interrupted file assembly and keeps completed chunks. A damaged resume record no longer blocks other downloads.
- Each game page now shows only its own results and errors. **Download only** waits for the catalog refresh to finish.
- Updates now use the installed plugin version to identify cached data. Invalid install rules no longer prevent recovery from an existing backup.
- Updated the bundled catalog and install rule for the December 29 revision of **Borderlands 4 v1.11**. You can also get this rule through **Refresh** on v0.2.13.
- Added DeckyHub installation instructions and checks for missing files, incorrect plugin details and missing licenses in release packages.

## v0.2.13 — 2026-12-30

- Added support for Korean, English, Japanese, Simplified Chinese, and Traditional Chinese. The default is **Steam (Auto)**. Use **Language** at the top of the game list to switch immediately. The plugin remembers your choice.
- Translated the game list, search, install and restore dialogs, download progress, mod-specific warnings, and error messages.
- Switching languages preserves your search, filters, and active downloads. Game titles, file paths, and Steam launch options stay unchanged.
- Blocked installation and launch option changes while a game is running. **Download only** remains available.
- The plugin now retries the catalog check if it temporarily fails to read restore records when you open the panel.
- Added support for older Steam library paths and entries with different capitalization. Commented-out paths are ignored. The plugin can read release details in any field order and keeps the existing catalog if the new list is incomplete.
- A late server error no longer changes a canceled download to a failed one. When resuming a download, the plugin keeps valid chunks even if other chunks have changed size.
- Added checks during installation and restoration to keep the plugin from overwriting a restore record that another task just created or replaced.

## v0.2.12 — 2026-12-29

- If installation fails, the plugin now rolls back only the files it changed. It preserves files created by other programs during installation and keeps the backup if the original has changed and automatic recovery is unsafe.
- Fixed two download issues. Pausing while waiting for a resume response could discard partial files, and a late response could turn a cancellation into an error. Downloads now resume from the last saved byte even if the server has since added support for range requests.
- Installations that need several archives now keep one download slot until the last archive finishes downloading. Other downloads can use the slot immediately afterward.
- If only the catalog or the install rules update successfully, the plugin checks again the next time you open the panel. If you reopen it during installation, the deferred refresh runs once installation finishes.
- The plugin leaves launch options unchanged if Steam account details conflict or a queued task changes. An earlier task’s error no longer replaces the current task’s progress.
- The plugin blocks duplicate operations until file processing finishes, even if a request is canceled several times.
- Improved detection of non-Steam shortcuts with spaces in their paths. Filtered invalid App IDs and additional Steam Linux Runtime entries out of the game list. Shortcut launch options are no longer sent to the list.

## v0.2.11 — 2026-12-29

- Added **All**, **Supported**, **Build mismatch**, and **Applied** filters to the game list. Search by game title, App ID, release version, or build number. If there are no matches, select **Show all games** to reset the list.
- Moved available installation actions to the top of game settings. The panel distinguishes **Download only** from **Download and install** and hides buttons that would repeat an operation while files are being processed.
- The build mismatch dialog now shows the game title, the installed Steam build, and the builds the mod supports. **No** is selected by default.
- The plugin now records the installed release version and uses the install record for restoration. A new release awaiting verification no longer shows the previous file’s version and size.
- Search is available while the initial status check runs. When the connection returns, the plugin checks progress without resending the command. Reopening the panel during installation preserves the selected release.

## v0.2.10 — 2026-12-29

- Added install rules for the Borderlands 4 v1.11 graphics patch (build 26007962). The bundled catalog covers 60 games and 62 releases.
- Added controls to collapse and expand multiple downloads. The game list shows download progress and completed releases. Before you cancel, the plugin shows how much partial data it will delete.
- The storage estimate now covers both downloading and installation. If a task takes time to respond, you can check progress without sending the request again.
- Search now accounts for differences in spacing, special characters, and full-width characters. Returning to the list with a controller restores the previous selection.
- The plugin rechecks the game build and path just before installation. Before restoring files, it verifies the game and release and checks whether the game is running or the backup has changed.
- The plugin now handles launch options separately for Steam games and non-Steam shortcuts and checks several times that Steam saved the changes. A restore record in the Decky Proton FSR integration blocks a second installation for the same game.

## v0.2.9 — 2026-12-26

**Decky Eclipse** is a Korean-language Decky Loader plugin that scans your Steam Deck for installed games and shows which ECLIPSE optimization mods support them. It flags build mismatches. Select a game to download and extract the mod, back up the original files, and install it. **Restore original** restores the backed-up files and launch options.

**Refresh games and releases** fetches the catalog from the distribution site and the [install rules from Decky Proton FSR](https://github.com/sunim87/decky-proton-fsr/blob/main/eclipse_mod/recipes.json). You can use the standalone plugin without installing Decky Proton FSR.

### Highlights in v0.2.9

- Download mods for up to three games at once. **Download only** leaves game files unchanged.
- Added pause, resume, and cancel controls, plus transfer speed and estimated time remaining.
- Prevented duplicate downloads after a restart. The plugin checks SHA-256 hashes before reusing downloaded files.
- Fixed storage estimates that counted verified files twice.
- The plugin stops writing launch options if the active Steam account changes or another task modifies the pending request.
- Simplified the game list and detail view. Going back now restores the previous selection.
- If the first refresh retrieves only the catalog or only the rules, the plugin keeps the successful update across restarts and retries the failed one.
- If Steam account details conflict, the plugin avoids reading another user’s launch options.

### Installation

Select **Decky-Eclipse-v0.2.9.zip** in Decky Loader’s ZIP installation menu without extracting it. Keep your existing settings and restore backups. Installing the standalone plugin locks the Eclipse tab in Decky Proton FSR.

## v0.2.8 — 2026-12-14

- Added automatic refresh of the release catalog and verified install rules on first open. Updated the bundled download URLs for five games.
- Put new installations of Need for Speed Heat on hold after a security warning. Existing installations can still be restored.
- Added a release selector for Cyberpunk 2077 and The Blood of Dawnwalker, with a warning when builds differ.
- Strengthened checks for Steam App IDs and required paths. Corrupt game data or cache entries no longer hide other games.
- Stopped file replacement during game updates and prevented older originals from overwriting files after a build change. Non-Steam games can be restored from the install record even if the release disappears from the catalog.
- Added verification of restored files and cleanup of the corresponding backups on completion. The plugin also identifies temporary files from interrupted copies.
- Added a second check after saving launch options. Prevented Steam account mix-ups, duplicate environment variables, and conflicts between restoration and automatic setup. Unfinished work for another game no longer blocks a new installation.

## v0.2.7 — 2026-11-10

- Recognized the distribution site’s new third-party category. The verified Cyberpunk 2077 2.5 port and The Witcher 3 remain eligible for automatic installation after a refresh.

## v0.2.6 — 2026-11-09

- Refreshing the catalog now also downloads newly verified ECLIPSE mod installation rules from GitHub.
- Added the **Awaiting verification** status for releases with missing or mismatched rules. If a refresh fails, the plugin uses the last verified rules.

## v0.2.5 — 2026-11-06

- Updated the Stellar Blade 1.4.1 ZIP with the water surface fix.
- Added the unofficial Cyberpunk 2077 2.5 port and The Witcher 3 for Steam DX12 version 5.0.16.
- Enabled automatic installation for verified releases in the other mods category. Existing backups remain available for restoration.
- Verified downloads, installation, and restoration for all three releases in test folders on Steam Deck. The Cyberpunk 2077 2.5 port also passed installation and restoration in the actual game folder. All seven target paths matched their original contents and file presence after restoration.

## v0.2.4 — 2026-10-25

- Enabled the install button when the game build differs from the target build.
- Added a confirmation dialog showing both versions and asking “This mod targets another game build. Install anyway?”
- Required **Yes** to proceed with that installation. Selecting **No** or closing the dialog cancels without downloading or changing files.
- Kept the orange **Build mismatch** indicator, original file backups, and restore option.

## v0.2.3 — 2026-10-25

- Added color-coded status indicators to the game list and settings screen. Green means **Supported**, orange means **Build mismatch**, and red means **Unsupported**.
- Counted games with a build mismatch separately from supported games.
- Avoided reporting a mismatch for non-Steam games or releases without build information.

## v0.2.2 — 2026-10-25

- Excluded tools such as Proton, Steam Linux Runtime, Steamworks Common Redistributables, and ProtonPlus from the game list.
- Excluded custom compatibility tools containing `compatibilitytool.vdf`.
- Kept games whose titles happen to contain the word “Proton.”

## v0.2.1 — 2026-10-25

- Fixed `CERTIFICATE_VERIFY_FAILED` in Decky’s embedded Python.
- Added explicit loading of the SteamOS system CA store and bundled certifi’s public CA certificates.
- Kept certificate and hostname verification enabled.

## v0.2.0 — 2026-10-25

- Added automatic download, extraction, backup, installation, and restore rules for all 58 games.
- Added handling for Steam Deck presets, required launch options, Proton DLLs, excluded files, and additional archives.
- Added support for Starfield’s required extra textures.
- Added chunked downloads and retries for large files, SHA-256 checks, rollback on failure, and recovery records that survive restarts.
- Tested installation and restoration in test folders using the actual archives for all 58 games.

## v0.1.1 — 2026-10-25

- Added the installed games list, per-game install and restore screens, color-coded status indicators, overall progress, and task details.

## v0.1.0 — 2026-10-25

- Released the first standalone Decky Eclipse plugin.
- Listed 58 releases and supported automatic installation and restoration for the specified build of Expedition 33.
