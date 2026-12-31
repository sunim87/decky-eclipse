# Decky Eclipse

**English** · [한국어](README.ko.md)

Install ECLIPSE optimization mods from the **Steam Deck Quick Access menu**. Decky Eclipse finds your installed games, compares Steam builds, and backs up the files a mod changes. You can restore the previous files and launch options from the same game page.

**[Download v0.2.14 for Decky](https://github.com/sunim87/decky-eclipse/releases/download/v0.2.14/Decky-Eclipse-v0.2.14.zip)** · [SHA-256 checksum](https://github.com/sunim87/decky-eclipse/releases/download/v0.2.14/Decky-Eclipse-v0.2.14.zip.sha256) · [Release notes](https://github.com/sunim87/decky-eclipse/releases/tag/v0.2.14)

[60 games · 62 mod releases](docs/SUPPORTED_GAMES.md) · [Install](#install-or-update) · [Language](#language) · [Downloads](#downloads) · [Restore](#restore) · [Changelog](CHANGELOG.md)

<!-- screenshots:start -->
| Installed games | Downloads | Game settings |
| :---: | :---: | :---: |
| ![Game library with compatibility badges](docs/screenshots/v0.2.13/en/library.png) | ![Download progress and transfer controls](docs/screenshots/v0.2.13/en/download.png) | ![Cyberpunk 2077 build and mod release choices](docs/screenshots/v0.2.13/en/game.png) |

These screenshots show v0.2.13 with sample games in a simulated Steam and Decky environment.
<!-- screenshots:end -->

## Install or update

**Switching from Decky Proton FSR?** Restore any mods you applied through its Eclipse tab before installing the standalone plugin. The tab locks while Decky Eclipse is installed. If a game still has a backup record in the integrated plugin, Decky Eclipse blocks a second installation for that game.

Install [Decky Loader](https://decky.xyz/) on your SteamOS device. Keep your existing settings and backups when updating.

- **[DeckyHub](https://deckyhub.com/guide.html#discover)** — In **Discover**, search for **Decky Eclipse** by **sunim87** under **Mod Managers** and select **Install**. Use **Updates** for later versions.
- **Manual ZIP** — Download **Decky-Eclipse-v0.2.14.zip** above and leave it zipped. In Decky settings, enable **General → Developer Mode**, then choose **Developer → Install Plugin from ZIP File** and select the ZIP. GitHub’s **Source code** archives are for developers.

Press **…** and open **Decky → Decky Eclipse**. The first time you open the panel after an update, it checks for new mod releases and install rules. Select **Refresh** to check again at any time.

## Language

Choose **Language** above the game list. **Steam (Auto)** follows Steam’s display language and falls back to English for unsupported languages. You can also choose **English, 한국어, 日本語, 简体中文, or 繁體中文**.

The selection takes effect immediately and is saved on the device. It leaves the Steam and Decky Proton FSR language settings alone. You can switch languages without losing the search, filter, or active downloads. Game titles, release identifiers, paths, and launch options keep their original text.

## Find a game

Decky Eclipse checks Steam libraries, including microSD cards, and non-Steam shortcuts. It hides tools such as Proton, Steam Linux Runtime, Steamworks Common Redistributables, and ProtonPlus. For a non-Steam game such as **Alan Wake 2**, point the shortcut at the game executable and use its English title.

Filter by **All**, **Supported**, **Mismatch**, or **Applied**. Search by name, App ID, version, or build number.

| Status | What to do |
| --- | --- |
| 🟢 Supported | Open the game and check the listed version. No build mismatch was detected. |
| 🟠 Build mismatch | Compare the installed Steam build and the builds listed for this mod before continuing. |
| 🟠 Awaiting verification | A download link or matching install rule is missing. Refresh after the release has been verified. |
| 🔴 Install on hold | A safety warning or an unreadable installation record blocks a new install. Read the game page before proceeding. |
| 🔴 Unsupported | No matching release was found. Check the game name and refresh the catalog. |

A green badge can also appear when a release has no Steam build ID or the game is a non-Steam shortcut. Check the version yourself in those cases.

## Install a mod

1. Quit the game. Open its game page and read any instructions. If you see **Choose release**, pick the version you play. Cyberpunk 2077 has separate releases for 2.3 and 2.51, and The Blood of Dawnwalker has releases for 1.1.0 and 1.2.0.
2. Select **Download and install mod**. For a build mismatch, the dialog lists the game, installed build, supported builds, and version. **No** is selected by default. Choosing **No** or closing the dialog cancels before downloading or writing files. **Yes** allows installation, but the mod may be incompatible.
3. Follow the progress indicator through download, verification, extraction, backup, and copying. If the mod needs Steam launch options or Proton DLL changes, the plugin applies them. Wait for **Applied** before starting the game.

For **Download and install mod**, the percentage covers the entire installation. The MiB counter tracks just the download.

### Downloads

- **Download only** saves the archive and leaves game files untouched. Quit the game and choose **Install mod** when ready. The plugin verifies the saved archive again.
- Download mods for up to three games at once. Expand **Downloads** to see progress, speed, time remaining, and controls for each game. Large files can use up to six parallel connections. Failed parts are retried.
- Use **Pause** to keep partial files and **Resume** to continue. Active downloads resume when Decky restarts. For a paused download after a restart, select **Download only** for the same release. Confirming **Cancel download** removes that file’s partial data.

### Game-specific requirements

See [supported games and presets](docs/SUPPORTED_GAMES.md) for build numbers and instructions. When a mod includes multiple presets, the install rule favors the official game release and Steam Deck performance settings where available. Check the notes for any compatibility limits reported by the author.

- **Starfield** needs an additional texture archive of about 8.9 GB. Allow extra space for extraction and backups.
- **Need for Speed Heat** is on hold following a security warning. Existing installations can still be restored.
- **Star Wars Outlaws** skips the prebuilt shader cache tied to specific SteamOS and Proton versions.
- You handle in-game graphics settings, SDWEAK installation, Proton version selection, and overclocking separately.

## Restore

Quit the game and open **Applied → your game → Restore original**. Check the game and release in the dialog, then choose **Restore**. An older installation record may show only the release identifier. **Restore your mods before uninstalling Decky Eclipse.**

The plugin saves files it replaces or removes under `backups/<appid>/original` in its Decky settings folder. It records the installation before changing game files and attempts to roll back changes if installation fails. Backups preserve the state just before installation, including any previous mods. Files removed by a mod still use space in the backup.

| Situation | What happens next |
| --- | --- |
| The panel closed during a file operation | The background task can continue. Reopen Decky Eclipse to check progress and finish pending Steam launch options. |
| Steam cannot confirm a launch option | Open the game’s Steam properties under the account that installed the mod. Return to the plugin and select **Retry launch setup** if offered. The plugin reads back Steam’s value before confirming the change. |
| The game updated or another mod changed a file | The plugin keeps the backup if restoration would overwrite a changed file or put an old original into a new build. It can remove unchanged files it added when no old files need to be copied back. |
| The game moved or the backup is damaged | Check the original library location and preserve the backup. The plugin does not force a restore. |

After a successful restore, the plugin removes its added files, empty folders, and the backup for that installation. It restores any launch options and Proton DLLs it changed.

## Where mods come from

**Refresh** reads the [Steam Deck Base catalog](https://www.steamdeckbase.org/optimization) and the [verified install rules](https://github.com/sunim87/decky-proton-fsr/blob/main/eclipse_mod/recipes.json) maintained in Decky Proton FSR. The standalone plugin works on its own. New verified rules can be used without reinstalling it.

If only one source responds, the plugin keeps that update and retries on the next open. It uses the last available data or the bundled files when offline. A changed release must match a verified rule before installation.

The ZIP contains the plugin. Mod archives come directly from the distribution server when requested. Each rule specifies the URL, SHA-256, preset, file paths, and supported builds. A matching checksum confirms that the bytes match the reviewed archive. It does not establish authorship or guarantee malware safety. HTTPS checks use SteamOS certificates and a bundled certifi CA bundle.

## Build and verify

Use Node.js 24 and Python 3.11 or newer.

```sh
npm ci
npm run typecheck
npm run test:ui
python -m unittest discover -s tests -v
npm run build
python scripts/verify_archives.py --synthetic
python scripts/package.py
```

The ZIP and SHA-256 file are written to the parent directory. The package includes 7-Zip for Linux x86-64. Mod installation runs without sudo or changes to the SteamOS root filesystem. GitHub Actions tests and builds the plugin. A version tag triggers the release workflow. See the [maintenance guide](docs/MAINTAINING.md) for release and archive checks.

### What we tested

- **Steam Deck, v0.2.13** — Switched between all five languages, reopened the panel, refreshed the catalog, and downloaded, installed, and restored the Black Myth: Wukong mod. The restored executable matched the original SHA-256 and permissions. The added patch was removed.
- **Local checks, v0.2.13** — Checked all five languages at widths of 260, 280, 320, and 360 px. Used synthetic files for all 62 install and restore paths. Also verified actual archives for Alan Wake 2, REANIMAL, Cyberpunk 2077 (`cyberpunk-2077-2`), Star Wars Zero Company, and Mafia: The Old Country in temporary game folders.
- **Earlier checks** — v0.2.12 verified the Borderlands 4 v1.11 archive and restored its graphics patch. The [v0.2.8 validation record](docs/archive-validation.json) distinguishes archive checks from simulated file tests.

These checks cover file operations and UI behavior. They do not establish game compatibility or performance.

## License and credits

Decky Eclipse is an independent [MIT-licensed](LICENSE) plugin. It is unaffiliated with ECLIPSE and Steam Deck Base. Mod authors retain the rights to their work. See [third-party notices](THIRD_PARTY_NOTICES.md), [7-Zip licensing](bin/License.txt), and the [certifi license](certs/LICENSE.certifi).
