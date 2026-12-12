#!/bin/zsh
# Build card/hero covers for every post into static/img/covers/.
#   - 960x600 (16:10) stills: .png for generated art, .jpg for raster sources
#   - short silent looping .mp4 for animated posts (plays on hover / in the hero)
# Every cover sits on a white background.
# Requires ffmpeg and Google Chrome (for rasterizing the generated SVGs).
# Usage: _tools/covers/build.sh   (run from repo root)
set -e
cd "$(dirname "$0")/../.."
OUT=static/img/covers
TMP=$(mktemp -d)
mkdir -p $OUT
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CW=960; CH=600

# fit: scale into the box (with margin), composite on a background colour (handles transparency)
fit()   { echo "color=${2}:s=${CW}x${CH}[bg];[0:v]scale=$(( CW - $1 )):$(( CH - $1 )):force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1"; }
# fill: scale to cover the box and center-crop
fill()  { echo "color=white:s=${CW}x${CH}[bg];[0:v]scale=$CW:$CH:force_original_aspect_ratio=increase,crop=$CW:$CH[fg];[bg][fg]overlay=shortest=1,setsar=1"; }

# panel: crop the top chart (900x420 at 40,140) of a stacked matplotlib figure, centered on white
panel() { echo "color=white:s=${CW}x${CH}[bg];[0:v]crop=900:420:40:140[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1"; }
# invert: dark-background source -> light, keeping hues (white background)
#   optional $1: a crop applied first, e.g. "crop=iw/2:ih/2:0:0,"
invert() { echo "color=white:s=${CW}x${CH}[bg];[0:v]${1}negate,hue=h=180,scale=$CW:$CH:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1"; }
# keyblack: cover-crop, then turn the black background white
keyblack() { echo "color=white:s=${CW}x${CH}[bg];[0:v]scale=$CW:$CH:force_original_aspect_ratio=increase,crop=$CW:$CH,format=rgba,colorkey=0x000000:0.25:0.15[fg];[bg][fg]overlay=shortest=1,setsar=1"; }

still() { # name src filter [seek]
  ffmpeg -loglevel error -y -ss ${4:-0} -i "$2" -filter_complex "$3" -frames:v 1 -update 1 -q:v 3 "$OUT/$1.jpg"
  echo "  $OUT/$1.jpg"
}
video() { # name src filter seek duration
  ffmpeg -loglevel error -y -ss $4 -t $5 -i "$2" -filter_complex "$3,fps=24,format=yuv420p" \
    -c:v libx264 -preset slow -crf 30 -an -movflags +faststart "$OUT/$1.mp4"
  echo "  $OUT/$1.mp4"
}

echo "Generated art:"
python3 _tools/covers/generate_svgs.py "$TMP" >/dev/null
for svg in $TMP/*.svg; do
  name=$(basename "$svg" .svg)
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1200,750 \
    --screenshot="$TMP/$name.png" "file://$svg" >/dev/null 2>&1
  ffmpeg -loglevel error -y -i "$TMP/$name.png" -vf "scale=$CW:$CH" "$OUT/$name.png"
  echo "  $OUT/$name.png"
done

echo "From post images:"
I=static/img
still binary-indexed-tree     $I/BIT.png                     "$(fit 120 white)"
still hamil-path-over-cities  $I/cities-tsp.png              "$(fit 80 white)"
still rooks-on-chess-board    $I/chess-rooks.png             "$(fill)"
still minimum-pawn-captures   $I/chess-pawn-1.png            "$(fill)"
still tetration_fractal       $I/tetfrac/tet4.png            "$(keyblack)"
still combination_parity      $I/flip-tri.png                "$(fill)"
still dft                     $I/dft/s3b.png                 "$(fit 40 white)"
still dec20a                  $I/dec20a/lca_tree.png         "$(fit 60 white)"
# sierpinski still and video: _tools/covers/sierpinski_anim.py (needs numpy, Pillow)
still auction_pacing          $I/optalloc/auction_pacing.png "$(fit 60 white)"
still kqueue_server           $I/tcp_server.gif              "$(invert 'crop=iw*0.5:iw*0.3125:0:0,')" 30
still adsopt                  $I/adsopt1/opt_anim.gif        "$(panel)" 1.5

echo "Animated:"
# fourier_vis: still and video come from _tools/fourier/hello.py (needs numpy + Pillow)
# persistent_state video: _tools/covers/checkboxes_anim.py (needs Pillow)
# twosat still and video: _tools/covers/twosat_anim.py (needs Pillow)
video physics_sim   $I/physics_sim/spring_pendulum.gif "$(fit 0 white)" 0 10
video kqueue_server $I/tcp_server.gif                  "$(invert 'crop=iw*0.5:iw*0.3125:0:0,')" 14 14
video adsopt        $I/adsopt1/opt_anim.gif            "$(panel)" 0 5

rm -rf "$TMP"
