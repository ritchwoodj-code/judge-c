#!/usr/bin/env bash
# Runs the fake claude CLI with every argument intact, the empty `--tools` value included.
exec node "$(dirname "$0")/fake_claude.mjs" "$@"
