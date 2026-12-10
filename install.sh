#!/bin/sh
# Install or upgrade aidlc in the current git repo. Needs Docker, and curl or wget.
# Usage and examples: `sh install.sh --help` (the text is in usage() below).
#
# Environment:
#   AIDLC_REF=v0.11.10   install a tag or branch (default: main)
#   GH_TOKEN=...       needed while the aidlc repo is private
#   AIDLC_REPO=o/r     install from a fork
#   AIDLC_SOURCE=dir   install from a local checkout (no download)
#
# Everything runs inside main(), called on the last line, so a download that
# stops halfway runs nothing.

set -eu

usage() {
  cat <<'EOF'
Install aidlc into this git repo (run it in the repo's root; needs Docker).

  sh install.sh [--ai-harness NAME] [--source-control HOST]

  --ai-harness       claude, cursor, or claude,cursor     default: claude
  --source-control   github, gitlab, or ado (Azure DevOps)
                     default: read from your git remote

Examples:
  sh install.sh                                      Claude Code, host from your remote
  sh install.sh --ai-harness cursor                  Cursor
  sh install.sh --ai-harness claude,cursor           both
  sh install.sh --source-control ado                 Azure DevOps

To upgrade, download and run it again: it remembers your choices. More (issue
templates, another folder): .aidlc/docs/reference.md after installing.
EOF
}

main() {
  repo=${AIDLC_REPO:-sajonaro/simple-aidlc}
  ref=${AIDLC_REF:-main}

  say() { printf 'aidlc: %s\n' "$*" >&2; }
  die() { say "$*"; exit 1; }

  for a in "$@"; do
    case "$a" in -h|--help) usage; exit 0 ;; esac
  done

  if [ -z "${AIDLC_NATIVE:-}" ]; then
    command -v docker >/dev/null 2>&1 || die "Docker is required: https://docs.docker.com/get-docker/"
    docker info >/dev/null 2>&1 || die "Docker is installed but not running (or you lack permission to use it)"
  fi

  target=.
  case "${1:-}" in -*|"") ;; *) target=$1; shift ;; esac
  [ -d "$target" ] || die "'$target' is not a directory"
  [ -e "$target/.git" ] || say "warning: '$target' is not the root of a git repo; installing anyway"

  if [ -n "${AIDLC_SOURCE:-}" ]; then
    src=$AIDLC_SOURCE
  else
    tmp=$(mktemp -d 2>/dev/null || mktemp -d -t aidlc)
    trap 'rm -rf "$tmp"' EXIT INT TERM
    src=$tmp/aidlc
    mkdir -p "$src"
    say "downloading $repo@$ref"
    fetch "$repo" "$ref" | tar -xzf - -C "$src" --strip-components=1 \
      || die "download failed. Private repo? Set GH_TOKEN. Wrong ref? Check AIDLC_REF=$ref"
  fi
  [ -f "$src/bin/aidlc" ] || die "no bin/aidlc in $src"

  # </dev/null: when this script is piped into sh, stdin is the script itself.
  # install prints the next step itself.
  sh "$src/bin/aidlc" install "$target" "$@" </dev/null

  # A copy downloaded into the repo goes; aidlc's own checkout (with bin/aidlc) keeps it.
  if [ "$(basename "$0")" = install.sh ] && [ -f "$0" ] && [ ! -f "$(dirname "$0")/bin/aidlc" ]; then
    rm -f "$0"
  fi
}

fetch() {
  if [ -n "${GH_TOKEN:-${GITHUB_TOKEN:-}}" ]; then
    url="https://api.github.com/repos/$1/tarball/$2"
    auth="Authorization: Bearer ${GH_TOKEN:-${GITHUB_TOKEN:-}}"
  else
    url="https://codeload.github.com/$1/tar.gz/$2"
    auth=""
  fi
  if command -v curl >/dev/null 2>&1; then
    if [ -n "$auth" ]; then curl -fsSL -H "$auth" "$url"; else curl -fsSL "$url"; fi
  elif command -v wget >/dev/null 2>&1; then
    if [ -n "$auth" ]; then wget -qO- --header="$auth" "$url"; else wget -qO- "$url"; fi
  else
    echo "aidlc: curl or wget is required" >&2
    return 1
  fi
}

main "$@"
