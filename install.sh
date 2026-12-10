#!/bin/sh
# Install or upgrade aidlc in the current git repo. Needs Docker, and curl or wget.
#
#   curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/install.sh | sh
#
# Options go after `sh -s --`:
#   ... | sh -s -- [path] [--github|--gitlab|--azure] [--claude] [--cursor]
#                  [--templates|--no-templates] [--force]
#   e.g. ... | sh -s -- --cursor --templates
# Default: everything in .aidlc/, the workflows in .claude/ for Claude Code, no
# host templates. An upgrade without options keeps the last choice.
#
# Environment:
#   AIDLC_REF=v0.10.0   install a tag or branch (default: main)
#   GH_TOKEN=...       needed while the aidlc repo is private
#   AIDLC_REPO=o/r     install from a fork
#   AIDLC_SOURCE=dir   install from a local checkout (no download)
#
# Everything runs inside main(), called on the last line, so a download that
# stops halfway runs nothing.

set -eu

main() {
  repo=${AIDLC_REPO:-sajonaro/simple-aidlc}
  ref=${AIDLC_REF:-main}

  say() { printf 'aidlc: %s\n' "$*" >&2; }
  die() { say "$*"; exit 1; }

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
