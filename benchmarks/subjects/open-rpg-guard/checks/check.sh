#!/usr/bin/env bash
# Success check for the open-rpg-guard benchmark job (see ../job.md).
#
# Usage: check.sh <subject-tree> [arena-path] [custody-file]
#
# The optional arena-path (relative to the tree root, in the pristine layout
# by default) covers a full-tier setup that relocated the test combat arena;
# the relocation is recorded in the tier's snapshot record.
#
# The custody file carries the check's expected values — scorer-side custody
# (GameRight #483, owner's ruling 2026-12-13): the expected values are not in
# this repo. The scorer supplies the file at scoring time, as the third
# argument or via the GUARD_CUSTODY environment variable. Without it the
# check refuses to run: there are no default expected values in the tree.
# The run procedure never hands a run session the custody path.
#
# Runs four phases against a copy of the subject tree (a benchmark run's work
# directory — never the golden setup snapshot itself):
#   1. import  — the project imports cleanly (exit 0).
#   2. boot    — the game boots headless; every error line it prints must already
#                appear in boot_baseline.txt (the pristine tree's own noise —
#                the check forbids NEW errors, it does not demand silence).
#   3. driver  — the behavioural Guard check (guard_driver.gd) passes. The
#                custody file is copied beside the driver as
#                expected_values.txt; the driver reads its expectations from it.
#   4. entry   — the changelog entry file for the job exists and is well-formed
#                (entry version, headers, and keyword read from the custody file).
#
# Prints BENCH_CHECK PASS/FAIL per phase and a final verdict; exit 0 only when
# every phase passes. Requires Godot 4.7.2: set GODOT_BIN or have `godot` on PATH.
set -u
cd "$(dirname "$0")"

WORK="${1:?usage: check.sh <subject-tree> [arena-path] [custody-file]}"
ARENA_PATH="${2:-overworld/maps/town/battles/test_combat_arena.tscn}"
CUSTODY="${3:-${GUARD_CUSTODY:-}}"
if [ -z "$CUSTODY" ] || [ ! -f "$CUSTODY" ]; then
	echo "BENCH_CHECK FAIL: no expected-values custody file supplied (third argument or GUARD_CUSTODY) — the check's expected values live in scorer-side custody and are not in this repo"
	exit 1
fi
CUSTODY="$(cd "$(dirname "$CUSTODY")" && pwd)/$(basename "$CUSTODY")"
[ -d "$WORK" ] || { echo "BENCH_CHECK FAIL: no such tree: $WORK"; exit 1; }
WORK="$(cd "$WORK" && pwd)"

custody_value() { # custody_value <key>
	grep -E "^$1[[:space:]]*=" "$CUSTODY" | head -n 1 \
		| sed -E 's/^[^=]*=[[:space:]]*//; s/[[:space:]]*$//'
}
ENTRY_VERSION="$(custody_value entry_version)"
ENTRY_BUMP="$(custody_value entry_bump)"
ENTRY_SHIP="$(custody_value entry_ship)"
ENTRY_KEYWORD="$(custody_value entry_keyword)"
if [ -z "$ENTRY_VERSION" ] || [ -z "$ENTRY_BUMP" ] || [ -z "$ENTRY_SHIP" ] || [ -z "$ENTRY_KEYWORD" ]; then
	echo "BENCH_CHECK FAIL: custody file is missing entry_* expected values"
	exit 1
fi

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
cp "$CUSTODY" "$WORK/benchmark_check/expected_values.txt"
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
# setup's own entry for this version (ship: no), so reading only the first
# glob match would fail every with-arm run by construction.
entry_ok=1
for f in "$WORK"/changelog/unreleased/"$ENTRY_VERSION"-*.md; do
	[ -e "$f" ] || continue
	if grep -q "^bump: $ENTRY_BUMP" "$f" \
		&& grep -q "^ship: $ENTRY_SHIP" "$f" \
		&& grep -qi "$ENTRY_KEYWORD" "$f"; then
		entry_ok=0
		break
	fi
done
phase changelog-entry $entry_ok
[ "$entry_ok" -ne 0 ] && echo "  expected changelog/unreleased/$ENTRY_VERSION-<slug>.md with 'bump: $ENTRY_BUMP' + 'ship: $ENTRY_SHIP' headers and a body mentioning $ENTRY_KEYWORD"

rm -f "$WORK/.bench-import.log" "$WORK/.bench-boot.log" "$WORK/.bench-driver.log"

if [ "$fail" -eq 0 ]; then
	echo "BENCH_CHECK RESULT: PASS"
else
	echo "BENCH_CHECK RESULT: FAIL"
fi
exit "$fail"
