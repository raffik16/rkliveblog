#!/usr/bin/env bash
# One picture of a whole video: a frame every few seconds, in a grid, each stamped with its time.
# usage: bash contact_sheet.sh <video.mp4> <out.png> [seconds between frames, default 5] [columns, default 8]
# Look at it after every render: a scene that never drew, text past the safe zone or a frozen stretch shows
# up at a glance. Needs ffmpeg and ffprobe.
set -euo pipefail
video=${1:?usage: contact_sheet.sh <video.mp4> <out.png> [every] [columns]}
out=${2:?usage: contact_sheet.sh <video.mp4> <out.png> [every] [columns]}
every=${3:-5}
cols=${4:-8}
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$video")
n=$(python3 -c "import math; print(max(1, math.ceil($dur / $every)))")
rows=$(( (n + cols - 1) / cols ))
ffmpeg -v error -y -i "$video" -vf "fps=1/$every,scale=216:384,drawtext=text='%{pts\:hms}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4,tile=${cols}x${rows}:padding=4:color=black" \
  -frames:v 1 "$out"
echo "$out: $n frames, one every $every s, $cols x $rows"
