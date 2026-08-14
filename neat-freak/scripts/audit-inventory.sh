#!/usr/bin/env bash
# Read-only inventory for Neat Freak Codex. Prints metadata and paths only.

set -euo pipefail

usage() {
  echo "usage: $0 [--scope delta|full] <project-root>" >&2
  exit 64
}

SCOPE="delta"
if [[ $# -ge 2 && "$1" == "--scope" ]]; then
  SCOPE="$2"
  shift 2
fi

[[ "$SCOPE" == "delta" || "$SCOPE" == "full" ]] || usage
[[ $# -eq 1 ]] || usage
[[ -d "$1" ]] || { echo "[ERR] project root is not a directory: $1" >&2; exit 66; }

PROJECT_ROOT="$(cd "$1" && pwd -P)"
SEEN_RULE_FILES=$'\n'

section() {
  printf '\n## %s\n' "$1"
}

file_size() {
  local file="$1"
  local lines bytes
  lines="$(wc -l < "$file" | tr -d ' ')"
  bytes="$(wc -c < "$file" | tr -d ' ')"
  printf '%s\tlines=%s\tbytes=%s\n' "$file" "$lines" "$bytes"
}

describe_rule_file() {
  local file="$1"
  case "$SEEN_RULE_FILES" in
    *$'\n'"$file"$'\n'*) return ;;
  esac
  SEEN_RULE_FILES+="$file"$'\n'
  if [[ -L "$file" ]]; then
    local target state
    target="$(readlink "$file")"
    if [[ -e "$file" ]]; then state="valid"; else state="broken"; fi
    printf '%s\tsymlink=%s\tstate=%s\n' "$file" "$target" "$state"
  elif [[ -f "$file" ]]; then
    file_size "$file"
  fi
}

list_all_markdown() {
  find "$PROJECT_ROOT" \
    \( -name .git -o -name node_modules -o -name .next -o -name dist -o -name build -o -name .venv -o -name venv -o -name __pycache__ -o -name target -o -name vendor -o -name .turbo -o -name .cache \) -prune \
    -o -type f \( -name '*.md' -o -name '*.mdx' \) -print \
    | LC_ALL=C sort
}

printf '# neat-freak-codex inventory v1\n'
printf 'project_root=%s\n' "$PROJECT_ROOT"
printf 'scope=%s\n' "$SCOPE"
printf 'generated_at=%s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

section "platform-directories"
for dir in "$HOME/.codex" "$HOME/.agents" "$HOME/.claude" "$HOME/.cursor" \
  "$HOME/.gemini" "$HOME/.qoder" "$HOME/.trae" "$HOME/.iflow" "$HOME/.codebuddy"; do
  [[ -d "$dir" ]] && printf '%s\n' "$dir"
done

section "other-agent-rule-artifacts"
for rel in CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md .cursorrules .windsurfrules .cursor/rules .qoder .trae .iflow; do
  [[ -e "$PROJECT_ROOT/$rel" ]] && printf '%s\n' "$PROJECT_ROOT/$rel"
done
true

section "git"
HAS_GIT="false"
if git -C "$PROJECT_ROOT" rev-parse --show-toplevel >/dev/null 2>&1; then
  HAS_GIT="true"
  GIT_ROOT="$(git -C "$PROJECT_ROOT" rev-parse --show-toplevel)"
  printf 'git_root=%s\n' "$GIT_ROOT"
  printf 'branch=%s\n' "$(git -C "$PROJECT_ROOT" branch --show-current 2>/dev/null || true)"
  printf 'head=%s\n' "$(git -C "$PROJECT_ROOT" rev-parse HEAD)"
  printf 'status_entries=%s\n' "$(git -C "$PROJECT_ROOT" status --porcelain=v1 -uall | wc -l | tr -d ' ')"
  printf 'worktrees=%s\n' "$(git -C "$PROJECT_ROOT" worktree list --porcelain | awk '$1 == "worktree" {n++} END {print n+0}')"
else
  printf 'git_root=none\n'
fi

section "rule-chain-candidates"
cursor="$PROJECT_ROOT"
while :; do
  for rel in AGENTS.override.md AGENTS.md CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md; do
    describe_rule_file "$cursor/$rel"
  done
  [[ "$cursor" == "/" ]] && break
  parent="$(dirname "$cursor")"
  [[ "$parent" == "$cursor" ]] && break
  cursor="$parent"
done
for file in \
  "$HOME/.codex/AGENTS.override.md" \
  "$HOME/.codex/AGENTS.md" \
  "$HOME/.claude/CLAUDE.md"; do
  describe_rule_file "$file"
done

if [[ "$SCOPE" == "delta" ]]; then
  section "delta-paths"
  if [[ "$HAS_GIT" == "true" ]]; then
    git -C "$PROJECT_ROOT" status --porcelain=v1 -uall
  else
    printf 'unavailable: no git repository; derive delta from the user request and current task\n'
  fi

  section "delta-guidance"
  printf '%s\n' 'Read only the applicable rule chain, documentation entry points, changed paths, and their direct references.'
else
  section "project-markdown"
  list_all_markdown

  section "project-markdown-count"
  list_all_markdown | awk 'END {print NR+0}'

  section "root-entries"
  find "$PROJECT_ROOT" -mindepth 1 -maxdepth 1 -print | LC_ALL=C sort
fi
