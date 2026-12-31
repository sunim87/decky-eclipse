# Maintaining Decky Eclipse

**English** · [한국어](MAINTAINING.ko.md)

## Build and test the standalone plugin

Run the [README’s build and test commands](../README.md) from the repository root with Node.js 24, npm, and Python 3.11 or later. The Python runtime uses only the standard library. The repository includes `bin/7zzs` for Linux x86-64 and its license.

The installation ZIP includes the plugin, documentation, and licenses. It excludes `research/`, `node_modules/`, temporary test files, development scripts, and original mod archives.

## Translate the interface

In `src/locale/`, edit `ui.ts` for interface text, `launch.ts` for launch options and timeout messages, and `backend.ts` for Python messages and release-specific instructions. For each Korean source string, add English, Japanese, Simplified Chinese, and Traditional Chinese translations in that order. Keep user-supplied values such as game names and file paths unchanged.

## Update the catalog and install rules

The full archive audit uses Windows and the Bandizip command-line tool at `C:/Program Files/Bandizip/bz.exe`. Regular builds and GitHub Actions skip this audit. Allow enough disk space for the original mods and extra textures. Keep the audit files in `research/`, which Git ignores.

1. Run `python scripts/audit_all.py` to collect the site’s instructions, file lists, and SHA-256 hashes for downloadable standard and third-party releases. The script skips releases on hold.
2. Run `python scripts/audit_texture.py` to check Starfield’s required texture archive.
3. Run `python scripts/resolve_steam.py` to look up app IDs through Steam’s official search.
4. Inspect the readme and paths inside each archive. Verify supported builds, presets for each game edition and device, extra files, and launch options. Update the preset and installation requirements in `scripts/build_recipes.py`.
5. Run `python scripts/build_recipes.py` to generate `catalog.json` and `recipes.json`. The generator preserves approved rules. Manually review new third-party releases and any changes to a release’s URL, size, category, or hash before updating its rule.
6. Run `python scripts/verify_archives.py --synthetic` to test install and restore paths with sample files. Omit `--synthetic` to use local archives, or pass `--online --slug stellar-blade` to download and test a specific release. Save the results with `--report research/result.json`. For real archives, SteamOS uses the bundled extractor. On Windows, the script looks for `research/7zip-win/7z.exe` first, then checks `PATH` for `7zz` or `7z`.
7. Verify installation and restoration with the actual archives before listing a new release as supported. Keep real and simulated results separate, as in the [v0.2.8 validation report](archive-validation.json). Update the [supported games list](SUPPORTED_GAMES.md) and [changelog](../CHANGELOG.md) in both languages. Count games and releases separately, and include required extra files in each release’s file count.

## Publish a release

Publish the standalone source and installation ZIP to [sunim87/decky-eclipse](https://github.com/sunim87/decky-eclipse). In v0.2.9 and later, **Refresh** fetches [install rules from the main branch of Decky Proton FSR](https://github.com/sunim87/decky-proton-fsr/blob/main/eclipse_mod/recipes.json). Update the rules and catalog together. Compare the standalone plugin’s bundled `recipes.json` and `catalog.json` with the verified data in Decky Proton FSR before publishing. When new or updated mods use an existing installation method, users can refresh the list without updating the plugin.

1. Set the same version in `package.json` and `package-lock.json`.
2. Add matching version headings such as `## v0.2.13` to [CHANGELOG.md](../CHANGELOG.md) and [CHANGELOG.ko.md](../CHANGELOG.ko.md). Update both versions of the supported games list. Preview the English and Korean release notes with `python scripts/release_notes.py v0.2.13`, substituting the new tag.
3. Keep the description and tags in `plugin.json` current. Run the checks, commit the changes, and push the matching version tag.
4. The **Release** workflow runs [DeckyHub’s official check](https://github.com/mazillka/deckyhub-registry/blob/main/PLUGIN_AUTHORS.md#check-a-release) on the built ZIP, verifies its SHA-256 checksum and creates a GitHub build attestation. It publishes one installation ZIP, its checksum and bilingual notes. The final job checks the published assets, including releases published manually.
5. Check the [workflow run](https://github.com/sunim87/decky-eclipse/actions) and [published release](https://github.com/sunim87/decky-eclipse/releases). To verify a workflow-built ZIP, run `gh attestation verify <file.zip> --repo sunim87/decky-eclipse` with the downloaded file. Changes to DeckyHub’s catalog description or icon require a separate [registry update](https://github.com/mazillka/deckyhub-registry/blob/main/PLUGIN_AUTHORS.md#getting-listed-and-fixing-your-listing).

When replacing an external executable or the CA certificate bundle, update the [source and license information](../THIRD_PARTY_NOTICES.md). Keep ECLIPSE mod files out of the repository and release ZIP.
