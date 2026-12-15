# Codex Lighthouse v1.0.0 · Codex 灯塔

面向 Windows x64 的本地 Codex 对话阅读器。按提问浏览长对话，展开需要的答案，在项目和分支之间搜索，用星标保存关键轮次。

- 每 5 秒检查记录，显示最近本地对话位置、上下文使用量和压缩提示。
- 离线 Markdown 与数学公式、本机图片和动图、原文和复制。
- 立体剪纸灯塔、可选悬浮按钮。登录启动默认关闭。
- 非官方社区项目，与 OpenAI 无隶属关系。无需登录灯塔，无遥测。

## 文件选择

| 文件 | 用途 |
| --- | --- |
| Codex-Lighthouse-v1.0.0-win-x64.zip | 完整解压，运行 Codex Lighthouse.exe |
| Codex-Lighthouse-v1.0.0-win-x64.msi | 当前用户安装，开始菜单启动 |
| Codex-Lighthouse-v1.0.0-sources.zip | 补充第三方对应源码，与 v1.0.0 标签的项目源码一起使用 |
| SHA256SUMS.txt | 校验上面三个文件 |

已含 Python、Node.js 和排版资源。需要本地 Codex 记录、Windows .NET Framework 和 Microsoft Visual C++ v14 x64 运行库。包未签名，请核对来源与校验值。

本地记录格式可能变化，窗口用量仅为估算，最近对话定位可能滞后。外链图片不会自动加载。请阅读仓库 docs/installation.md 和 docs/privacy.md。更新或卸载前先取消登录启动并退出悬浮按钮。

**English** · An unofficial, local-first reader for Codex on Windows x64. Browse questions, expand individual answers and inspect recorded context usage. The interface is Chinese. Extract the portable ZIP or use the per-user MSI. The sources archive complements the source at this tag. Unsigned builds require the Microsoft x64 Visual C++ runtime. See README_EN.md for setup and limitations.
