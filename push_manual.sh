#!/bin/bash
# Smart DIT - 手动推送（不需要 gh CLI）
# 用法: bash push_manual.sh <你的GitHub用户名>

if [ -z "$1" ]; then
    echo "用法: bash push_manual.sh <你的GitHub用户名>"
    echo "示例: bash push_manual.sh chenguanxi"
    exit 1
fi

USERNAME=$1
REPO_URL="https://github.com/${USERNAME}/smart-dit.git"

echo ""
echo "步骤 1: 请先在 GitHub 上创建仓库"
echo "  打开: https://github.com/new"
echo "  Repository name: smart-dit"
echo "  不要勾选 README / .gitignore / License"
echo ""
read -p "创建好了按回车继续..."

echo ""
echo "步骤 2: 推送代码..."
git remote add origin "$REPO_URL" 2>/dev/null || git remote set-url origin "$REPO_URL"
git branch -M main
git push -u origin main

echo ""
echo "完成！仓库地址: https://github.com/${USERNAME}/smart-dit"
