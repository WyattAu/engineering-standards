#!/usr/bin/env bash
# kit-tag-verify.sh: fetch the remote kit tag, diff the workflow file against
# local, exit nonzero on mismatch. Prevents the stale-tag failure class.
#
# Usage: kit-tag-verify.sh <forgejo-url> <repo-path> <tag-name> <workflow-file>
# Example:
#   kit-tag-verify.sh http://192.168.0.110:3000 wyatt_admin/engineering-standards kit-fj-v1 .forgejo/workflows/rust-kit.yml
set -euo pipefail

FORGEJO_URL="${1:?usage: kit-tag-verify.sh <forgejo-url> <repo-path> <tag> <workflow-file>}"
REPO_PATH="${2:?}"
TAG="${3:?}"
WORKFLOW_FILE="${4:?.forgejo/workflows/rust-kit.yml}"

TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

# Fetch the tag from the remote
git fetch --depth 1 "$FORGEJO_URL/$REPO_PATH.git" "refs/tags/$TAG:refs/tags/$TAG-verify" 2>/dev/null || {
  echo "FAIL: could not fetch tag $TAG from $FORGEJO_URL" >&2
  exit 1
}

# Extract the workflow file from the tag
REMOTE_FILE=$(git show "$TAG-verify:$WORKFLOW_FILE" 2>/dev/null) || {
  echo "FAIL: workflow file $WORKFLOW_FILE not found in tag $TAG" >&2
  exit 1
}

# Compare against local
LOCAL_FILE=$(cat "$WORKFLOW_FILE" 2>/dev/null) || {
  echo "FAIL: local workflow file $WORKFLOW_FILE not found" >&2
  exit 1
}

if [ "$REMOTE_FILE" = "$LOCAL_FILE" ]; then
  echo "OK: tag $TAG workflow matches local"
  git tag -d "$TAG-verify" 2>/dev/null
  exit 0
fi

echo "FAIL: tag $TAG workflow differs from local" >&2
echo "remote:" >&2
echo "$REMOTE_FILE" | head -5 >&2
echo "local:" >&2
echo "$LOCAL_FILE" | head -5 >&2
git tag -d "$TAG-verify" 2>/dev/null
exit 1
