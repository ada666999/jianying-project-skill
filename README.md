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

## 目录要这样摆

`jy.py` 按相对位置找依赖，三个文件夹必须并排，名字也要一致：

```
某个目录/
├── 剪映工程skill/                      本仓库
├── jianying-draft-kit_剪映工程读写/
│   ├── jyhelp.py                       从 依赖/ 复制过来
│   ├── src/                            jianying-draft-kit 的仓库
│   └── .venv/                          python3.12，装 cryptography、pillow
└── jianying-editor/                    jianying-editor-skill 的仓库，打上补丁
    └── .venv/                          python3.12，装它的 requirements.txt
```

打补丁：在 `jianying-editor/` 里运行 `git apply ../剪映工程skill/依赖/jianying-editor-本地补丁.patch`。

最后把本仓库软链到 `~/.claude/skills/剪映工程`。

## 现状

2026-12-25 在 macOS、剪映 12.1.0 上，用隔离目录和真实加密工程的副本测过。用本工具新建的工程还没在剪映窗口里走过一遍「打开、手改、再读回」。

剪映的加密格式和配音接口都不是官方公开的，剪映升级后可能失效。
