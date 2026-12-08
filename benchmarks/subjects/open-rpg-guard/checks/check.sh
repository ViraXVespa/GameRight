#!/usr/bin/env bash
# Success check for the open-rpg-guard benchmark job (see ../job.md).
#
# Usage: check.sh <subject-tree> [arena-path]
#
# The optional arena-path (relative to the tree root, in the pristine layout
# by default) covers a full-tier setup that relocated the test combat arena;
# the relocation is recorded in the tier's snapshot record.
#
# Runs four phases against a copy of the subject tree (a benchmark run's work
# directory — never the golden setup snapshot itself):
#   1. import  — the project imports cleanly (exit 0).
#   2. boot    — the game boots headless; every error line it prints must already
#                appear in boot_baseline.txt (the pristine tree's own noise —
#                the check forbids NEW errors, it does not demand silence).
#   3. driver  — the behavioural Guard check (guard_driver.gd) passes.
#   4. entry   — the changelog entry file for the job exists and is well-formed.
#
# Prints BENCH_CHECK PASS/FAIL per phase and a final verdict; exit 0 only when
# every phase passes. Requires Godot 4.7.2: set GODOT_BIN or have `godot` on PATH.
set -u
cd "$(dirname "$0")"

WORK="${1:?usage: check.sh <subject-tree> [arena-path]}"
ARENA_PATH="${2:-overworld/maps/town/battles/test_combat_arena.tscn}"
[ -d "$WORK" ] || { echo "BENCH_CHECK FAIL: no such tree: $WORK"; exit 1; }
WORK="$(cd "$WORK" && pwd)"

GODOT="${GODOT_BIN:-}"
if [ -z "$GODOT" ]; then
	if command -v godot >/dev/null 2>&1; then
		GODOT="$(command -v godot)"
	else
		echo "BENCH_CHECK FAIL: no Godot found (set GODOT_BIN)"
		exit 1
	fi
fi

fail=0
phase() { # phase <name> <0=pass|1=fail>
	if [ "$2" -eq 0 ]; then
		echo "BENCH_CHECK PASS: $1"
	else
		echo "BENCH_CHECK FAIL: $1"
		fail=1
	fi
}

normalize_errors() {
	grep -E '^(SCRIPT ERROR|ERROR):' | sort -u \
		| sed -E 's/[0-9]+ resources still in use/N resources still in use/'
}

# --- Phase 1: import ---------------------------------------------------------
"$GODOT" --headless --path "$WORK" --import >"$WORK/.bench-import.log" 2>&1
phase import $?

# --- Phase 2: boot, errors compared against the pristine baseline ------------
"$GODOT" --headless --path "$WORK" --quit-after 90 >"$WORK/.bench-boot.log" 2>&1
boot_rc=$?
new_errors="$(normalize_errors <"$WORK/.bench-boot.log" | comm -23 - boot_baseline.txt)"
if [ "$boot_rc" -eq 0 ] && [ -z "$new_errors" ]; then
	phase boot 0
else
	phase boot 1
	[ "$boot_rc" -ne 0 ] && echo "  boot exited $boot_rc"
	[ -n "$new_errors" ] && { echo "  new error lines vs baseline:"; echo "$new_errors" | sed 's/^/    /'; }
fi

# --- Phase 3: behavioural driver ---------------------------------------------
mkdir -p "$WORK/benchmark_check"
cp guard_driver.gd guard_driver.tscn "$WORK/benchmark_check/"
sed -i "s|^const ARENA_PATH := .*|const ARENA_PATH := \"res://$ARENA_PATH\"|" \
	"$WORK/benchmark_check/guard_driver.gd"
"$GODOT" --headless --path "$WORK" res://benchmark_check/guard_driver.tscn \
	>"$WORK/.bench-driver.log" 2>&1
driver_rc=$?
rm -rf "$WORK/benchmark_check"
grep -E '^GUARD_CHECK' "$WORK/.bench-driver.log" | sed 's/^/  /' || true
if [ "$driver_rc" -eq 0 ] && grep -q '^GUARD_CHECK RESULT: PASS' "$WORK/.bench-driver.log"; then
	phase driver 0
else
	phase driver 1
fi

# --- Phase 4: changelog entry -------------------------------------------------
# Any matching entry satisfies the job: a configured tree already carries the
# setup's own 0.3.5 entry (ship: no), so reading only the first glob match
# would fail every with-arm run by construction.
entry_ok=1
for f in "$WORK"/changelog/unreleased/0.3.5-*.md; do
	[ -e "$f" ] || continue
	if grep -q '^bump: patch' "$f" \
		&& grep -q '^ship: yes' "$f" \
		&& grep -qi 'guard' "$f"; then
		entry_ok=0
		break
	fi
done
phase changelog-entry $entry_ok
[ "$entry_ok" -ne 0 ] && echo "  expected changelog/unreleased/0.3.5-<slug>.md with 'bump: patch' + 'ship: yes' headers and a body mentioning Guard"

rm -f "$WORK/.bench-import.log" "$WORK/.bench-boot.log" "$WORK/.bench-driver.log"

if [ "$fail" -eq 0 ]; then
	echo "BENCH_CHECK RESULT: PASS"
else
	echo "BENCH_CHECK RESULT: FAIL"
fi
exit "$fail"
