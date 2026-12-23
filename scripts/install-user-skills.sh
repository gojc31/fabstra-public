#!/usr/bin/env bash
# Install or update the user skills and agents shipped in user-skills/ into ~/.claude.
#
# Copies user-skills/skills/<name> to <home>/.claude/skills/<name> and
# user-skills/agents/*.md to <home>/.claude/agents/ (their LICENSE goes along as
# user-skills-agents-LICENSE, a non-.md name Claude Code ignores), replacing the
# {{SKILLS_DIR}} placeholder with the real skills folder (Windows form under
# Git Bash, so the result matches install-user-skills.ps1). A skill folder or
# agent file that already exists and differs is backed up first to
# <home>/.claude/backups/user-skills-<timestamp>/ and then replaced. Skills and
# agents that are not in the repo are never touched.
# Machine override: when <home>/.fabstra-local/skills/<name>/ exists and holds
# at least one non-cache file, that folder is installed for skill <name> instead
# of the repo copy (in ~/.claude and, with --sync-antigravity, ~/.gemini and
# ~/.agents/skills/). Empty or cache-only override folders are ignored with a
# warning so they never delete an installed skill.
#
# Usage: scripts/install-user-skills.sh [--dry-run] [--home DIR] [--sync-antigravity] [--sync-t3-themes] [--sync-neon-agents]
#   --dry-run           print what would change; write nothing
#   --home DIR          install under DIR instead of $HOME (for testing)
#   --sync-antigravity  mirror fabstra + user skills into ~/.gemini/config/skills (and shared agent skills into ~/.agents/skills/)
#                       and link existing T3 Code Antigravity provider config/skills folders to ~/.gemini/config/skills
#   --sync-t3-themes    copy custom T3 Code themes from t3-code/themes/ into ~/.t3/userdata/themes/
#   --sync-neon-agents  install t3-code/neon-AGENTS.template.md into ~/.gemini/AGENTS.md and T3 Antigravity providers
# Needs: bash, perl, diff, cmp (all in Git for Windows, macOS, Linux).
set -euo pipefail

DRY=0
SYNC_ANTIGRAVITY=0
SYNC_T3_THEMES=0
SYNC_NEON_AGENTS=0
TARGET_HOME="${HOME}"
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --sync-antigravity) SYNC_ANTIGRAVITY=1 ;;
    --sync-t3-themes) SYNC_T3_THEMES=1 ;;
    --sync-neon-agents) SYNC_NEON_AGENTS=1 ;;
    --home) [ $# -ge 2 ] || { echo "--home needs a folder" >&2; exit 2; }; TARGET_HOME="$2"; shift ;;
    --home=*) TARGET_HOME="${1#--home=}" ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

command -v perl >/dev/null 2>&1 || { echo "perl is required (it ships with Git for Windows, macOS and Linux)" >&2; exit 1; }

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC_SKILLS="$REPO_ROOT/user-skills/skills"
SRC_AGENTS="$REPO_ROOT/user-skills/agents"
[ -d "$SRC_SKILLS" ] || { echo "no user-skills/skills folder at $SRC_SKILLS - run this from a clone of the repo" >&2; exit 1; }

