# CVD-Tilpasset JPEG Pipeline & 10 Aritmetiske Kodere

Modulært Python 3-prosjekt med brukervennlig Tkinter GUI og CLI-benchmark som tilpasser JPEG-konvertering (fargerom, subsampling og kvantisering) samt entropikoding til ulike typer fargeblindhet (CVD), og sammenligner **10 ulike aritmetiske kodere** mot standard JPEG (Huffman).

## Bilder

<img width="959" height="563" alt="image" src="https://github.com/user-attachments/assets/757cf2c8-0420-4d5c-b9b8-7c92b1ab4b75" />
<img width="947" height="522" alt="image" src="https://github.com/user-attachments/assets/6b9f005f-1faa-4ade-8064-7d7ffe2a1060" />
<img width="959" height="551" alt="image" src="https://github.com/user-attachments/assets/9afee646-c9e2-4192-9728-4fb80ff7bbea" />
<img width="959" height="563" alt="image" src="https://github.com/user-attachments/assets/d526f207-4984-4d26-b1f5-a809f1a3496b" />

## Artikkel

📄 **[Perceptually Adapted JPEG Compression and Arithmetic Entropy Coding for Color Vision Deficiency](docs/CVD_JPEG_Arithmetic_Coding_Paper.pdf)** (PDF)

Artikkelen beskriver det medisinske og informasjonsteoretiske grunnlaget for pipelinen: opsin-genetikk og motfargeteori, reversibel CVD-tilpasset YCbCr-transform, rate–distortion-basert asymmetrisk kvantisering (reverse water-filling) og kryssentropi-straffen som gjør aritmetisk koding overlegen Huffman ved ekstrem koeffisient-sparsitet.

### Pipeline-arkitektur

![Fig. 1 – Arkitektur for CVD-tilpasset JPEG-pipeline](docs/figurer/fig1_pipeline_arkitektur.png)

*Fig. 1. Den CVD-tilpassede JPEG-pipelinen og rammeverket for perseptuell evaluering. CVD-profilkontrolleren setter luminansvekter (kR, kG, kB), asymmetrisk subsampling, kvantiseringsskalaer og sparsitets-priorer for hver av de 5 synsprofilene.*

### Bitrate-besparelse per koder

![Fig. 2 – Gjennomsnittlig bitrate-besparelse](docs/figurer/fig2_bitrate_besparelse.png)

*Fig. 2. Gjennomsnittlig bitrate-besparelse (%) over de fire CVD-profilene relativt til standard Huffman-JPEG (normalsyn) ved Q = 75, for kalibreringsbildet og papegøyefotoet. Røde søyler betyr negativ besparelse (økt bitrate).*

### Perseptuell kvalitet

![Fig. 3 – RGB-PSNR vs. CVD-perseptuell PSNR](docs/figurer/fig3_perseptuell_psnr.png)

*Fig. 3. Standard RGB-PSNR faller kraftig fordi krominans langs usynlige motfargeakser forkastes, men CVD-perseptuell PSNR holder seg stabil på 29–32 dB for alle profiler.*

### Resultattabeller (Q = 75)

![Tabell I – Kalibreringsbilde](docs/figurer/tabell1_kalibrering.png)

![Tabell II – Papegøyefoto](docs/figurer/tabell2_papegoye.png)

**Hovedfunn:** CVD-MAC (#10) gir **0,577 BPP (+38,5 %)** på kalibreringsbildet (opptil +48,0 % ved deuteranopi) og **1,595 BPP (+23,7 %)** på papegøyefotoet. Kontekst-AC av orden 1 (#3) er nest best, mens statisk AC (#1) taper mot Huffman på naturlige foto på grunn av modell-mismatch.

## Prosjektstruktur

```text
cvd_jpeg_pipeline/
├── main.py                              # Inngangspunkt (GUI eller --benchmark CLI)
├── pyproject.toml                       # Prosjektmetadata
├── requirements.txt                     # Python-avhengigheter
├── README.md                            # Dokumentasjon
├── docs/
│   ├── CVD_JPEG_Arithmetic_Coding_Paper.pdf  # Artikkel (metode og resultater)
│   └── figurer/                         # Figurer og tabeller hentet fra artikkelen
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
