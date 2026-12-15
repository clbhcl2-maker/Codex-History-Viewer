# Distribution inventory · v1.0.0

The Lighthouse application is licensed under **GPL-3.0-only**. Third-party material remains under its own licenses. No commercial PyQt license is assumed. This inventory covers the Windows x64 distribution. See [LICENSE](LICENSE), [the license directory](third_party/licenses/) and, in the source tree, [the input URLs and SHA-256 digests](scripts/inputs.json).

| Component shipped | License and included notices |
| --- | --- |
| [PyQt5](https://www.riverbankcomputing.com/software/pyqt/intro) 5.15.11 | GPL v3 option, see [PyQt license](third_party/licenses/PyQt5-PyQt5-5.15.11-LICENSE.txt). Riverbank also offers commercial terms. PyQt5 is not LGPL. |
| [Qt](https://www.qt.io/development/open-source-lgpl-obligations) 5.15.2 via PyQt5-Qt5 | LGPL v3 for the Qt libraries used here. Unmodified, dynamically linked Core, Gui, Widgets, Svg, Windows platform and style plugins. [Wheel terms](third_party/licenses/PyQt5_Qt5-LICENSE.txt), [qtbase](third_party/licenses/qtbase.txt), [qtsvg](third_party/licenses/qtsvg.txt). |
| PyQt5-sip 12.20.1 | [BSD-2-Clause](third_party/licenses/pyqt5_sip-LICENSE.txt) |
| [CPython](https://www.python.org/downloads/windows/) 3.13.17 embeddable | [PSF license and bundled notices](third_party/licenses/python.txt), including historical licenses and bundled libraries. Standard library, SQLite, OpenSSL, libffi, Expat and compression libraries travel with the distribution. The path configuration is local to this app. |
| [Node.js](https://nodejs.org/dist/v24.24.0/) 24.24.0 | MIT with separate terms for V8, libuv, OpenSSL, ICU and other integrated components. [Complete upstream notice](third_party/licenses/node.txt). Only the executable ships. |
| [MathJax](https://www.mathjax.org/) mathjax-full 3.2.2 | [Apache-2.0](third_party/mathjax/LICENSE). Unmodified subset of JavaScript modules including TeX SVG glyph data. No npm install, browser CDN or system font download. |
| markdown-it-py 4.3.0 and mdurl 0.1.2 | [MIT](third_party/licenses/markdown_it_py-LICENSE.txt), [upstream markdown-it](third_party/licenses/markdown_it_py-LICENSE.markdown-it.txt) and [mdurl notices](third_party/licenses/mdurl-LICENSE.txt) |
| zstandard 0.26.0 | [BSD-3-Clause](third_party/licenses/zstandard-LICENSE.txt). The included [Zstandard library](third_party/licenses/zstandard-zstandard-0.26.0-zstd-LICENSE.txt) is used under its BSD option. The source also contains an alternative COPYING file. |
| Pillow 13.0.0 | [MIT-CMU and bundled notices](third_party/licenses/pillow-LICENSE.txt). The wheel includes notices for Brotli, FreeType, HarfBuzz, Little CMS, libavif, libjpeg-turbo, libpng, libwebp, OpenJPEG, TIFF, XZ and zlib-ng. The reader enables only five raster formats. |

## Corresponding source

For each binary distribution, provide the **matching complete project tree** (including scripts, assets, tests and licenses) at tag `v1.0.0` and **Codex-Lighthouse-v1.0.0-sources.zip** at the same download location, free of charge. The latter supplements the project source with the upstream PyQt5, SIP runtime, qtbase, qtsvg, MathJax and zstandard sources. The Qt archives come from the [5.15.2 submodules archive](https://download.qt.io/archive/qt/5.15/5.15.2/submodules/). Keep source downloads available while offering binaries. Check any distributor patches, configuration and source correspondence before redistribution. A source URL alone may not fulfill all obligations.

Users may inspect, debug, modify, reverse engineer for debugging modifications, and replace the LGPL libraries. With the program closed, replace the matching x64 DLLs and compatible plugins under `runtime/PyQt5/Qt5`, or rebuild with compatible bindings. Use a separate portable copy to avoid installer repair replacing local modifications. No integrity or signing lock is imposed at runtime.

## Build tools, artwork and platform

* The Windows .NET Framework C# compiler and WiX 3.14.1 tools from WixSharp.wix.bin are build tools only. No WiX custom actions, .NET framework files, Microsoft Visual C++ runtime DLLs or Windows fonts are redistributed separately. Windows, .NET Framework and the [Visual C++ runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) are system prerequisites.
* `assets/harbor.png` is the original project's AI-assisted lighthouse artwork. The logo and ICO use a separate vector illustration of the same lighthouse theme. UI symbols are drawn by the application. System fonts are requested by name. The included demo images depict synthetic records. To the extent rights are held by the project contributors, project visuals are offered under the project license. No exclusive rights or endorsement are claimed. Confirm the original artwork's provenance and redistribution rights before publishing a fork.
* The Qt license collections include upstream attribution files and alternatives for additional configurations. Their presence does not imply every component is compiled into these binaries. Retain all upstream notices. This is an engineering inventory, not legal advice.
