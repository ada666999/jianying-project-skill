#!/bin/bash
# macOS 自带的 bash 3.2 即可运行。所有工具放在用户目录内。
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -s) == Darwin ]] || { echo '仅支持 macOS。'; exit 1; }
case ${1:-} in
    codex|claude) link="$HOME/.$1/skills/剪映工程" ;;
    *) echo '用法：bash install.sh codex 或 bash install.sh claude'; exit 2 ;;
esac
root="$HOME/jianying-tools/mac"
skill="$root/剪映工程skill"
kit="$root/jianying-draft-kit_剪映工程读写"
editor="$root/jianying-editor"
if [[ -e "$link" || -L "$link" ]]; then
    if [[ "$link" -ef "$skill" && -x "$skill/jy" ]]; then
        "$skill/jy" --help >/dev/null
        echo "已安装，跳过重复下载：$link"
        exit 0
    fi
    echo "已有同名技能，未覆盖。请先核对 $link"
    exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
download() {
    curl -fLSs --retry 2 --connect-timeout 12 --max-time 120 "$1" -o "$tmp/file.tgz"
    echo "$2  $tmp/file.tgz" | shasum -a 256 -c - >/dev/null
}

if [[ ! -f "$root/.installed" ]]; then
    mkdir -p "$HOME/jianying-tools"
    mkdir "$root" || { echo "已存在 ${root}，未覆盖。"; exit 1; }
    trap 'rm -rf "$tmp" "$root"' EXIT
    mkdir -p "$skill" "$kit/src" "$editor"
    cp jy jy.py SKILL.md LICENSE "$skill/"
    chmod +x "$skill/jy"
    cp 依赖/jyhelp.py "$kit/"

    echo '1/3 检查 Python'
    py=''
    for p in "$(command -v python3.12 || true)" "$(command -v python3 || true)" \
        "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3" \
        /opt/homebrew/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3.1[0-4] /usr/local/bin/python3.1[0-4]; do
        [[ -x "$p" && "$p" != /usr/bin/* ]] || continue
        if "$p" -I -c 'import sys, venv, ensurepip; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,14))' 2>/dev/null; then
            py=$p
            break
        fi
    done
    if [[ -z "$py" ]]; then
        echo '未找到合适的 Python，下载项目专用 Python 3.12（约 17 MB）'
        case $(uname -m) in
            arm64) arch=aarch64; hash=38f71c324ae14ee5ef844c62e06b6faa5ba3040c898b4c1d03b8b6e88794356b ;;
            x86_64) arch=x86_64; hash=bf9e2eb4834272cae196e4a8473d48f15878114cedbc278fe53cd85ab28dc0ed ;;
            *) echo '不支持的处理器'; exit 1 ;;
        esac
        download "https://releases.astral.sh/github/python-build-standalone/releases/download/20260414/cpython-3.12.13%2B20260414-$arch-apple-darwin-install_only_stripped.tar.gz" "$hash"
        tar -xzf "$tmp/file.tgz" -C "$root"
        py="$root/python/bin/python3"
    fi
    echo "使用 $py"
    "$py" -I -m venv "$kit/.venv"
    py="$kit/.venv/bin/python"
    "$py" -I -m pip --disable-pip-version-check install --only-binary=:all: --retries 2 --timeout 20 pillow 'websockets>=14,<17'

    echo '2/3 下载并校验剪映组件，提取 Mac 使用的文件'
    download https://codeload.github.com/LingK9999/jianying-draft-kit/tar.gz/a5707477a634e0e9ac10d584f1b27b280a41b3c3 3141f149a5c584d000ee0b6f09877ccd7fcda5c4f13aa42affd32d12352819fc
    tar -xzf "$tmp/file.tgz" -C "$kit/src" --strip-components=1 --exclude='*/runtime' '*/jianying-draft-kit' '*/LICENSE'
    download https://codeload.github.com/isYangs/jianying-editor-skill/tar.gz/b7225641d39a9cd354ec265e2f6101b009fa1b44 66d174e633a68f3c6cb3bc06d95b7bf668ffde97d497be16272e0908c91306c3
    tar -xzf "$tmp/file.tgz" -C "$editor" --strip-components=1 '*/scripts/vendor/pyJianYingDraft/assets/*.json' '*/scripts/universal_tts.py' '*/scripts/utils/config.py' '*/LICENSE'

    echo '3/3 在临时目录验证新建和另存'
    (
        export JY_ROOT="$tmp/root.json" JY_DRAFTS="$tmp" JY_SNAP="$tmp/snap" JY_BACKUP_DIR="$tmp/backup"
        echo '{"all_draft_store":[{}]}' > "$JY_ROOT"
        echo '[{"fn":"add_track","kind":"text","as":"t"},{"fn":"add_text","track":"$t","text":"测试","start":"0s","duration":"2s"}]' > "$tmp/ops.json"
        "$skill/jy" new 测试
        "$skill/jy" edit 测试 --ops "$tmp/ops.json" --to 测试2
        "$py" -B - "$editor/scripts" "$kit" <<'PYTHON'
import json, os, shutil, sys
from pathlib import Path
sys.path[:0] = sys.argv[1:]
import PIL, websockets, universal_tts, jyhelp
from lib.jy_ops import media_tool
index = json.loads(Path(os.environ['JY_ROOT']).read_text())
if index['all_draft_store'][0]['tm_duration'] != 2000000:
    sys.exit('安装自检失败，字幕时长不正确。')
for tool in ('ffprobe', 'ffmpeg'):
    print(tool, shutil.which(media_tool(tool)) or '未找到。音视频相关操作可能受限，请检查剪映官网版的 Resources。')
PYTHON
    )
    touch "$root/.installed"
    trap 'rm -rf "$tmp"' EXIT
fi
"$skill/jy" --help >/dev/null
mkdir -p "$(dirname "$link")"
ln -s "$skill" "$link"
echo "已安装到 ${link}，请新开一个对话。"
if [[ ! -d "$HOME/Movies/JianyingPro Drafts" || ! -f "$HOME/Movies/JianyingPro/User Data/Projects/com.lveditor.draft/root_meta_info.json" ]]; then
    echo '未检测到默认草稿目录或首页索引。首次使用请先在剪映中建一个草稿并返回首页。自定义路径请核对 JY_DRAFTS。'
fi
