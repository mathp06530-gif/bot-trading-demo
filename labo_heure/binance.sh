#!/usr/bin/env bash
# Télécharge les bougies 5 min et les financements des perpétuels USDT (données publiques Binance, gratuites).
set -u
D="${1:-donnees_binance}"; mkdir -p "$D"
liste=()
for s in BTCUSDT ETHUSDT SOLUSDT XRPUSDT DOGEUSDT; do
  for y in 2020 2021 2022 2023 2024 2025 2026; do
    for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
      [ "$y$m" \> "202611" ] && continue
      liste+=("futures/um/monthly/klines/$s/5m/$s-5m-$y-$m.zip")
      liste+=("futures/um/monthly/fundingRate/$s/$s-fundingRate-$y-$m.zip")
    done
  done
done
printf '%s\n' "${liste[@]}" | xargs -P 12 -I{} sh -c 'f="'"$D"'/$(basename {})"; [ -s "$f" ] || curl -sf --retry 3 -o "$f" "https://data.binance.vision/data/{}" || rm -f "$f"'
ls "$D" | wc -l
