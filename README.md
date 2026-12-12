# Kinetik Notes 3.0.1 简体中文增强版

![版本](https://img.shields.io/badge/版本-3.0.1%20中文增强版-0078D4)
![License: GPL v3](https://img.shields.io/badge/License-GPL%20v3-blue)
![Windows 10 / 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)

> 本仓库是 [WastedDesigner/KinetikNotes](https://github.com/WastedDesigner/KinetikNotes) 3.0.1 的中文增强分支：
> 界面全部汉化，并针对「和 Obsidian 共用一个笔记文件夹」做了 9 项改进。
> 上游项目由 Akila Sella Hennedige 以 [GPL-3.0-or-later](LICENSE) 发布，本分支沿用同一许可。

**Kinetik Notes** 是一款免费、开源、无账号无云的 Windows 桌面便签：每条笔记就是一个 `.md` 文件，
每条笔记又是一个独立的小窗口，可以拖到任意位置、互相吸附、卷起、置顶、设定提醒，
甚至绑定到某个应用或网页——只在那个程序处于前台时才出现。把笔记目录指向 Obsidian 库，两边实时同步。

![桌面便签：字体与颜色、清单、到期提醒](screenshots/desktop.png)

## 本分支相比官方版改了什么

源码改动集中在 `src/App` 与 `src/Core`，界面文案通过字节守恒补丁注入（见 `KinetikNotes-CN/localize.py`）。

1. **名字一律以磁盘文件名为准**：便签标题、笔记库列表、详情栏、提醒气泡显示真实 `.md` 文件名，
   不再拿正文第一个 `# 标题` 当名字，Obsidian 里看到的文件名与这里完全一致。
2. **双击便签标题文字改名 = 重命名 `.md` 文件**：回车或失焦提交，同时把正文第一行 `# 标题` 同步成新名字，
   窗口位置、提醒、关联、列表选中状态一起迁移。双击标题栏空白处仍是卷起 / 展开。
3. **快速笔记首行即文件名**：`Ctrl+Alt+Space` 第一行（去掉 `#`、清洗非法字符）就是新文件名，
   正文仍自动写一行同名 `# 标题`。重名弹提示让你换名字。「+ 新建笔记」和托盘「新建笔记」保持官方原样。
4. **便签对「显示桌面」免疫**：`Win+D` 时其他窗口照常最小化，便签浮窗留在桌面；只有点 × 才隐藏。
   Esc、托盘、`Ctrl+Alt+N`、菜单「从桌面隐藏」、库右栏开关全部保持原样。
5. **「在编辑器中打开」走 Obsidian**：自动从笔记目录向上找到 `.obsidian` 确定 vault，
   读 `%APPDATA%\obsidian\obsidian.json` 取 vault id，打开 `obsidian://open?vault=…&file=…`，
   不改动系统 `.md` 默认关联；不在任何 vault 里时回退到系统默认程序。
6. **列表行右键菜单**：新增「在编辑器中打开」「显示」「删除…」三项。「删除…」与右栏按钮、
   便签菜单「删除笔记…」共用同一套确认框和软删除逻辑——先问一次，点「确定」才把文件移到
   `.kinetik-recovery`，点「取消」文件不动。行的单击 / 双击逻辑保持官方原样。
7. **托盘图标双击 = 打开笔记库窗口**，与双击 exe 一致，不再一次把全部便签铺到桌面；
   单击仍是原来的显示 / 隐藏切换（延迟约 0.5 秒执行，好让双击能取消它）。
8. **双击 exe 直接弹出笔记库窗口**：官方原版启动后只驻留托盘，这一版启动即打开笔记库；
   开机自启走 `--tray-only`，只驻留托盘不弹窗口。
9. 修复一处回归：双击标题改名后按回车，便签不会再从桌面消失（布局项迁移顺序错误导致
   新 key 被建成 `Visible: false`）。

改名字会让 Obsidian 中指向旧文件名的 `[[链接]]` 失效，这是「名字以文件名为准」的必然代价，请先确认没有引用再改。

## 仓库内容

| 路径 | 说明 |
| --- | --- |
| `KinetikNotes-CN/KinetikNotes.zh-CN.exe` | **开箱即用的中文增强版**，双击即启动并弹出笔记库 |
| `KinetikNotes-CN/KinetikNotes.en.exe` | 同版本英文编译基准，供重新生成 / 就地安装使用 |
| `KinetikNotes-CN/zh-CN.json` | 简体中文词典（193 条 `#US` + 37 条 BAML），可自行改译文 |
| `KinetikNotes-CN/localize.py` | 字节守恒补丁引擎，支持 `--source` / `--output` / `--check` / `--install` / `--restore` |
| `KinetikNotes-CN/应用汉化.bat` 等 4 个 bat | 就地安装、还原、重新生成、备用启动入口（需 Python 3） |
| [`KinetikNotes-CN/README.md`](./KinetikNotes-CN/README.md) | 汉化包完整说明：改动、三种用法、词典格式、原理、验证 |
| [`KinetikNotes-CN/操作手册.html`](./KinetikNotes-CN/操作手册.html) | 15 章中文操作手册，浏览器打开可打印 |
| `src/Core`、`src/App` | 已改动的官方源码（WPF / .NET 10） |
| `tests/Core.Tests`、`package.ps1`、`screenshots/` | 上游原有的测试、打包脚本与截图 |

## 直接使用

1. 双击 `KinetikNotes-CN/KinetikNotes.zh-CN.exe`，启动后直接弹出笔记库窗口。
2. 首次使用在设置页选择笔记文件夹（可直接指向 Obsidian 库里的某个文件夹）。
3. 常用入口：托盘图标、笔记库、快速笔记，以及三个全局热键。

| 快捷键 | 作用 |
| --- | --- |
| `Ctrl+Alt+N` | 显示 / 隐藏全部便签 |
| `Ctrl+Alt+Space` | 打开快速笔记（第一行即文件名，`Ctrl+Enter` 保存） |
| `Ctrl+Alt+L` | 打开笔记库 |
| `Ctrl+F` / `Ctrl+N` / `Esc` | 笔记库内：聚焦搜索 / 新建笔记 / 清空搜索 |
| `Enter` / `F2`、`Ctrl+V`、`Ctrl+S` | 便签：进入编辑 / 粘贴图片或文件 / 保存 |
| `Win+D` | 便签留在桌面，不再被隐藏 |

三个全局热键可在设置页 04 区分别开关。开机自启项会自动写成 `"...\KinetikNotes.zh-CN.exe" --tray-only`。

想让原来的图标 / 快捷方式指向中文版，把 `KinetikNotes.zh-CN.exe` 复制到上一级目录并改名为
`KinetikNotes.exe` 即可（建议先备份原文件）；也可用 `应用汉化.bat` 就地安装、
用 `还原汉化.bat` 从 `.bak` 还原官方原版。**上级目录里的官方 `KinetikNotes.exe` 没有被改动过**
（SHA-256 `adaeeab1…b373040`）。

## 从源码重新构建

需要 Windows + .NET 10 SDK：

```
dotnet publish KinetikNotes.csproj -c Release -r win-x64 --self-contained false -p:PublishSingleFile=true -o _build
```

再用词典打汉化补丁（Python 3）：

```
python KinetikNotes-CN/localize.py --source _build/KinetikNotes.exe --output KinetikNotes-CN/KinetikNotes.zh-CN.exe
python KinetikNotes-CN/localize.py --source _build/KinetikNotes.exe --check
```

补丁采用**原地 / 字节守恒**：`#US` 字符串堆缩短长度前缀后把空隙填成合法占位条目，
BAML 文本记录按资源块分组让长短译文相抵、末尾补空格，PE 头、CLI 头、bundle manifest 与
apphost 的 header offset 全部不变，随时可用英文基准重新生成。只改动约 1.11% 的字节。

代码布局：`src/Core` 是不含 Windows 依赖的核心（笔记读写、front matter、提醒、关联规则、吸附、设置），
`src/App` 是 WPF 界面（`NoteManager` 主流程、`NoteWindow` 便签、`LibraryWindow` 笔记库、
`Panels.cs` 快速笔记 / 提醒 / 关联、`Theme/Kinetik.xaml` 主题样式），
`tests/Core.Tests` 是核心测试。

`KinetikNotes.exe --self-test C:\Temp\kn` 会在隔离目录跑一遍全部窗口、编辑、提醒、快速笔记、
主题切换并截图到 `shots`，退出码 0 且日志末尾为 `PASS`；不碰真实笔记与设置。
编辑器使用 [AvalonEdit](https://github.com/icsharpcode/AvalonEdit)（MIT），由 NuGet 自动还原。

## 文档

- [汉化包 README](./KinetikNotes-CN/README.md) —— 三种用法、文件清单、修改译文、原理、验证结果
- [中文操作手册](./KinetikNotes-CN/操作手册.html) —— 全部功能入口、快捷键速查、front matter 字段、常见问题

## License

[GPL-3.0-or-later](LICENSE). Copyright © 2026 Akila Sella Hennedige（上游）；
本分支的中文增强改动与汉化包按同一许可发布。
