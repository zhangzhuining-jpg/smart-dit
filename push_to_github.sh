#!/bin/bash
# Smart DIT - 一键推送到 GitHub
# 用法: 在终端中执行 bash push_to_github.sh

set -e

echo ""
echo "=========================================="
echo "  Smart DIT - 推送到 GitHub"
echo "=========================================="
echo ""

# 检查 gh CLI
if ! command -v gh &> /dev/null; then
    echo "GitHub CLI 未安装，正在安装..."
    if command -v brew &> /dev/null; then
        brew install gh
    else
        echo "请先安装 Homebrew:"
        echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
        echo "然后执行: brew install gh"
        exit 1
    fi
fi

# 登录
echo "检查 GitHub 登录状态..."
if ! gh auth status &> /dev/null; then
    echo "请登录 GitHub（会打开浏览器）..."
    gh auth login
fi

echo ""
echo "创建远程仓库并推送..."
gh repo create smart-dit \
    --public \
    --source=. \
    --remote=origin \
    --push \
    --description "AI-powered DIT tool for video editors. Metadata extraction, timecode grouping, CLIP semantic search."

echo ""
echo "=========================================="
echo "  推送完成！"
echo "=========================================="
echo ""
gh repo view --web
