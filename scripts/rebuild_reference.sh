#!/usr/bin/env bash
# Build only committed research inputs, without the host checkout or its credentials.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
engine=${CONTAINER_ENGINE:-docker}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git archive HEAD scripts registry templates studies | (umask 022 && tar -x -C "$tmp")
cd "$tmp"
curl -qfsSL --proto '=https' --retry 3 -o tectonic.tar.gz \
  https://github.com/tectonic-typesetting/tectonic/releases/download/tectonic%400.17.0/tectonic-0.17.0-x86_64-unknown-linux-gnu.tar.gz
echo "1a715688baf591e650c8aeb160ae934e181685eecbb38b317de30b269ac5d606  tectonic.tar.gz" | shasum -a 256 -c -
tar -xzf tectonic.tar.gz tectonic
chmod 755 tectonic
"$engine" build --platform linux/amd64 --iidfile image-id -f scripts/Containerfile.manuscripts .
"$engine" run --rm --platform linux/amd64 "$(cat image-id)"
