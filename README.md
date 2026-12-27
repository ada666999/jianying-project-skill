# 剪映工程 skill

让 AI 助手和人轮流改同一个剪映工程：AI 搭工程 → 人在剪映里手动改 → AI 读出改了什么 → 在人改过的版本上接着改。改完始终是剪映里可编辑的原生工程。

## Mac 安装

把下面这句话发给 Codex 或 Claude Code 即可。

> 请按 https://github.com/ada666999/jianying-project-skill 的 README 安装剪映工程技能。使用当前助手对应的 install.sh 命令，看到自检通过后告诉我安装位置。不要安装 Homebrew、Git 或开发工具，不要升级剪映，不要再执行两个上游项目的安装步骤。

首次使用剪映，请先在剪映专业版里建一个草稿并返回首页，方便技能找到草稿目录和首页索引。已有草稿可跳过。推荐 Mac 官网版，后台出图需要它自带的组件。安装脚本不会启动或升级剪映。

### 自己在终端安装

用 Codex 直接复制下方命令。用 Claude Code 就把最后的 `codex` 换成 `claude`。两个都用可以分别执行，共用一份环境。

```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fLSs --retry 2 --connect-timeout 12 --max-time 90 https://codeload.github.com/ada666999/jianying-project-skill/tar.gz/refs/heads/main -o "$tmp/skill.tgz"
  tar -xzf "$tmp/skill.tgz" -C "$tmp" --strip-components=1
  /bin/bash "$tmp/install.sh" codex
)
```

已经下载并解压本仓库的，在解压目录里执行 `/bin/bash install.sh codex` 或 `/bin/bash install.sh claude` 即可。

脚本在临时目录中验证新建、加字幕和另存，成功后才把技能链接到 `~/.codex/skills/剪映工程` 或 `~/.claude/skills/剪映工程`。安装目录为 `~/jianying-tools/mac`。重复安装会跳过，遇到同名旧技能会停止并保留原文件。

装好后新开对话，说「列出我的剪映工程」。也可以直接运行 `~/jianying-tools/mac/剪映工程skill/jy list`。若自定义过草稿位置，设置 `JY_DRAFTS` 指向实际的草稿文件夹。若提示无权读取「影片」，请核对当前助手的文件访问权限。

### 实际安装内容

- 优先使用本机 Python 3.10～3.14，包括 Codex 自带的 Python。找不到合适版本时，自动下载并校验 [Astral 独立 Python 3.12](https://github.com/astral-sh/python-build-standalone/releases/tag/20260414)，只放在项目目录。不会改系统 Python、PATH 或 shell 配置。
- 从两个固定版本的源码压缩包中提取所需文件，保留许可证。压缩包共约 19 MB，安装完成后清理。无需克隆仓库、安装上游技能或手动打补丁。
- 共用一个隔离环境，默认只安装 Pillow（图片素材）和 websockets（剪映配音）。新建、字幕、另存、对比只用 Python 标准库和项目代码。
- 音视频探测和变速会在 PATH 和剪映自带资源里查找 ffprobe / ffmpeg。两处都缺时，仅相关操作需要补工具。剪映内置版变速输出 WAV。

| 上游项目 | Mac 版实际使用 |
|---|---|
| [jianying-draft-kit](https://github.com/LingK9999/jianying-draft-kit/tree/a5707477a634e0e9ac10d584f1b27b280a41b3c3) | 草稿读写、剪辑、预览和参考文档，跳过 Windows 运行库 |
| [jianying-editor-skill](https://github.com/isYangs/jianying-editor-skill/tree/b7225641d39a9cd354ec265e2f6101b009fa1b44) | 两份空白工程模板、配音脚本及配置 |

`edge-tts` 仅用于微软备用配音，`cryptography` 仅用于加速大工程读写。默认均跳过。这两个包按需用 `~/jianying-tools/mac/jianying-draft-kit_剪映工程读写/.venv/bin/python -m pip install 包名` 单独安装。

## 使用说明

### 一轮怎么走

1. **让 AI 新建。** 把素材的文件路径和要求告诉它，例如「用这几段素材搭个剪映工程，竖屏 1080×1920，加字幕，片段之间用叠化」。素材要放在固定的文件夹里，之后别移动或删除，不然剪映会提示素材丢失。
2. **在剪映里打开。** 工程会出现在剪映首页。如果当时剪映开着，先按 ⌘Q 完全退出，再重新打开就能看到。
3. **自己动手调。** 改完存盘，返回剪映首页。工程还开着的时候，AI 改不了。
4. **让 AI 接着改。** 例如「我改过了，先说说我改了什么，再把结尾缩短两秒」。它会另存成 v2、v3，你原来那版不动，没提到的地方保留你调的样子。

第 3、4 步可以来回很多轮，最后在剪映里导出。

### 常用说法

- 看看我在剪映里改了什么
- 把第 3 句字幕改成「……」
- 把开头那段换成这个素材：（文件路径）
- 把这个 srt 字幕导进去
- 背景音乐小一点，结尾加淡出
- 套用上一期的工程，换成这期的素材
- 给这段文案配音，顺便加上字幕
- 出几张画面，看看字幕有没有挡住东西

### 做不到的

- 导出成片、智能抠像、运动跟踪、倒放、定格，要在剪映里自己做。
- 花字、特效、转场只能用你剪映里已经下载过的。它说找不到，就去剪映里点一次那个效果，再让它用。
- 它只能检查静止画面，声音和动态效果要自己过一遍。

### 注意

- 只支持 Mac。第一次先拿短片试，重要的工程先备份。
- 用 AI 配音时，文案会发到字节的服务器。如果另装微软备用配音，剪映配音失败后还可能发给微软。

## 现状

2026-12-25 在 macOS、剪映 12.1.0 上，用隔离目录和真实加密工程的副本测过。用本工具新建的工程还没在剪映窗口里走过一遍「打开、手改、再读回」。

2026-12-27 旧版按原安装步骤在空目录里从零装过一遍，新建、另存下一版、对比改动都正常（用的是隔离目录，没经过剪映窗口）。同一天用 Codex 在测试工程上改字、另存下一版、对比改动也正常。

精简版已在 Mac 隔离目录用 Python 3.10 和 Codex 自带的 Python 3.12 试装。已测新建、导入图片、加字幕、另存、对比。用本地测试音频验证了内置工具探测时长和变速，未调用在线配音，未在剪映窗口内验收。

剪映的加密格式和配音接口都不是官方公开的，剪映升级后可能失效，也可能不符合剪映的用户协议，请自行判断。

## 许可证

本仓库用 [MIT](LICENSE)。`依赖/` 里的补丁含有 jianying-editor-skill（MIT，Copyright (c) 2026 luoluoluo22）的少量原代码。两个依赖项目各按自己的许可证使用。

本项目与剪映、字节跳动没有关系。
