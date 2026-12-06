#!/usr/bin/env bash
# Builds Forestry Bees: its art and data, its tests against the pinned SDK, and the package
# (mod/target/horizon-mod/forestry.hmod, copied to release/).
set -uo pipefail
. "$HOME/.cargo/env"
P="$HOME/horizon-dev/forestry-bees"
T="${HORIZON_MOD_TOOL:-$HOME/horizon-dev/chm-target/release/cargo-horizon-mod}"
V=$(grep -m1 '^version' "$P/mod/horizon-mod.toml" | cut -d'"' -f2)
cd /tmp
echo "== content"
python3 -I "$P/gen_content.py" || exit 1
echo "== tests"
cd "$P/mod"
CARGO_TARGET_DIR="$HOME/horizon-dev/fo-sdk-target" cargo test --lib -j 4 2>&1 \
  | grep -E '^error|^warning|^ +--> src|^test |test result|could not compile|panicked' -A7 | cut -c1-220 | tail -150
rc=${PIPESTATUS[0]}
[ "$rc" = 0 ] || { echo "TESTS FAILED rc=$rc"; exit 1; }
echo "== check"
"$T" horizon-mod check 2>&1 | tail -8
echo "== build"
"$T" horizon-mod build 2>&1 | tail -6
mkdir -p "$P/release"
cp target/horizon-mod/forestry.hmod "$P/release/forestry-$V.hmod" && ls -l "$P/release"
