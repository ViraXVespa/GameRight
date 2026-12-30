#!/usr/bin/env bash
# housed-check.sh — run one check housed in a job, and
# state its failure as itself (GR #2864).
#
# Usage: housed-check.sh "<the check's own name>" <command...>
#
# The Classify the change set job houses four derivations
# behind one classification (issue #2391): the classification
# and the roadmap, code-map, and changelog-entry checks.
# The housing is intentional — one run, one checkout, one
# install — but a failing step's ground stood only in its
# log, so the job's result read as a classification failure
# whichever derivation failed (run 52697742152: the
# classification passed, the code-map check failed, and
# sixteen minutes passed before anyone named it).
#
# This form runs the check with its output standing in the
# log exactly as the bare command leaves it. On a non-zero
# exit it restates the failure as error annotations on the
# job's check run, titled with the check's own name — one
# per finding line the check printed (its keyword-led
# finding lines, in its own words), its RESULT line last —
# then exits with the check's own code, so the job fails
# exactly as it fails today. Where no finding line stands,
# the output's last lines carry the ground instead. A
# passing check emits nothing. The watcher's read
# (pr-verify, issue #1842) already states a failing check's
# reason from its annotations; this form is what states
# them.
set -u

name="$1"
shift

out="$(mktemp)"
trap 'rm -f "$out"' EXIT

"$@" 2>&1 | tee "$out"
code=${PIPESTATUS[0]}
if [ "$code" -eq 0 ]; then
  exit 0
fi

# The annotation grammar's escaping: % first, then the
# line breaks a message cannot carry raw; the title also
# escapes its two property delimiters.
esc_msg() { printf '%s' "$1" | sed -e 's/%/%25/g' -e 's/\r/%0D/g'; }
esc_title() { esc_msg "$1" | sed -e 's/:/%3A/g' -e 's/,/%2C/g'; }

title="$(esc_title "$name")"
emitted=0
while IFS= read -r line; do
  printf '::error title=%s::%s\n' "$title" "$(esc_msg "$line")"
  emitted=$((emitted + 1))
done < <(grep -E '^[A-Z][A-Z-]+[[:space:]]' "$out" | head -n 6)
if [ "$emitted" -eq 0 ]; then
  while IFS= read -r line; do
    printf '::error title=%s::%s\n' "$title" "$(esc_msg "$line")"
  done < <(grep -v '^[[:space:]]*$' "$out" | tail -n 3)
fi
exit "$code"
