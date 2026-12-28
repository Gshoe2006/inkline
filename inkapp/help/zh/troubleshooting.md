# 疑难解答

## 设计的边缘被切掉了

你的打印机打印不到纸张的最边上。在**编辑 → 设置… → 打印 → 打印机**里选择它：预览会把它打不到的边缘画上斜线，**打印 → 纸张**会说明多宽的**页边距**才够。选那个页边距。

## 打印出来太小或太大

按 100% 打印**视图 → 打印机测试页**，用尺子量一量上面的方格。如果大小不对，请在打印对话框里选择“实际大小”或 100%，并关掉“适合页面”或“缩放到合适大小”。检查**打印 → 纸张 → 大小**和打印机里的纸是否一样：Letter 或 A4。

## 对折装订书的顺序不对

双面打印，沿短边翻转，并保持纸张出来时的顺序。记忆卡的背面沿长边翻转。

## 在另一台电脑上字母看起来不一样

文字迷宫和名字页用的是你电脑上安装的字体，所以字母在不同电脑上可能会稍有不同。写字字体和“更易阅读”的字体是 Inkline 自带的，PDF 也会带上它用的字体，所以 PDF 在哪里看都一样。

找不到中文、日文或韩文字体时，这些文字会显示成空白方框（□）。Inkline 自带 Noto Sans SC、JP 和 KR，但有些安装包省略了它们：请安装 Noto Sans CJK（在 Linux 上是 fonts-noto-cjk 软件包），然后重新启动 Inkline。

## 更新

Inkline 第一次启动时会问要不要检查更新。**帮助 → 检查更新…**立即检查，**帮助 → 自动检查更新**选择什么时候检查：**从不**、**Inkline 启动时**，或者在 Inkline 关闭时也检查。有新版本时，选择**立即更新**、**新功能**、**以后**或**跳过这个版本**。

- “无法检查更新”：检查网络连接后再试。
- Flatpak、Snap 或从源代码运行的版本由它们自己更新，不由 Inkline 更新：Inkline 会改为打开发布页面。
- **帮助 → 新功能**显示这个版本有什么变化。

## Inkline 很慢

大的小册子、海报和班级份数要画一会儿：会有提示显示进度，按**取消**（或 Esc）可以停止。在**打印 → 纸张 → 分辨率**里选 **150 dpi** 画得更快。

## 设置看起来不对

**预设 → 恢复默认设置**把每个选项恢复成默认设置。**编辑 → 设置…**显示新项目开始时用的内容。

## 旧项目里的谜题

用 Inkline 6.6 或更早版本保存的项目、模板和设置，显示的谜题和以前完全一样。Inkline 7.0 生成数和游戏（kakuro）的方式稍有不同，所以按**新设计**以后，旧项目里的数和游戏会用新方式生成，起始数字也会不同。其他谜题都和以前一样生成。

## 还是解决不了？

**帮助 → 关于 Inkline**显示你的版本。**帮助 → 报告问题…**会在 Inkline 的 GitHub 页面上打开错误报告，并填好你的版本和系统；**帮助 → 建议功能…**用于提出想法。需要 GitHub 账户；**复制详细信息**可以复制这些内容，用其他方式发送。

## 卸载 Inkline

如果 Inkline 在关闭时也会检查更新，请先关掉：**帮助 → 自动检查更新 → 从不**。然后按你安装时的方式删除 Inkline：

- Windows：设置 → 应用 → Inkline → 卸载，或者 `winget uninstall Gshoe2006.Inkline`。便携版：删除它的文件夹。
- Mac：把 Inkline 从“应用程序”拖到废纸篓，或者 `brew uninstall --cask inkline`。
- Linux：`sudo apt remove inkline`、`sudo dnf remove inkline` 或 `sudo pacman -R inkline`；`flatpak uninstall io.github.gshoe2006.Inkline`；`sudo snap remove inkline`；`.run` 版用 `sh ~/.local/share/inkline/uninstall.sh`。AppImage：删除这个文件。
- Android：按住 Inkline 的图标，选择“卸载”。

你的项目和保存的页面会留在你保存的地方。Inkline 的设置、预设和班级名单也会保留，这样重新安装后可以接着用：要删除它们，在 Windows 上删除文件夹 `%APPDATA%\Inkline`，在 Mac 或 Linux 上删除 `~/.config/inkline`（Flatpak：`~/.var/app/io.github.gshoe2006.Inkline`）。Snap 和 Android 会和应用一起删除它们。

另见：[打印](printing.md)、[项目和预设](projects-and-presets.md)。
