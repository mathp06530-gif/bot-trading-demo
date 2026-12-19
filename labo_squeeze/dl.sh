u=$1; f=/home/user/data/raw/$u; [ -s "$f" ] && exit 0; mkdir -p $(dirname $f); curl -sf --retry 3 -o "$f" "https://data.binance.vision/data/$u" || rm -f "$f"
