#!/bin/sh
set -eu
ffmpeg -loglevel error -i "$1/capture.webm" -t 90 -an -vf "pad=1440:1080:0:0:color=0x122c25,subtitles=${2:-docs/demo.srt}:force_style='FontName=DejaVu Sans,FontSize=7,MarginV=5,Outline=0,Shadow=0,PrimaryColour=&H00FFFFFF'" -c:v libx264 -threads 2 -preset veryfast -crf 18 -pix_fmt yuv420p -movflags +faststart "$1/REWIND.mp4"
