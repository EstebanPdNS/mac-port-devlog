#!/bin/bash
# Rebuilds the site and pushes blog/ to github.com/EstebanPdNS/mac-port-devlog (GitHub Pages, /docs).
# Uses the EstebanPdNS token from gh without switching gh's active account.
# Usage: blog/publish.sh ["commit message"]
set -euo pipefail
cd "$(dirname "$0")"
OWNER=EstebanPdNS
REPO=mac-port-devlog
python3 -I build.py
token=$(gh auth token --user "$OWNER")
helper="!f() { echo username=$OWNER; echo password=$token; }; f"
[[ -d .git ]] || { git init -q -b main; git remote add origin "https://github.com/$OWNER/$REPO.git"; }
git add -A
if git diff --cached --quiet; then echo "nothing to publish"; exit 0; fi
git -c user.name="$OWNER" -c user.email="$OWNER@users.noreply.github.com" commit -q -m "${1:-Update devlog}"
git -c credential.helper= -c credential.helper="$helper" push -q origin main
echo "published: https://$(echo "$OWNER" | tr 'A-Z' 'a-z').github.io/$REPO/"