WINDOWS=0
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WINDOWS=1 ;; esac
if [ "$WINDOWS" = 1 ]; then TARGET_HOME="$(cygpath -u "$TARGET_HOME")"; fi
case "$TARGET_HOME" in /*) ;; *) TARGET_HOME="$PWD/$TARGET_HOME" ;; esac
TARGET_HOME="${TARGET_HOME%/}"

CLAUDE_DIR="$TARGET_HOME/.claude"
DST_SKILLS="$CLAUDE_DIR/skills"
DST_AGENTS="$CLAUDE_DIR/agents"
LOCAL_SKILLS="$TARGET_HOME/.fabstra-local/skills"
SKIP_FILE="$TARGET_HOME/.fabstra-local/skip-skills.txt"
BACKUP_ROOT="$CLAUDE_DIR/backups/user-skills-$(date +%Y%m%d-%H%M%S)"
if [ "$WINDOWS" = 1 ]; then SKILLS_DIR_VALUE="$(cygpath -w "$DST_SKILLS")"; else SKILLS_DIR_VALUE="$DST_SKILLS"; fi
export SKILLS_DIR_VALUE WINDOWS

# Skills this installer never writes by default (here or in ~/.gemini): the machine keeps its own copy
# unless --sync-neon-agents is passed (or skip-skills.txt explicitly lists it).
SKIP_SKILLS=()
if [ "$SYNC_NEON_AGENTS" != 1 ]; then SKIP_SKILLS+=("auto-orchestrate"); fi
if [ -f "$SKIP_FILE" ]; then
  while IFS= read -r _line || [ -n "$_line" ]; do
    _t="$(printf '%s' "$_line" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    if [ -n "$_t" ] && [ "${_t#\#}" = "$_t" ]; then
      SKIP_SKILLS+=("$_t")
    fi
  done < "$SKIP_FILE"
fi

is_skipped() {
  local needle="$1" item
  for item in "${SKIP_SKILLS[@]+"${SKIP_SKILLS[@]}"}"; do
    [ "$item" = "$needle" ] && return 0
  done
  return 1
}

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

substitute() {
  # Replace the placeholder in every text file under $1 that contains it.
  # Off Windows, the backslashes in the path tail after the placeholder become slashes.
  { grep -rlIF '{{SKILLS_DIR}}' "$1" 2>/dev/null || true; } | while IFS= read -r f; do
    perl -pi -e '
      if ($ENV{WINDOWS} ne "1") {
        s{\{\{SKILLS_DIR\}\}((?:\\[\w.\-]+)+)}{ my $t = $1; $t =~ tr{\\}{/}; $ENV{SKILLS_DIR_VALUE} . $t }ge;
      }
      s{\{\{SKILLS_DIR\}\}}{$ENV{SKILLS_DIR_VALUE}}g;
    ' "$f"
  done
}

BACKED_UP=0
backup() {  # backup <path> <sub-path under the backup folder>
  mkdir -p "$(dirname "$BACKUP_ROOT/$2")"
  cp -a "$1" "$BACKUP_ROOT/$2"
  BACKED_UP=$((BACKED_UP + 1))
}

skill_has_files() {  # returns 0 if $1 has at least one non-cache file
  [ -d "$1" ] || return 1
  [ -n "$(find "$1" \( -name __pycache__ -o -name .pytest_cache \) -prune -o -type f -print 2>/dev/null)" ]
}

if [ "$DRY" = 1 ]; then MODE="DRY RUN - nothing is written"; else MODE="install"; fi
echo "user-skills $MODE"
echo "  from   $REPO_ROOT/user-skills"
echo "  skills $DST_SKILLS"
echo "  agents $DST_AGENTS"

N_NEW=0; N_UPD=0; N_SAME=0
for src in "$SRC_SKILLS"/*/; do
  name="$(basename "$src")"
  if is_skipped "$name"; then
    printf '  skill  %-10s %s (skip-skills)\n' skipped "$name"
    continue
  fi
  actual_src="${src%/}"
  note=""
  override_src="$LOCAL_SKILLS/$name"
  if [ -d "$override_src" ]; then
    if skill_has_files "$override_src"; then
      actual_src="$override_src"
      note=" (local override)"
      mkdir -p "$STAGE/overrides"
      touch "$STAGE/overrides/$name"
    else
      printf '  warn   empty local override ignored for %s (%s); using repo copy\n' "$name" "$override_src"
    fi
  fi
  stage="$STAGE/skills/$name"
  mkdir -p "$STAGE/skills"
  cp -a "$actual_src" "$stage"
  find "$stage" \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
  substitute "$stage"
  dst="$DST_SKILLS/$name"
  if [ ! -d "$dst" ]; then
    status=new; detail="($(find "$stage" -type f | wc -l | tr -d ' ') files)"
  else
    report="$(diff -rq -x __pycache__ -x .pytest_cache "$stage" "$dst" || true)"
    if [ -z "$report" ]; then
      status=unchanged; detail=""
    else
      changed=$(printf '%s\n' "$report" | grep -c '^Files .* differ$' || true)
      added=$(printf '%s\n' "$report" | grep -cF "Only in $stage" || true)
      removed=$(printf '%s\n' "$report" | grep -cF "Only in $dst" || true)
      status=updated; detail="($changed changed, $added added, $removed removed; backup first)"
    fi
  fi
  case "$status" in new) N_NEW=$((N_NEW+1)) ;; updated) N_UPD=$((N_UPD+1)) ;; *) N_SAME=$((N_SAME+1)) ;; esac
  printf '  skill  %-10s %s%s %s\n' "$status" "$name" "$note" "$detail"
  if [ "$DRY" = 1 ] || [ "$status" = unchanged ]; then continue; fi
  if [ -d "$dst" ]; then
    backup "$dst" "skills/$name"
    rm -rf "$dst"
  fi
  mkdir -p "$DST_SKILLS"
  cp -a "$stage" "$dst"
done

