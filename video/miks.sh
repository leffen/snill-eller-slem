#!/usr/bin/env bash
# Legger bakgrunnsmusikk under talen: ./miks.sh [musikkfil]
# Musikken går i løkke, ligger lavt (MUSIKK_DB, standard -24 dB), dukkes automatisk
# når fortelleren snakker (sidechain), og tones inn og ut.
set -euo pipefail
cd "$(dirname "$0")"
MUSIKK=${1:-musikk.mp3}
DB=${MUSIKK_DB:--24}
LENGDE=$(ffprobe -v error -show_entries format=duration -of csv=p=0 bilde.mp4)
UT=$(python3 -c "print(max(0, $LENGDE - 4))")
ffmpeg -y -v error -i lyd/tale.wav -stream_loop -1 -i "$MUSIKK" -filter_complex "
  [0:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[tale][styr];
  [1:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:$LENGDE,volume=${DB}dB,afade=t=in:d=2,afade=t=out:st=$UT:d=4[mus];
  [mus][styr]sidechaincompress=threshold=0.02:ratio=6:attack=80:release=600[dukket];
  [tale][dukket]amix=inputs=2:duration=first:normalize=0[ut]" -map "[ut]" -c:a pcm_s16le lyd/miks.wav
ffmpeg -y -v error -i bilde.mp4 -i lyd/miks.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart snill-eller-slem-demo-musikk.mp4
ffprobe -v error -show_entries format=duration,size -of default=nw=1 snill-eller-slem-demo-musikk.mp4
