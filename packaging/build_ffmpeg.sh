#!/usr/bin/env bash
# Native standalone LGPL FFmpeg; no external codec libraries or runtime installer.
set -euo pipefail
cd "$(dirname "$0")/.."
version=7.1.3
sha=f0bf043299db9e3caacb435a712fc541fbb07df613c4b893e8b77e67baf3adbe
stage="$PWD/build/vendor/ffmpeg"
mkdir -p "$stage"
archive="$stage/ffmpeg-$version.tar.xz"
curl -fL --retry 3 "https://ffmpeg.org/releases/ffmpeg-$version.tar.xz" -o "$archive"
if command -v sha256sum >/dev/null; then
  echo "$sha  $archive" | sha256sum -c -
else
  echo "$sha  $archive" | shasum -a 256 -c -
fi
tar -xf "$archive" -C "$stage"
cd "$stage/ffmpeg-$version"
opts=(--disable-autodetect --disable-asm --disable-doc --disable-debug
      --disable-ffplay --disable-ffprobe --disable-network --disable-shared --enable-static
      --disable-everything --enable-ffmpeg --enable-avcodec --enable-avformat
      --enable-avfilter --enable-swresample --enable-swscale
      --enable-protocol=file,pipe
      --enable-demuxer=mov,flac,aac,mp3,mpegts,matroska,ogg,wav
      --enable-muxer=mp4,ipod,mov,flac,adts,mp3,wav,null,s16le
      --enable-decoder=eac3,ac3,flac,alac,aac,mp3,pcm_s16le,pcm_s24le,pcm_s32le,pcm_f32le
      --enable-encoder=flac,alac,aac,pcm_s16le,pcm_s24le,pcm_s32le
      --enable-parser=ac3,aac,flac,mpegaudio,h264,hevc
      --enable-bsf=aac_adtstoasc,extract_extradata,h264_mp4toannexb,hevc_mp4toannexb
      --enable-filter=aresample,aformat,anull,format,null)
case "$(uname -s)" in
  Darwin) opts+=(--cc=clang); jobs=$(sysctl -n hw.ncpu); binary=ffmpeg ;;
  MINGW*|MSYS*) opts+=(--target-os=mingw32 --arch=x86_64 --cc=gcc --extra-ldflags=-static); jobs=$(nproc); binary=ffmpeg.exe ;;
  *) echo 'Build FFmpeg on native macOS or MSYS2/MinGW64.' >&2; exit 1 ;;
esac
printf '%s\n' "${opts[@]}" > "$stage/configure-options.txt"
./configure "${opts[@]}"
make -j"$jobs" "$binary"
cp "$binary" "$stage/$binary"
cp COPYING.LGPLv2.1 "$stage/LICENSE-FFmpeg.txt"
cp ffbuild/config.log "$stage/config.log"
"$stage/$binary" -version > "$stage/version.txt"
"$stage/$binary" -L > "$stage/license.txt" 2>&1
