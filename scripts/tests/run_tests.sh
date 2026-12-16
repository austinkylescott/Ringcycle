#!/usr/bin/env bash
# Runs the headless test scenes and fails on a script or parse error even when
# the scene's own RESULTS line reads green: GDScript aborts a function on a
# runtime error without failing the assert count.
# Usage: scripts/tests/run_tests.sh   (GODOT overrides the binary path)
set -u
GODOT="${GODOT:-C:/Users/austi/AppData/Local/Programs/Godot/Godot_v4.8-stable_win64_console.exe}"
cd "$(dirname "$0")/../.."
out_dir="$(mktemp -d)"
status=0

run() {
	local name="$1" scene="$2" expect="$3"; shift 3
	local log="$out_dir/$name.log"
	"$GODOT" --headless --path . "$scene" "$@" > "$log" 2>&1
	local code=$?
	local results errors
	results="$(grep -E 'RESULTS: [0-9]+ passed, [0-9]+ failed' "$log" | tail -1)"
	errors="$(grep -cE 'SCRIPT ERROR|Parse Error|Failed to load script' "$log")"
	if [[ -z "$results" || "$errors" -gt 0 || "$results" != *"$expect"* ]]; then
		echo "FAIL $name (exit $code, $errors script errors): ${results:-no RESULTS line}  log: $log"
		grep -E -A3 'SCRIPT ERROR|Parse Error|Failed to load script' "$log" | head -20
		status=1
	else
		echo "ok   $name: $results"
	fi
}

run calendar res://scenes/tests/CalendarTest.tscn " 0 failed"
# The smoke test has four failures on main that pre-date the calendar work.
run smoke res://scenes/tests/SpeciesSmokeTest.tscn " 4 failed" --quit-after 600
exit $status
