#!/usr/bin/env bash
# Download a Google Drive file shared as "anyone with the link".  tools/fetch_drive.sh <file_id_or_url> <out_path>
set -euo pipefail
ID=$(echo "$1" | sed -E 's#.*/d/([^/]+).*#\1#; s#.*id=([^&]+).*#\1#')
curl -sSL -o "$2" "https://drive.usercontent.google.com/download?id=$ID&export=download&confirm=t"
file "$2"
