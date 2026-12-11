# CVD-Tilpasset JPEG Pipeline & 10 Aritmetiske Kodere

Modulært Python 3-prosjekt med brukervennlig Tkinter GUI og CLI-benchmark som tilpasser JPEG-konvertering (fargerom, subsampling og kvantisering) samt entropikoding til ulike typer fargeblindhet (CVD), og sammenligner **10 ulike aritmetiske kodere** mot standard JPEG (Huffman).

## Prosjektstruktur

```text
cvd_jpeg_pipeline/
├── main.py                              # Inngangspunkt (GUI eller --benchmark CLI)
├── pyproject.toml                       # Prosjektmetadata
├── requirements.txt                     # Python-avhengigheter
├── README.md                            # Dokumentasjon
├── assets/
│   └── bilder/                          # 4 AI-genererte bilder + 4 syntetiske testbilder
│       ├── ai_01_papegoye_regnskog.jpg
│       ├── ai_02_fruktbod_marked.jpg
│       ├── ai_03_hostskog_fjellvann.jpg
│       ├── ai_04_bygate_trafikklys.jpg
│       ├── 01_colorchecker_ishihara.png
│       ├── 02_hostlandskap_innsjo.png
│       ├── 03_trafikklys_kveld.png
│       ├── 04_cvd_frekvensgitter.png
│       └── README.md
├── src/
│   ├── models.py                        # Dataklasser (CodecResult)
│   ├── cvd/
│   │   ├── profiles.py                  # 5 CVD-profiler, simuleringsmatriser og konfig
│   │   └── color_space.py               # Viénot/Machado CVD-simulering og YCbCr-transform
│   ├── jpeg/
│   │   ├── dct.py                       # 8x8 DCT/IDCT, kvantisering og subsampling
│   │   └── tokenizer.py                 # DC/AC RLE-tokenisering og binarisering
│   ├── codecs/
│   │   ├── arithmetic_core.py           # 32-bit heltalls aritmetisk koder (E1/E2/E3)
│   │   ├── huffman_baseline.py          # Standard JPEG (Annex K Huffman)
│   │   ├── symbol_coders.py             # #1 Statisk AC, #2 Adaptiv AC, #3 Kontekst-AC, #7 Range Coder, #8 rANS
│   │   ├── binary_coders.py             # #4 QM-Coder, #5 MQ-Coder, #6 CABAC, #9 Bit-Plane BAC
│   │   └── cvd_mac.py                   # #10 CVD-MAC (CVD-tilpasset multi-kanal AC)
│   ├── pipeline/
│   │   ├── engine.py                    # Frontend, 11-koder-evaluering, full CVD-benchmark, CSV
│   │   └── test_images.py               # Testbildegenerator + skanning av assets/bilder/
│   ├── visualization/
│   │   └── plots.py                     # Matplotlib-figurer for GUI og PNG-eksport
│   └── gui/
│       └── app.py                       # Tkinter GUI med bildevelger for assets/bilder/
├── tests/
│   └── test_pipeline.py                 # Enhetstester (unittest)
└── resultater/                          # Ferdig genererte benchmark-resultater (Q=75)
    ├── benchmark_resultater_Q75.csv
    ├── visualisering_cvd_matrise.png
    ├── visualisering_kodere_sammenligning.png
    ├── visualisering_cvd_bilder.png
    └── ai_papegoye/                     # Benchmark kjørt direkte på ai_01_papegoye_regnskog.jpg
        ├── benchmark_resultater_Q75.csv
        ├── visualisering_cvd_matrise.png
        ├── visualisering_kodere_sammenligning.png
        └── visualisering_cvd_bilder.png
```

## Kom i gang

```bash
pip install -r requirements.txt

# Start Tkinter GUI (åpner direkte med AI-bildene klare i nedtrekkslisten):
python main.py

# Kjør CLI-benchmark på et av AI-bildene:
python main.py --benchmark --image assets/bilder/ai_02_fruktbod_marked.jpg --quality 75 --out resultater/ai_fruktbod

# Kjør enhetstester:
python -m unittest discover -s tests -v
```