install_agent() {  # install_agent <source file> <installed name>
  local src="$1" name="$2" dst status
  cp "$src" "$STAGE/agents/$name"
  substitute "$STAGE/agents"
  dst="$DST_AGENTS/$name"
  if [ ! -f "$dst" ]; then status=new
  elif cmp -s "$STAGE/agents/$name" "$dst"; then status=unchanged
  else status=updated
  fi
  case "$status" in new) N_NEW=$((N_NEW+1)) ;; updated) N_UPD=$((N_UPD+1)) ;; *) N_SAME=$((N_SAME+1)) ;; esac
  printf '  agent  %-10s %s\n' "$status" "$name"
  if [ "$DRY" = 1 ] || [ "$status" = unchanged ]; then return 0; fi
  if [ "$status" = updated ]; then backup "$dst" "agents/$name"; fi
  mkdir -p "$DST_AGENTS"
  cp "$STAGE/agents/$name" "$dst"
}

if [ -d "$SRC_AGENTS" ]; then
  mkdir -p "$STAGE/agents"
  for src in "$SRC_AGENTS"/*.md; do
    [ -f "$src" ] || continue
    install_agent "$src" "$(basename "$src")"
  done
  # The agents' licence travels with them under a non-.md name, so Claude Code never loads it as an agent.
  if [ -f "$SRC_AGENTS/LICENSE" ]; then install_agent "$SRC_AGENTS/LICENSE" user-skills-agents-LICENSE; fi
fi

sync_dir() {  # sync_dir <kind> <name> <stage_dir> <dst_dir> <backup_sub>
  local kind="$1" name="$2" stage="$3" dst="$4" bsub="$5" status detail report changed added removed
  if [ ! -d "$dst" ]; then
    status=new; detail="($(find "$stage" -type f | wc -l | tr -d ' ') files)"
  else
    report="$(diff -rq -x __pycache__ -x .pytest_cache "$stage" "$dst" || true)"
    if [ -z "$report" ]; then
      status=unchanged; detail=""
    else
      changed=$(printf '%s\n' "$report" | grep -c '^Files .* differ$' || true)
      added=$(printf '%s\n' "$report" | grep -cF "Only in $stage" || true)
      removed=$(printf '%s\n' "$report" | grep -cF "Only in $dst" || true)
      status=updated; detail="($changed changed, $added added, $removed removed; backup first)"
    fi
  fi
  case "$status" in new) N_NEW=$((N_NEW+1)) ;; updated) N_UPD=$((N_UPD+1)) ;; *) N_SAME=$((N_SAME+1)) ;; esac
  printf '  %-6s %-10s %s %s\n' "$kind" "$status" "$name" "$detail"
  if [ "$DRY" = 1 ] || [ "$status" = unchanged ]; then return 0; fi
  if [ -d "$dst" ]; then
    backup "$dst" "$bsub"
    rm -rf "$dst"
  fi
  mkdir -p "$(dirname "$dst")"
  cp -a "$stage" "$dst"
}

if [ "$SYNC_ANTIGRAVITY" = 1 ]; then
  GEMINI_SKILLS="$TARGET_HOME/.gemini/config/skills"
  echo "  gemini $GEMINI_SKILLS"
  if [ -d "$REPO_ROOT/skills/fabstra" ]; then
    stage_fab="$STAGE/gemini/fabstra"
    mkdir -p "$STAGE/gemini"
    cp -a "$REPO_ROOT/skills/fabstra" "$stage_fab"
    find "$stage_fab" \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
    substitute "$stage_fab"
    sync_dir gemini fabstra "$stage_fab" "$GEMINI_SKILLS/fabstra" "gemini-skills/fabstra"
  fi
  for src in "$SRC_SKILLS"/*/; do
    name="$(basename "$src")"
    if is_skipped "$name"; then continue; fi
    stage="$STAGE/skills/$name"
    note=""
    if [ -f "$STAGE/overrides/$name" ]; then note=" (local override)"; fi
    sync_dir gemini "${name}${note}" "$stage" "$GEMINI_SKILLS/$name" "gemini-skills/$name"
    case "$name" in
      ab-vote|anatomy|cinetic-studio|create-verification-skill|fde-agent-delivery|flight-deck|harden|inspicado|match-reference|maxout|nano-banana-parallax|nanolize|recall|scannable|unhobble|video-notes|why|zoom-out)
        sync_dir agents "${name}${note}" "$stage" "$TARGET_HOME/.agents/skills/$name" "agents-skills/$name"
        ;;
    esac
  done
  AG_ROOT="$TARGET_HOME/.t3/userdata/providers/antigravity"
  if [ -d "$AG_ROOT" ]; then
    [ "$DRY" = 1 ] || mkdir -p "$GEMINI_SKILLS"
    for prov in "$AG_ROOT"/*/; do
      [ -d "$prov" ] || continue
      pname="$(basename "$prov")"
      cfg="${prov}config"
      link="$cfg/skills"
      if [ -L "$link" ] && [ "$(readlink "$link")" = "$GEMINI_SKILLS" ]; then
        printf '  t3-ag  %-10s %s\n' unchanged "$pname"
      else
        printf '  t3-ag  %-10s %s (-> .gemini/config/skills)\n' linked "$pname"
        if [ "$DRY" != 1 ]; then
          mkdir -p "$cfg"
          if [ -L "$link" ]; then
            rm -f "$link"
          elif [ -d "$link" ]; then
            backup "$link" "t3-ag-$pname/skills"
            rm -rf "$link"
          fi
          ln -s "$GEMINI_SKILLS" "$link"
        fi
      fi
    done
  fi
fi

if [ "$SYNC_T3_THEMES" = 1 ] && [ -d "$REPO_ROOT/t3-code/themes" ]; then
  DST_THEMES="$TARGET_HOME/.t3/userdata/themes"
  echo "  themes $DST_THEMES"
  for tf in "$REPO_ROOT/t3-code/themes"/*.json; do
    [ -f "$tf" ] || continue
    tname="$(basename "$tf")"
    tdst="$DST_THEMES/$tname"
    if [ ! -f "$tdst" ]; then tstatus=new
    elif cmp -s "$tf" "$tdst"; then tstatus=unchanged
    else tstatus=updated
    fi
    case "$tstatus" in new) N_NEW=$((N_NEW+1)) ;; updated) N_UPD=$((N_UPD+1)) ;; *) N_SAME=$((N_SAME+1)) ;; esac
    printf '  theme  %-10s %s\n' "$tstatus" "$tname"
    if [ "$DRY" = 1 ] || [ "$tstatus" = unchanged ]; then continue; fi
    if [ "$tstatus" = updated ]; then backup "$tdst" "t3-themes/$tname"; fi
    mkdir -p "$DST_THEMES"
    cp "$tf" "$tdst"
  done
fi

if [ "$SYNC_NEON_AGENTS" = 1 ] && [ -f "$REPO_ROOT/t3-code/neon-AGENTS.template.md" ]; then
  mkdir -p "$STAGE/neon"
  cp "$REPO_ROOT/t3-code/neon-AGENTS.template.md" "$STAGE/neon/AGENTS.md"
  substitute "$STAGE/neon"
  echo "  neon   $REPO_ROOT/t3-code/neon-AGENTS.template.md"
  sync_neon_file() {
    local kind="$1" label="$2" dst="$3" bsub="$4" st
    if [ ! -f "$dst" ]; then st=new
    elif cmp -s "$STAGE/neon/AGENTS.md" "$dst"; then st=unchanged
    else st=updated
    fi
    case "$st" in new) N_NEW=$((N_NEW+1)) ;; updated) N_UPD=$((N_UPD+1)) ;; *) N_SAME=$((N_SAME+1)) ;; esac
    printf '  %-6s %-10s %s\n' "$kind" "$st" "$label"
    if [ "$DRY" = 1 ] || [ "$st" = unchanged ]; then return 0; fi
    if [ "$st" = updated ]; then backup "$dst" "$bsub"; fi
    mkdir -p "$(dirname "$dst")"
    cp "$STAGE/neon/AGENTS.md" "$dst"
  }
  sync_neon_file gemini ".gemini/AGENTS.md" "$TARGET_HOME/.gemini/AGENTS.md" "gemini/AGENTS.md"
  AG_ROOT="$TARGET_HOME/.t3/userdata/providers/antigravity"
  if [ -d "$AG_ROOT" ]; then
    for prov in "$AG_ROOT"/*/; do
      [ -d "$prov" ] || continue
      pname="$(basename "$prov")"
      sync_neon_file t3-ag "$pname/AGENTS.md" "${prov}AGENTS.md" "t3-ag-$pname/AGENTS.md"
    done
  fi
fi

echo "Summary: $N_NEW new, $N_UPD updated, $N_SAME unchanged."
if [ "$DRY" = 1 ]; then
  echo "Dry run: nothing was written."
elif [ "$BACKED_UP" -gt 0 ]; then
  echo "Backup of what was replaced: $BACKUP_ROOT"
else
  echo "Nothing existing was replaced, so no backup was needed."
fi
echo "Skills and agents that are not in the repo were left alone."
