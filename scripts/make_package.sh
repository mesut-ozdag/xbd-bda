#!/bin/sh
# Builds the distributable archive; licensed and local-only inputs are left out.
cd "$(dirname "$0")/.." || exit 1
rm -f ../xbd-bda-survey.zip
cd .. && zip -qr xbd-bda-survey.zip xbd-bda-survey -x "xbd-bda-survey/manuscript/*" "xbd-bda-survey/data/interim/*" "xbd-bda-survey/data/fulltext/*" "xbd-bda-survey/data/cache/*" \
  "xbd-bda-survey/data/raw/S*.csv" "xbd-bda-survey/data/raw/WoS*.txt" "xbd-bda-survey/data/raw/ieee_xplore.tsv" "xbd-bda-survey/data/raw/xview_geotransforms.json" "*/__pycache__/*" "*.DS_Store"
