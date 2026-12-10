#!/bin/sh
# Remove aidlc from the current git repo. Needs Docker, and curl or wget.
#
#   curl -fsSLO https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/uninstall.sh
#   sh uninstall.sh [path]
#
# Downloaded into a repo like above, this file deletes itself when done.
#
# Removed: .aidlc/ and aidlc's files in .claude/ and .cursor/ (and, for installs
# before 0.8, at the repo root). The team's files (docs/knowledge/, docs/inbox/,
# the issue/PR templates) go only if unchanged. The board on your host is not touched.
#
# It downloads the current aidlc, like install.sh (same AIDLC_REF, AIDLC_REPO,
# AIDLC_SOURCE, GH_TOKEN), so it works whatever version the repo has.
# Everything runs inside main(), called on the last line.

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

  target=${1:-.}
  [ -d "$target" ] || die "'$target' is not a directory"
  [ -d "$target/.aidlc" ] || die "no aidlc in '$target' (no .aidlc/ folder)"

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
  sh "$src/bin/aidlc" uninstall "$target" </dev/null

  # A copy downloaded into the repo goes; aidlc's own checkout (with bin/aidlc) keeps it.
  if [ "$(basename "$0")" = uninstall.sh ] && [ -f "$0" ] && [ ! -f "$(dirname "$0")/bin/aidlc" ]; then
    rm -f "$0"
  fi
}

# Same as in install.sh.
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
