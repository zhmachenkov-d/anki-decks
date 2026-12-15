#!/usr/bin/env bash
# Full rebuild of data/pack/deck.apkg from pinned sources.
# Cleans output dirs; optionally clears pin caches (requires network).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

usage() {
  cat <<'USAGE' >&2
Usage: ./scripts/rebuild-apkg.sh [--clean-cache]

  Removes data/{spine,enrich,notes,pack,qa}, then runs:
    uv run anki-decks build --offline
    uv run anki-decks qa report

  --clean-cache  Also remove data/cache/{spine,enrichment} and run
                 build without --offline (pins re-downloaded).
USAGE
}

CLEAN_CACHE=0
for arg in "$@"; do
  case "${arg}" in
    --clean-cache)
      CLEAN_CACHE=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown argument: ${arg}" >&2
      usage
      exit 1
      ;;
  esac
done

if [[ ! -f NOTICE ]]; then
  echo "error: missing NOTICE file: NOTICE" >&2
  exit 1
fi

echo "==> Removing output dirs"
rm -rf data/spine data/enrich data/notes data/pack data/qa

if [[ "${CLEAN_CACHE}" -eq 1 ]]; then
  echo "==> Removing pin caches"
  rm -rf data/cache/spine data/cache/enrichment
  echo "==> Building (online allowed)"
  uv run anki-decks build
else
  echo "==> Building offline"
  uv run anki-decks build --offline
fi

echo "==> QA report"
uv run anki-decks qa report

echo "==> Done"
echo "    apkg:     data/pack/deck.apkg"
echo "    coverage: data/qa/coverage.json"
