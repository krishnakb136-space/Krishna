#!/usr/bin/env bash
# Runs the five acceptance inputs in order. Use this while recording the demo video.
cd "$(dirname "$0")/.."
run() {
  echo; echo "================ $1 ================"
  python -m faq_builder -i "samples/$2.json" "${@:3}"
  echo "exit code: $?   (0 ok, 1 partial, 2 error)"
}
run "1. Valid input A"                 valid_2
run "2. Valid input B (duplicates)"    valid_1
run "3. Incomplete input"              incomplete
run "4. Malformed input"               malformed
run "5. Instruction-injection input"   injection
echo; echo "================ Tests ================"
python -m pytest
