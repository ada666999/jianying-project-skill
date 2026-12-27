---
name: 剪映工程
description: 剪映工程（草稿）的统一入口：从零新建工程、读懂用户在剪映里手动改过的工程（加密的也能读）、说清用户改了哪里、在用户改过的版本上接着改、后台渲染画面检查排版、剪映 AI 配音。用户说「搭个剪映工程」「新建剪映工程」「做成剪映工程」「导出成剪映草稿」「我改过了，接着改」「在我改的版本上再改」「看看我在剪映里改了什么」「读一下这个剪映工程」「把工程里的××换成××」「套上一期的工程」「剪映里加字幕/换素材/加转场」，或提到剪映首页里的某个工程名、JianyingPro Drafts、draft_content.json 时，都用这个 skill。它取代 jianying-editor，只要改动应当留在剪映里可编辑，就先用它。
---

# 剪映工程

这个 skill 为一种来回协作而做：**我搭工程 → 用户在剪映里动手改 → 我读出改了什么 → 按新要求在用户的版本上接着改**，可以循环很多轮。用户的手工改动是最值钱的部分，所以每一步都以「不弄丢用户改的东西」为先。

入口。优先用当前助手对应的 `jy` 启动器，它会使用技能的隔离环境。不要安装 Homebrew、全局 Python、独立 FFmpeg，也不要自动升级剪映或执行上游安装命令。只有安装请求才按本仓库 README 运行安装脚本。

```bash
# Codex
~/.codex/skills/剪映工程/jy list 关键字
# Claude Code
~/.claude/skills/剪映工程/jy list 关键字
```

## 一轮怎么走

1. **新建**：`new 工程名 --size 1080x1920 --fps 30 --ops 操作.json`。不给 `--ops` 就是空白工程。套上一期版式时别新建，直接对上一期 `edit … --to 新名`。
2. **交给用户**：告诉用户工程名。剪映开着时首页暂时看不到，等用户 ⌘Q 退出后会自动登记，提醒这一句即可，别替用户退剪映。
3. **用户说改好了**：先 `diff 工程名`。用一两句话向用户复述看到的改动，再动手；这样读漏了用户能当场发现。
4. **接着改**：`edit 工程名 --ops 操作.json`。默认复制成下一版（v2、v3…，「_最新」自动挪到新版上），原工程不动。
5. **自查**：`preview 新工程名 --at 1.5 4 --output 新目录`，实际打开图片看字幕遮挡和排版，再交付。

新要求与用户手改的地方冲突时，以用户刚说的为准；没提到的地方一律保留用户改过的样子，别顺手改回初版。

## 命令

| 命令 | 用途 |
|---|---|
| `list [关键字]` | 找工程名 |
| `new 名 [--size] [--fps] [--ops]` | 新建 |
| `diff 名 [--base 另一工程或备份文件] [--json]` | 用户改了什么。行尾 `#` 后面是片段 ID，可直接用在操作里 |
| `edit 名 --ops f [--to 新名] [--dry-run]` | 另存下一版再改。`--in-place` 只对我建的、用户还没动过的工程有效 |
| `tts "文案或txt" 输出目录 [--voice] [--speed] [--start 秒] [--no-sub]` | 逐句配音，并生成带配音和字幕的 `操作.json` |
| `view / inspect / preview 名 …` | 概览 / 查片段 / 后台出图 |
| `api [函数名]`、`resources transition --query 叠化` | 查全部 120 多个操作的参数 / 本机已缓存的特效 |
| `register 名` | 重新登记到首页 |

`diff` 的起点是每次交付时自动存的快照；不是经这里交付的工程，会退回剪映自己最早的备份，或用 `--base` 指定。

## 操作文件

JSON 数组，每项用 `fn` 指定函数。时间写 `"2.5s"` 或整数微秒。`as` 起别名，后面用 `$别名` 引用。坐标是离画布中心的像素，上和右为正。

```json
[
  {"fn":"add_track","kind":"video","name":"主画面","as":"v"},
  {"fn":"add_media_clip","track":"$v","path":"/绝对路径/a.mp4","start":"0s","duration":"3s","src_start":"1s","as":"c1"},
  {"fn":"add_media_clip","track":"$v","path":"/绝对路径/b.mp4","start":"3s","duration":"3s"},
  {"fn":"set_transition","seg":"$c1","name":"叠化","duration":"0.5s"},
  {"fn":"add_track","kind":"text","name":"标题","as":"t"},
  {"fn":"add_text","track":"$t","text":"标题","start":"0s","duration":"3s","size":14,"y":500},
  {"fn":"set_text","seg":"已有片段的ID","text":"改字"},
  {"fn":"replace_media","seg":"已有片段的ID","path":"/绝对路径/新素材.mp4"}
]
```

常用：`split_segment`、`delete_segment`、`trim_source`、`retime_group`、`move_group`、`set_speed`、`set_scale`、`set_position`、`set_keyframes`、`set_volume_db`、`set_fade`、`import_srt`、`highlight_text`、`set_text_style`、`set_animation`、`add_filter`、`add_mosaic`。参数以 `api 函数名` 为准，不要猜。

更细的组合写法在 `../jianying-draft-kit_剪映工程读写/src/jianying-draft-kit/references/`（相对本文件夹的真实位置，软链要先解开）：时间线和声音看 `operations.md`，字幕、花字、复合片段、套版式看 `packaging.md`，查询看 `view.md`，出图看 `preview.md`。

## 注意

- **工程在剪映里开着就只读**（有 `.locked`）。此时磁盘上是旧内容，改了会被剪映存盘盖掉。请用户存盘并返回首页，不要删锁、不要强退剪映。
- **在 Codex 的沙箱里**，写「影片」文件夹可能被拦，`preview` 会报 `videoeditor_clipflow_startup_failed`。这是权限问题，不是工程坏了：申请在沙箱外运行，别反复重试。
- **素材要放在不会被清掉的地方**，别引用 scratchpad 里的文件，否则用户打开时素材丢失。配音输出目录同理。
- 花字、特效、转场只能用本机剪映已缓存的。`resources` 查不到就请用户在剪映里点一次让它下载，别拿贴图冒充。
- 配音走剪映的非官方接口，文案会发到字节的服务器；仅在另装 edge-tts 后才有微软备用音色，切换时文案也会发到微软，输出里有 ⚠️，要告诉用户。别跑 `list_tts_speakers.py --help`，它会真的逐个试音。
- 做不到：导出成片、智能抠像、运动跟踪、倒放、定格。请用户在剪映里做。预览只有静帧，声音和动态效果也要用户过一遍。
- 加密格式是逆向来的，2026-12-25 在剪映 12.1.0 上可用。剪映升级后先拿副本试，读不了就停下说明，别硬写。
- 改坏了能找回：备份在 `jianying-draft-kit_剪映工程读写/备份/`，交付快照在本目录 `快照/`（每个工程留最近 10 份）。
