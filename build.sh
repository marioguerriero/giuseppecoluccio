#!/usr/bin/env bash
# Build / serve helper. Requires python3 and ffmpeg (libwebp).
set -euo pipefail
cd "$(dirname "$0")"

case "${1:-build}" in
	build)
		python3 tools/build_images.py
		python3 tools/build.py
		;;
	serve)
		"$0" build
		exec python3 -m http.server "${2:-8090}" --directory dist
		;;
	clean)
		rm -rf dist
		;;
	*)
		echo "usage: $0 [build|serve [port]|clean]" >&2
		exit 1
		;;
esac
