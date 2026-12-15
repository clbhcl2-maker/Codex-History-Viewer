[简体中文](README.md) · [English](README_EN.md)　　Windows x64　 /　 v1.0.0　 /　 GPL-3.0-only

![Codex Lighthouse](docs/screenshots/banner.png)

# Codex Lighthouse

**A local Codex reader for Windows with collapsible answers and context usage indicators.**

**Read a long Codex thread as a list of questions.** Open the answers that explain a decision, compare two turns, or jump back to the latest locally recorded thread. Lighthouse reads local conversation files and brings project structure, branches and context indicators into one window.

[**Windows releases**](https://github.com/clbhcl2-maker/Codex-History-Viewer/releases) · [Setup](#get-started) · [Reading](#reading-a-thread) · [Privacy](#local-data) · [Development](#build-and-test)

![Actual reader with a fictional probability notebook](docs/screenshots/reader.png)

The screenshots and folding GIF use the real reader with synthetic conversations. This is an independent community project, unaffiliated with and not endorsed by OpenAI. The application UI is in Simplified Chinese.

## Get started

When published, open **Releases → v1.0.0 → Assets** and choose one package. If there is no release yet, see [Build and test](#build-and-test).

| File | How to use it |
| --- | --- |
| `Codex-Lighthouse-v1.0.0-win-x64.zip` | Select **Extract All**, open the extracted folder and run `Codex Lighthouse.exe`. Keep the folder together. |
| `Codex-Lighthouse-v1.0.0-win-x64.msi` | Run the per-user installer, then launch Codex Lighthouse from Start. |

The target is x64 Windows with local Codex logs, .NET Framework and the [Microsoft Visual C++ v14 x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). Python, Node.js and the math engine are included. The packages are unsigned. Check the source and compare `Get-FileHash` output with `SHA256SUMS.txt` before opening them. The supplementary `sources.zip` archive is for redistribution and development.

## Reading a thread

![Actual turn controls in use](docs/screenshots/fold.gif)

* Click **只看提问** to skim the questions. Turn it off and click a question or **展开** to read its answer. **全部展开** opens every turn and **全部收起** collapses them.
* Press Ctrl+F to search section names, projects, titles, questions and answers. Star a turn and use **只看收藏** to find it later. Esc clears the query.
* Use **显示分支** for branches and **包含归档** for archived threads. Search also considers branches. The green dot follows the last explicit local route saved by Codex. It may lag behind the foreground window.
* Changes are checked every five seconds. Press F5 to refresh immediately and Ctrl+End to jump to the end. Viewing a branch or archive never changes its status in Codex.

### Context at a glance

<table><tr><td width="280"><img src="docs/screenshots/context.png" alt="Usage and compaction indicators"></td><td>

**Apricot** starts at 70% and fills proportionally. Consider writing down decisions.

**Soft red** fills the row at 100% or above. Consider a new thread in the same project.

**Violet stripe** indicates recorded compaction. Hover for the count and most recent time. The stripe can remain after usage drops.

No tint can also mean missing data. The latest reported token count is an estimate of window usage, never a measure of answer quality.

</td></tr></table>

### Equations and images

![Rendered formula](docs/screenshots/formula.png)

Double-click math to enlarge it. **查看原文** reveals the original text and **复制回答** copies the answer.

![Local illustration in an answer](docs/screenshots/image.png)

Click a picture to switch between fit and original size. GIF and animated WebP play in the viewer. Remote media are not fetched. Files that have been moved or removed may be unavailable.

### Optional floating button

![Actual button rendering on schematic window outlines](docs/screenshots/button.png)

Run **启用悬浮按钮** from the extracted folder or Start, then bring Codex to the foreground. Drag the button to reposition it or right-click for appearance and exit options. **关闭悬浮按钮** stops the helper. **登录时启动悬浮按钮** enables sign-in startup and **取消登录启动** disables it. Startup is off by default. The illustration combines the real button renderer with schematic window outlines.

## Local data

Lighthouse reads `%USERPROFILE%\.codex` or a local `CODEX_HOME`. It does not write to Codex records, call models, upload data or send telemetry. Active SQLite files may be copied to a temporary local directory for read-only inspection. Bookmarks and button preferences live under `%LOCALAPPDATA%\CodexLighthouse`. Only use trusted local records and images. Clipboard history or synced folders may be managed by other software.

Before upgrading or removing the app, disable sign-in startup, stop the helper and close the reader. Extract a new portable version into a fresh directory or use Windows Installed Apps to uninstall the MSI. Delete the Lighthouse data directory only if you want to erase personal preferences and stars. Keep the Codex directory intact.

## Build and test

The reader uses Python, PyQt5, markdown-it-py and Pillow. A local Node.js worker runs MathJax. C# provides the launcher and window tracking. The paper-cut lighthouse houses the window controls. Birds and light respond to hover while the waves stay still.

From the project root on Windows x64 with Python 3.13 and the .NET Framework compiler, use a fresh output folder. The first build downloads hash-locked inputs. Application use is offline.

```powershell
python scripts/build.py --stage build/preview
& ".\build\preview\Codex Lighthouse.exe"
& ".\build\preview\runtime\python.exe" -B tests/check.py build/preview
python scripts/build.py
```

The last command writes the ZIP, MSI, third-party source supplement and checksums to `dist`. See [architecture and build notes in Chinese](docs/architecture.md). Local storage formats can change. Thread metadata, formulas, attachments and compaction history may be incomplete. Large first scans can take time. Clean Windows installations, mixed-DPI monitors and changing Codex versions need further testing.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md)

Licensed under [GPL-3.0-only](LICENSE). Thanks to the Qt, PyQt, MathJax, Python, Node.js, Pillow and Markdown communities. See [third-party terms and artwork notes](THIRD_PARTY_NOTICES.md).
