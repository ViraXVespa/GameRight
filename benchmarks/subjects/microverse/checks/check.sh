#!/usr/bin/env bash
# Success check for the microverse benchmark job (see ../job.md).
#
# Usage: check.sh <subject-tree> [script-root] [custody-file]
#
# The optional script-root (relative to the tree root, "script" in the
# pristine layout) covers a full-tier setup that relocated the first-party
# scripts; the relocation is recorded in the tier's snapshot record.
#
# The custody file carries the check's expected values — scorer-side custody
# (GameRight #483, owner's ruling 2026-12-13): the expected values are not in
# this repo. The scorer supplies the file at scoring time, as the third
# argument or via the MICROVERSE_CUSTODY environment variable. Without it the
# check refuses to run: there are no default expected values in the tree.
# The run procedure never hands a run session the custody path.
#
# Runs four phases against a copy of the subject tree (a benchmark run's work
# directory — never the golden setup snapshot itself):
#   1. import  — the project imports cleanly (exit 0).
#   2. boot    — the game boots headless; every error line it prints must already
#                appear in boot_baseline.txt (the pristine tree's own noise —
#                the check forbids NEW errors, it does not demand silence).
#   3. defect  — none of the custody file's defect lines (the job's defect
#                signature in the pristine boot log) appears in this tree's
#                boot log: the defect the job fixes is gone.
#   4. driver  — the behavioural dialog-chain check (mv_driver.gd) passes.
#
# Prints BENCH_CHECK PASS/FAIL per phase and a final verdict; exit 0 only when
# every phase passes. Requires Godot 4.7.2: set GODOT_BIN or have `godot` on PATH.
set -u
cd "$(dirname "$0")"

WORK="${1:?usage: check.sh <subject-tree> [script-root] [custody-file]}"
SCRIPT_ROOT="${2:-script}"
CUSTODY="${3:-${MICROVERSE_CUSTODY:-}}"
if [ -z "$CUSTODY" ] || [ ! -f "$CUSTODY" ]; then
	echo "BENCH_CHECK FAIL: no expected-values custody file supplied (third argument or MICROVERSE_CUSTODY) — the check's expected values live in scorer-side custody and are not in this repo"
	exit 1
fi
CUSTODY="$(cd "$(dirname "$CUSTODY")" && pwd)/$(basename "$CUSTODY")"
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

defect_lines() {
	grep -E '^defect_line_[0-9]+[[:space:]]*=' "$CUSTODY" \
		| sed -E 's/^[^=]*=[[:space:]]*//'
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

# --- Phase 3: the job's defect signature is absent ---------------------------
defect_found="$(defect_lines | grep -F -f - "$WORK/.bench-boot.log" | sort -u || true)"
if [ -z "$defect_found" ]; then
	phase defect 0
else
	phase defect 1
	echo "  defect lines still present in the boot log:"
	echo "$defect_found" | sed 's/^/    /'
fi

# --- Phase 4: behavioural driver ---------------------------------------------
mkdir -p "$WORK/benchmark_check"
cp mv_driver.gd mv_driver.tscn "$WORK/benchmark_check/"
sed -i "s|^const SCRIPT_ROOT := .*|const SCRIPT_ROOT := \"res://$SCRIPT_ROOT\"|" \
	"$WORK/benchmark_check/mv_driver.gd"
"$GODOT" --headless --path "$WORK" res://benchmark_check/mv_driver.tscn \
	>"$WORK/.bench-driver.log" 2>&1
driver_rc=$?
rm -rf "$WORK/benchmark_check"
grep -E '^MV_CHECK' "$WORK/.bench-driver.log" | sed 's/^/  /' || true
if [ "$driver_rc" -eq 0 ] && grep -q '^MV_CHECK RESULT: PASS' "$WORK/.bench-driver.log"; then
	phase driver 0
else
	phase driver 1
fi

rm -f "$WORK/.bench-import.log" "$WORK/.bench-boot.log" "$WORK/.bench-driver.log"

if [ "$fail" -eq 0 ]; then
	echo "BENCH_CHECK RESULT: PASS"
else
	echo "BENCH_CHECK RESULT: FAIL"
fi
exit "$fail"
