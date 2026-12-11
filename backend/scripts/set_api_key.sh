#!/bin/zsh
# Paste your Anthropic API key (hidden input) and store it in career-intelligence/.env (chmod 600, git-ignored).
cd "$(dirname "$0")/../.." || exit 1
[ -f .env ] || cp .env.example .env
print -n "Paste your Anthropic API key (input hidden), then press Enter / 粘贴 API key 后按回车: "
read -rs KEY
print
KEY="${KEY//[[:space:]]/}"
if [[ "$KEY" != sk-ant-* ]]; then
  print "✗ That does not look like an Anthropic key (should start with sk-ant-). Nothing saved."
  exit 1
fi
awk -v k="$KEY" '/^ANTHROPIC_API_KEY=/{print "ANTHROPIC_API_KEY=" k; found=1; next} {print} END{if(!found) print "ANTHROPIC_API_KEY=" k}' .env > .env.tmp && mv .env.tmp .env
chmod 600 .env
unset KEY
print "✓ Saved to .env (ends with ${$(grep '^ANTHROPIC_API_KEY=' .env | cut -d= -f2):(-4)}). Restart ./start.sh to use it."
