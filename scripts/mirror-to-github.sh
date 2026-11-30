#!/usr/bin/env bash
# Mirror this MAEP repo to a GitHub remote (run on a machine with GitHub auth).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

GITHUB_URL="${1:-}"
if [[ -z "$GITHUB_URL" ]]; then
  echo "用法: ./scripts/mirror-to-github.sh https://github.com/<你的用户名>/maep-console.git"
  echo "先在 GitHub 新建空仓库（不要勾选 README / .gitignore / license），再执行本脚本。"
  exit 1
fi

if git remote get-url github >/dev/null 2>&1; then
  git remote set-url github "$GITHUB_URL"
else
  git remote add github "$GITHUB_URL"
fi

git push -u github main
echo "已推送到: $GITHUB_URL"
echo "本地开发: git clone $GITHUB_URL && cd maep-console && 见 README"
