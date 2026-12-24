# Raw inputs

These files are **not** distributed. Put your own copies here to rerun the pipeline from the start.

| File | Content | How to obtain |
|---|---|---|
| `S1.csv` | Scopus, topical search | Run string S1 (`docs/search_strings.md`), export all fields as CSV |
| `S2.csv` | Scopus, documents citing the xBD paper | Run string S2, export all fields as CSV |
| `WoS1.txt`, `WoS2.txt` | Web of Science Core Collection | Run the WoS string, export tab-delimited full records |
| `ieee_xplore.tsv` | IEEE Xplore result list | Search the dataset names and save the list |
| `xview_geotransforms.json` | Geotransform of every xBD image | Published by the dataset authors with the xView2 material |

`official_split.csv` **is** distributed. It lists only tile names and the official subset of each tile (train, test, hold, tier3).
It was compiled from the file names in a public mirror of xBD (Hugging Face, `aryananand/xBD`) and contains no imagery or labels.
All names match the geotransform file. If you have your own copy of xBD, please confirm the list against its folders.
