# 剪映工程 skill

让 AI 助手和人轮流改同一个剪映工程：AI 搭工程 → 人在剪映里手动改 → AI 读出改了什么 → 在人改过的版本上接着改。改完始终是剪映里可编辑的原生工程。

- `SKILL.md`：给 AI 看的流程和用法
- `jy.py`：统一入口（list / new / diff / edit / tts / view / preview / register）
- `依赖/jyhelp.py`：登记首页、改工程名、写回加密工程的小工具
- `依赖/jianying-editor-本地补丁.patch`：对 jianying-editor 的修正（转场和特效接口、保存时效果丢失、macOS 路径）

## 依赖（不在本仓库里，要另外装）

| 项目 | 版本 | 用来做什么 |
|---|---|---|
| [jianying-draft-kit](https://github.com/LingK9999/jianying-draft-kit)（Apache-2.0） | `a5707477a634` | 读写加密工程、所有剪辑操作、后台渲染 |
| [jianying-editor-skill](https://github.com/isYangs/jianying-editor-skill)（MIT） | `b7225641d39a` | 新建空白工程、AI 配音 |

另需 macOS、剪映专业版官网版、Python 3.12、ffmpeg。

## 安装

先装好剪映专业版、Python 3.12 和 ffmpeg（用 Homebrew 的话：`brew install python@3.12 ffmpeg`），再把下面整段粘进终端。想换安装位置就改第一行，后面链接命令里的路径也要跟着改。

```bash
mkdir -p ~/jianying-tools && cd ~/jianying-tools

# 1. 本仓库
git clone https://github.com/ada666999/jianying-project-skill 剪映工程skill

# 2. 读写工程的底层工具
git clone https://github.com/LingK9999/jianying-draft-kit jianying-draft-kit_剪映工程读写/src
git -C jianying-draft-kit_剪映工程读写/src checkout -q a5707477a634
cp 剪映工程skill/依赖/jyhelp.py jianying-draft-kit_剪映工程读写/
python3.12 -m venv jianying-draft-kit_剪映工程读写/.venv
jianying-draft-kit_剪映工程读写/.venv/bin/pip install cryptography pillow

# 3. 新建空白工程和配音用的工具
git clone https://github.com/isYangs/jianying-editor-skill jianying-editor
git -C jianying-editor checkout -q b7225641d39a
git -C jianying-editor apply ../剪映工程skill/依赖/jianying-editor-本地补丁.patch
python3.12 -m venv jianying-editor/.venv
jianying-editor/.venv/bin/pip install -r jianying-editor/requirements.txt
```

最后一步看你用哪个 AI，两个都用就都跑。

Claude Code：

```bash
mkdir -p ~/.claude/skills && ln -s ~/jianying-tools/剪映工程skill ~/.claude/skills/剪映工程
```

Codex：

```bash
mkdir -p ~/.codex/skills && ln -s ~/jianying-tools/剪映工程skill ~/.codex/skills/剪映工程
```

装好后新开一个对话才会生效。用 Codex 时，它的沙箱会拦住后台出静帧，也可能拦住写入「影片」文件夹里的剪映工程，弹出授权时请允许。

三个文件夹必须并排，名字也别改，`jy.py` 按相对位置找它们。

装完检查一下，能列出你剪映里的工程就是好了：

```bash
python3 ~/jianying-tools/剪映工程skill/jy.py list
```

## 怎么用

直接跟 AI 说话就行，例如：

- 「用这几段素材搭个剪映工程，竖屏，加字幕」
- 「我在剪映里改过了，看看我改了什么，接着把结尾缩短两秒」

工程在剪映里开着时只能读。让 AI 改之前，先存盘并返回剪映首页。

## 现状

2026-12-25 在 macOS、剪映 12.1.0 上，用隔离目录和真实加密工程的副本测过。用本工具新建的工程还没在剪映窗口里走过一遍「打开、手改、再读回」。

2026-12-27 按上面的步骤在空目录里从零装过一遍，新建、另存下一版、对比改动都正常（用的是隔离目录，没经过剪映窗口）。同一天用 Codex 在测试工程上改字、另存下一版、对比改动也正常。

剪映的加密格式和配音接口都不是官方公开的，剪映升级后可能失效，也可能不符合剪映的用户协议，请自行判断。重要的工程先备份。用 AI 配音时，文案会发到字节的服务器。

做不到的：导出成片、智能抠像、运动跟踪、倒放、定格，这些要在剪映里手动做。

## 许可证

本仓库用 [MIT](LICENSE)。`依赖/` 里的补丁含有 jianying-editor-skill（MIT，Copyright (c) 2026 luoluoluo22）的少量原代码。两个依赖项目各按自己的许可证使用。

本项目与剪映、字节跳动没有关系。
