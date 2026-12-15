# 源码、构建和验证

## 数据流

1. `src/paths.py` 解析应用目录、Codex 根目录和个人状态位置。`history.py` 扫描本机记录，按路径、修改时间和长度复用解析结果。它从用户消息、最终回答、可见图片、回滚和压缩事件组装轮次，跳过子代理会话和内部推理。当前没有服务端。
2. `sidebar.py` 读取项目和线程元数据，将分区、置顶、分支与归档组合成树。无 WAL 时使用只读不可变连接，有 WAL 时复制到临时目录后只读查询。变化中的快照可能失败，下一次刷新再试。
3. `context_meter.py` 使用对应记录片段最后一次有效的 `last_token_usage.total_tokens / model_context_window`。显示值向下取到 0.1%，上限 100%。不累加历史请求。压缩主记录优先，旧日志才回退到通知。
4. `viewer.pyw`、`garden.py` 和 `harbor.py` 管理卡片、筛选、分割线、纸张效果和无边框窗口。初次加载及强制刷新同步执行，定时扫描交给单线程池。`pictures.py` 使用 Pillow。`equations.py` 将公式批量传给 `typeset.cjs`，由本地 MathJax 生成 SVG，Qt 负责绘制。
5. `ReviewButton.cs` 用 .NET Framework、WinForms 和 Win32 启动阅读器或运行浮标。按前台进程、窗口类和客户区定位。快捷入口调用同一个程序，参数为 `--button`、`--stop`、`--startup` 或 `--no-startup`。后两项会修改当前用户的登录设置，请勿在自动化测试中调用。

## 在 Windows x64 上构建

在项目根目录打开 PowerShell。准备 CPython 3.13 x64 和 Windows 自带或单独安装的 .NET Framework 4.x 编译器，路径为 `%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`。运行应用需 Microsoft Visual C++ v14 x64。构建脚本仅用 Python 标准库。无需系统 Node、npm、全局 pip 安装或编辑器扩展。

```powershell
python scripts/build.py --stage build/preview
& ".\build\preview\Codex Lighthouse.exe"
```

选择一个不存在的预览目录。脚本从 `scripts/inputs.json` 指定的上游地址取文件并核验 SHA-256。首次联网下载后可复用 `build/cache`，也可用 `--cache` 指向已有离线缓存。构建失败应检查上游和哈希，不要关闭校验。`--stage` 只展开预览，不生成安装包。日常开发可直接用预览环境运行工作区源码。

```powershell
$env:LIGHTHOUSE_NODE = (Resolve-Path ".\build\preview\runtime\node.exe").Path
$env:CODEX_HOME = (Join-Path $PWD "build\empty-profile")
& ".\build\preview\runtime\python.exe" -B -c "import runpy,sys; sys.path.insert(0,'src'); runpy.run_path('src/viewer.pyw',run_name='__main__')"
```

上面使用空目录。关闭这个 PowerShell 窗口即可丢弃临时环境变量。也可以在专用的 Python 3.13 虚拟环境安装 `requirements.txt`，显式设置可信 Node 可执行文件的绝对路径 `LIGHTHOUSE_NODE`，然后运行 `python -B src/viewer.pyw`。正式包只用自带 Node。

## 测试和演示

```powershell
$py = ".\build\preview\runtime\python.exe"
& $py -B tests/check.py build/preview
$env:QT_SCALE_FACTOR = "1.5"
& $py -B tests/check.py build/preview
Remove-Item Env:QT_SCALE_FACTOR
```

测试使用临时目录生成 1,000 条记录、SQLite/WAL、损坏条目、图片和归档。它会短暂显示公式及图片查看窗。不要加 -O。检查退出码和 PASS 输出。想测试工作区版本时，先在新目录重新构建。实际系统缩放和跨显示器拖动需要另测。

以下命令测试浮标的真实图层与位移，随后**重生成** `docs/screenshots` 下的公开演示。请在新开的 PowerShell 窗口中执行。主界面是实际控件离屏渲染，演示用内存对象提供虚拟对话和分区。按钮示意图和封面使用独立画布。

```powershell
$env:LOCALAPPDATA = (Join-Path $PWD "build\demo-user")
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /codepage:65001 /main:OverlayTest /out:build\test.exe src\ReviewButton.cs tests\overlay.cs
& ".\build\test.exe" build/button.png
if ($LASTEXITCODE -ne 0) { throw "Overlay test failed" }
& ".\build\preview\runtime\python.exe" -B tests/demo.py build/preview build/button.png
```

## 发行

```powershell
python scripts/build.py
```

默认在 `dist` 输出便携 ZIP、当前用户 MSI、第三方源码补充 ZIP 和 SHA256SUMS.txt。可用 `--out` 改目录或 `--no-msi` 跳过安装包。使用空输出目录，禁止把构建缓存、个人数据、私有脚本或二进制成品提交进源码树。发布前核查 third_party 下所有 JS 和许可文本，脚本会随包收录。

`scripts/installer.py` 使用 WiX 3.14.1 candle/light 构建，不运行安装。MSI 未签名，链接时跳过 ICE 验证。应在独立 Windows 环境检查安装、升级、卸载和启动项清理。输入版本及构建步骤固定，编译时间、MSI 产品标识和 ZIP 时间戳等会变，每次构建须重新计算校验值。

修改依赖时同步 requirements、锁定 URL 和哈希、授权清单及上游源码。MathJax 只保留 typeset.cjs 使用的 3.2.2 JS 子集和上游说明。更换版本后检查模块引用、公式安全和字形。Qt 库可替换，完整源码和第三方补充包必须与发行版一起提供。
