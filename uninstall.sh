#!/bin/sh
# Remove aidlc from the current git repo. Runs the copy installed in .aidlc/, so
# nothing else is downloaded.
#
#   curl -fsSL https://raw.githubusercontent.com/sajonaro/simple-aidlc/main/uninstall.sh | sh
#   ... | sh -s -- [path]
#
# Removed: .aidlc/, docs/aidlc/, the aidlc skills and commands, the aidlc block in
# AGENTS.md and the aidlc MCP server entries. knowledge/, inbox/ and the issue/PR
# templates go only if unchanged since install. The board on your host is not touched.

set -eu

main() {
  say() { printf 'aidlc: %s\n' "$*" >&2; }
  die() { say "$*"; exit 1; }

  target=${1:-.}
  [ -d "$target" ] || die "'$target' is not a directory"
  launcher=$target/.aidlc/bin/aidlc
  [ -f "$launcher" ] || die "no aidlc in '$target' (no .aidlc/bin/aidlc)"

  # </dev/null: when this script is piped into sh, stdin is the script itself.
  sh "$launcher" uninstall "$target" </dev/null
}

main "$@"
