[简体中文](README.md) · [English](README_EN.md)　　Windows x64　 /　 v1.0.0　 /　 GPL-3.0-only

![Codex Lighthouse · Codex 灯塔](docs/screenshots/banner.png)

# Codex Lighthouse · Codex 灯塔

**在 Windows 上折叠长回答、回顾 Codex 对话，查看每条对话的上下文用量。**

**把长对话收成一串问题。** 沿着提问找到当时做决定的那一轮，再展开读答案。灯塔从本机读取 Codex 记录，保留项目和分支的组织方式，也把上下文用量放在了每条对话旁边。

[**Windows 版本下载**](https://github.com/clbhcl2-maker/Codex-History-Viewer/releases) · [下载与安装](docs/installation.md) · [图解使用](docs/usage.md) · [数据与隐私](docs/privacy.md) · [从源码构建](docs/architecture.md)

![真实阅读器，左边按项目排列，右边展开了第一轮概率练习](docs/screenshots/reader.png)

界面和动图由实际程序加载虚构的学习与旅行笔记后生成。项目为**非官方社区工具**，与 OpenAI 无隶属关系，未获其背书。

## 第一次打开

发布后，在仓库右侧 **Releases → v1.0.0 → Assets** 选择一个文件。若还没有这个版本，请先看[源码运行说明](docs/architecture.md)。

| 想怎么用 | 下载哪个文件 | 接下来做什么 |
| --- | --- | --- |
| 先试一下 | `Codex-Lighthouse-v1.0.0-win-x64.zip` | 右键「全部提取」，打开文件夹，双击 `Codex Lighthouse.exe` |
| 放进开始菜单 | `Codex-Lighthouse-v1.0.0-win-x64.msi` | 双击安装，完成后从开始菜单打开 |

需要 Windows x64、本地 Codex 记录和微软 Visual C++ v14 x64 运行库。Python、Node.js 和排版组件已随包提供。界面为中文。发行文件未签名，请先核对来源与 SHA-256。`sources.zip` 是第三方源码补充包。

## 先回顾思路，再看细节

一次排错可能有十几轮。想找回第三轮确定的原因时，逐屏翻阅很容易错过那句话。点「只看提问」先通读问题，退出该模式后，单击提问展开答案。需要比较时可以同时打开几轮。

![逐轮展开、收起，再全部收起的实际操作](docs/screenshots/fold.gif)

* **找到那一轮**　Ctrl+F 搜索分区、项目、标题、提问和回答。星标收藏单轮，「只看收藏」跨对话筛选。
* **回到当前项目**　绿点来自客户端最近保存的本地对话路径。没有明确记录时留空。打开「显示分支」或「包含归档」查看对应记录。
* **跟上新消息**　每 5 秒检查本地变化，也可按 F5。只展示能从记录中还原的内容，无法保证与客户端逐项一致。

### 标题底色怎么读

<table><tr><td width="285"><img src="docs/screenshots/context.png" alt="虚构项目的上下文提示"></td><td>

**杏黄**　达到 70% 后按实际比例铺底。可以先整理重要结论。

**柔红**　达到或超过记录中的窗口容量，填满整行。建议在同一项目开启新对话。

**紫色竖条**　曾经压缩过。悬停查看累计次数和最近一次时间。压缩后可能仍有竖条，底色已消失。

无底色也可能是缺少数据。读数取最近有效用量，不能衡量回答质量。

</td></tr></table>

### 公式和图片

![公式与加粗问答分隔线](docs/screenshots/formula.png)

双击公式看大图。需要粘贴到编辑器时，用「查看原文」或「复制回答」取回原始文本。

![用项目灯塔图演示本地配图](docs/screenshots/image.png)

单击图片可切换适应窗口和原尺寸，支持 GIF、动态 WebP。外部网址不会自动请求。

### 可选的悬浮入口

![真实按钮在两个示意窗口中的位置，非桌面截图](docs/screenshots/button.png)

运行「启用悬浮按钮」，再把 Codex 切到前台。按钮跟随窗口，支持拖动、浅深色和仅图标模式。右键即可退出。登录启动需要另外主动开启。上图使用程序绘制的按钮和示意窗口。

## 本地数据

默认读取 `%USERPROFILE%\.codex`，可通过 `CODEX_HOME` 指定本地目录。收藏和按钮偏好保存在 `%LOCALAPPDATA%\CodexLighthouse`。没有登录、遥测、广告或模型调用。程序不改写原对话，不替你压缩上下文。活跃 SQLite 数据库可能在本机临时目录产生短时副本。[数据边界与清理方法](docs/privacy.md)

## 开发与限制

Python 和 PyQt5 负责阅读器。C# 负责 Windows 启动和窗口跟随。markdown-it-py 排版正文，独立 Node.js 进程在本机运行 MathJax。灯塔突出窗口边缘，浪花中保留窗口控制键，悬停时海鸥和灯光活动，海浪静止。

在 Windows x64、Python 3.13 环境下，从项目根目录运行以下命令。首次构建需要下载经过哈希锁定的依赖。

```powershell
python scripts/build.py --stage build/preview
& ".\build\preview\Codex Lighthouse.exe"
```

Codex 的本地格式可能变更。项目分区、当前定位、压缩和图片取决于实际保存的数据。大量记录首次扫描可能较慢。尚未覆盖干净电脑和所有多屏环境。后续优先验证不同记录版本、干净安装和跨屏缩放。

[构建与测试](docs/architecture.md) · [常见问题](docs/faq.md) · [更新记录](CHANGELOG.md) · [参与贡献](CONTRIBUTING.md) · [安全反馈](SECURITY.md)

代码采用 [GPL-3.0-only](LICENSE)。感谢 Qt、PyQt、MathJax、Python、Node.js、Pillow 和 Markdown 社区。[第三方声明及素材来源](THIRD_PARTY_NOTICES.md)
