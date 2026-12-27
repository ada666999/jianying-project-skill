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
- 用 AI 配音时，文案会发到字节的服务器。

## 现状

2026-12-25 在 macOS、剪映 12.1.0 上，用隔离目录和真实加密工程的副本测过。用本工具新建的工程还没在剪映窗口里走过一遍「打开、手改、再读回」。

2026-12-27 按上面的步骤在空目录里从零装过一遍，新建、另存下一版、对比改动都正常（用的是隔离目录，没经过剪映窗口）。同一天用 Codex 在测试工程上改字、另存下一版、对比改动也正常。

剪映的加密格式和配音接口都不是官方公开的，剪映升级后可能失效，也可能不符合剪映的用户协议，请自行判断。

## 许可证

本仓库用 [MIT](LICENSE)。`依赖/` 里的补丁含有 jianying-editor-skill（MIT，Copyright (c) 2026 luoluoluo22）的少量原代码。两个依赖项目各按自己的许可证使用。

本项目与剪映、字节跳动没有关系。
