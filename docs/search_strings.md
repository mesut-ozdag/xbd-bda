# Search strings (24 December 2026)

## S1 Scopus, topical
```text
( TITLE-ABS-KEY ( ( xbd OR xview2 OR "xview 2" ) AND ( building* OR damag* OR disaster* OR satellite* OR "remote sensing" ) ) OR TITLE-ABS-KEY ( ( building* W/3 ( damag* OR collaps* OR destr* ) ) AND ( satellite* OR "remote sensing" OR "remotely sensed" OR "earth observation" OR "very high resolution" OR aerial ) AND ( "deep learning" OR "machine learning" OR "neural network*" OR transformer* OR siamese OR "semantic segmentation" OR "change detection" OR "foundation model*" OR "vision-language" OR mamba ) ) ) AND PUBYEAR > 2018 AND LANGUAGE ( english ) AND ( DOCTYPE ( ar ) OR DOCTYPE ( cp ) OR DOCTYPE ( re ) OR DOCTYPE ( ch ) )
```

## S2 Scopus, cited reference
```text
REFTITLE ( "Assessing Building Damage from Satellite Imagery" ) AND PUBYEAR > 2018
```

## Web of Science Core Collection
```text
( TS=((xBD OR xView2 OR "xView 2") AND (building* OR damag* OR disaster* OR satellite* OR "remote sensing")) OR TS=((building* NEAR/3 (damag* OR collaps* OR destr*)) AND (satellite* OR "remote sensing" OR "remotely sensed" OR "earth observation" OR "very high resolution" OR aerial) AND ("deep learning" OR "machine learning" OR "neural network*" OR transformer* OR siamese OR "semantic segmentation" OR "change detection" OR "foundation model*" OR "vision-language" OR mamba)) ) AND PY=(2019-2027) AND LA=(English) AND DT=(Article OR Proceedings Paper OR Review OR Early Access)
```

## Other sources
OpenAlex and arXiv: `scripts/02_search_open.py`. IEEE Xplore and ACM (through Crossref): `scripts/02b_search_ieee_acm.py`.
