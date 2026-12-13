#!/bin/bash
# Bougies 1 min gratuites HistData.com (prix bid, heure EST fixe = UTC-5).
# Usage : DOSSIER=donnees_histdata bash labo_forexinvest/telecharger.sh EURUSD 2024 [mois]
P=$1; Y=$2; M=$3; D=${DOSSIER:-donnees_histdata}; mkdir -p "$D"; cd "$D" || exit 1
lp=$(echo "$P" | tr A-Z a-z)
if [ -z "$M" ]; then url="https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/$lp/$Y"; dm=$Y; out=${P}_$Y.zip
else url="https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/$lp/$Y/$M"; dm=$Y$(printf %02d "$M"); out=${P}_$dm.zip; fi
[ -s "$out" ] && exit 0
tk=$(curl -s -c "cj_$P" -A "Mozilla/5.0" "$url" | grep -oE 'id="tk" value="[^"]+"' | head -1 | cut -d'"' -f4)
curl -s -b "cj_$P" -A "Mozilla/5.0" -e "$url" --form-string "tk=$tk" --form-string "date=$Y" --form-string "datemonth=$dm" \
  --form-string platform=ASCII --form-string timeframe=M1 --form-string "fxpair=$P" https://www.histdata.com/get.php -o "$out"
echo "$out $(stat -c %s "$out")"
