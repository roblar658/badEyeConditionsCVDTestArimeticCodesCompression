# Anbefalt JPEG-konvertering og aritmetisk koder per fargeblindhetstype

**Testgrunnlag:** 8 bilder (01_colorchecker_ishihara.png, 02_hostlandskap_innsjo.png, 03_trafikklys_kveld.png, 04_cvd_frekvensgitter.png, ai_01_papegoye_regnskog.jpg, ai_02_fruktmarked.jpg, ai_03_hostskog_innsjo.jpg, ai_04_bygate_trafikklys.jpg) ved JPEG-kvalitet `Q=75`.

## Oppsummeringstabell — Beste valg per sykdom

| Sykdom / Tilstand | Hovedanbefaling (BPP / Sparing) | Beste sanntidsvalg (Tid / Sparing) | Beste binære standard | CVD-PSNR |
| :--- | :--- | :--- | :--- | :---: |
| **Normal** | 10. CVD-MAC (CVD-Tilpasset) (1.319 BPP / +22.2%) | 8. rANS (12-bit ANS) (10.2 ms / +2.5%) | 6. CABAC (H.264/HEVC) (+4.7%) | 31.36 dB |
| **Protanopi (Rød-blind)** | 10. CVD-MAC (CVD-Tilpasset) (1.242 BPP / +26.9%) | 8. rANS (12-bit ANS) (9.2 ms / +9.0%) | 6. CABAC (H.264/HEVC) (+10.1%) | 31.69 dB |
| **Protanomali (Rød-svak)** | 10. CVD-MAC (CVD-Tilpasset) (1.290 BPP / +23.8%) | 8. rANS (12-bit ANS) (10.0 ms / +4.4%) | 6. CABAC (H.264/HEVC) (+6.6%) | 31.67 dB |
| **Deuteranopi (Grønn-blind)** | 10. CVD-MAC (CVD-Tilpasset) (1.218 BPP / +29.5%) | 8. rANS (12-bit ANS) (9.1 ms / +11.7%) | 6. CABAC (H.264/HEVC) (+13.3%) | 31.68 dB |
| **Deuteranomali (Grønn-svak)** | 10. CVD-MAC (CVD-Tilpasset) (1.277 BPP / +25.2%) | 8. rANS (12-bit ANS) (9.7 ms / +5.9%) | 6. CABAC (H.264/HEVC) (+8.3%) | 31.95 dB |
| **Tritanopi (Blå-gul-blind)** | 10. CVD-MAC (CVD-Tilpasset) (1.248 BPP / +26.9%) | 8. rANS (12-bit ANS) (9.3 ms / +9.0%) | 6. CABAC (H.264/HEVC) (+10.3%) | 30.82 dB |
| **Tritanomali (Blå-gul-svak)** | 10. CVD-MAC (CVD-Tilpasset) (1.292 BPP / +23.9%) | 8. rANS (12-bit ANS) (9.6 ms / +4.6%) | 6. CABAC (H.264/HEVC) (+6.7%) | 31.74 dB |
| **Akromatopsi (Total)** | 10. CVD-MAC (CVD-Tilpasset) (1.133 BPP / +35.0%) | 8. rANS (12-bit ANS) (8.1 ms / +19.9%) | 6. CABAC (H.264/HEVC) (+19.4%) | 30.88 dB |

## Detaljert anbefaling for hver enkelt tilstand

### Normal — *Normalt trikromatisk syn*
- **Påvirkede fotoreseptorer:** Ingen (L, M, S normale) (Ca. 92 % av menn / 99,5 % av kvinner)
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.30R+0.59G+0.11B) | Subsampling Cb:4:2:0, Cr:4:2:0 | Q-skala Y:1.0x, Cb:1.0x, Cr:1.0x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.319 BPP` (**+22.2%** mot vanlig JPEG, kodetid 77.2 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.601 BPP` (**+2.5%**, kodetid **10.2 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.624 BPP` (**+4.7%**)
- **Bildekvalitet:** Standard RGB PSNR `31.36 dB` → **CVD-Perseptuell PSNR `31.36 dB`**
- **Faglig begrunnelse:** For normalt syn bevares BT.601 YCbCr (4:2:0). 10. CVD-MAC (CVD-Tilpasset) gir best kompresjon (+22.2% mot vanlig JPEG) ved å separere DC/AC-kontekster. Trenger du sanntidsytelse, velg 8. rANS (12-bit ANS) (10.2 ms).

### Protanopi (Rød-blind) — *Dikromasi (rød–grønn)*
- **Påvirkede fotoreseptorer:** Mangler L-kjegler (langbølget / rød) (~1,0 % av menn)
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.15R+0.72G+0.13B) | Subsampling Cb:4:2:0, Cr:4:1:0 | Q-skala Y:1.0x, Cb:1.0x, Cr:3.8x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.242 BPP` (**+26.9%** mot vanlig JPEG, kodetid 75.0 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.501 BPP` (**+9.0%**, kodetid **9.2 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.537 BPP` (**+10.1%**)
- **Bildekvalitet:** Standard RGB PSNR `27.88 dB` → **CVD-Perseptuell PSNR `31.69 dB`**
- **Faglig begrunnelse:** Manglende rød–grønn-skille gjør Cr-kanalen nesten ekstremt sparsom (4:1:0 + 3.5–3.8x kvantisering), mens blå–gul (Cb) beholdes skarp (CVD-PSNR 31.7 dB). 10. CVD-MAC (CVD-Tilpasset) utnytter den høye EOB/null-tettheten i Cr best (+26.9% total sparing). For maskinvare/standarder velg 6. CABAC (H.264/HEVC); for sanntid velg 8. rANS (12-bit ANS).

### Protanomali (Rød-svak) — *Anomal trikromasi (rød–grønn)*
- **Påvirkede fotoreseptorer:** Forskjøvet/svekket L-kjegle (~1,1 % av menn)
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.22R+0.66G+0.12B) | Subsampling Cb:4:2:0, Cr:4:2:0 | Q-skala Y:1.0x, Cb:1.0x, Cr:2.0x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.290 BPP` (**+23.8%** mot vanlig JPEG, kodetid 75.7 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.567 BPP` (**+4.4%**, kodetid **10.0 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.592 BPP` (**+6.6%**)
- **Bildekvalitet:** Standard RGB PSNR `30.76 dB` → **CVD-Perseptuell PSNR `31.67 dB`**
- **Faglig begrunnelse:** Ved anomal trikromasi har brukeren fortsatt noe rest-fargesyn; derfor brukes moderat 4:2:0 + ~2x kvantisering på Cr (rød–grønn) slik at opplevd kvalitet forblir svært høy (CVD-PSNR 31.7 dB). 10. CVD-MAC (CVD-Tilpasset) vinner klart på filstørrelse (+23.8% sparing mot vanlig JPEG), mens 8. rANS (12-bit ANS) er beste lettvektsvalg (10.0 ms).

### Deuteranopi (Grønn-blind) — *Dikromasi (rød–grønn)*
- **Påvirkede fotoreseptorer:** Mangler M-kjegler (mellombølget / grønn) (~1,1 % av menn)
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.36R+0.52G+0.12B) | Subsampling Cb:4:2:0, Cr:4:1:0 | Q-skala Y:1.0x, Cb:1.0x, Cr:3.5x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.218 BPP` (**+29.5%** mot vanlig JPEG, kodetid 76.1 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.474 BPP` (**+11.7%**, kodetid **9.1 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.503 BPP` (**+13.3%**)
- **Bildekvalitet:** Standard RGB PSNR `28.43 dB` → **CVD-Perseptuell PSNR `31.68 dB`**
- **Faglig begrunnelse:** Manglende rød–grønn-skille gjør Cr-kanalen nesten ekstremt sparsom (4:1:0 + 3.5–3.8x kvantisering), mens blå–gul (Cb) beholdes skarp (CVD-PSNR 31.7 dB). 10. CVD-MAC (CVD-Tilpasset) utnytter den høye EOB/null-tettheten i Cr best (+29.5% total sparing). For maskinvare/standarder velg 6. CABAC (H.264/HEVC); for sanntid velg 8. rANS (12-bit ANS).

### Deuteranomali (Grønn-svak) — *Anomal trikromasi (rød–grønn, vanligst)*
- **Påvirkede fotoreseptorer:** Forskjøvet/svekket M-kjegle (~4,9 % av menn (vanligste CVD))
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.33R+0.55G+0.12B) | Subsampling Cb:4:2:0, Cr:4:2:0 | Q-skala Y:1.0x, Cb:1.0x, Cr:1.9x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.277 BPP` (**+25.2%** mot vanlig JPEG, kodetid 81.4 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.552 BPP` (**+5.9%**, kodetid **9.7 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.573 BPP` (**+8.3%**)
- **Bildekvalitet:** Standard RGB PSNR `30.92 dB` → **CVD-Perseptuell PSNR `31.95 dB`**
- **Faglig begrunnelse:** Ved anomal trikromasi har brukeren fortsatt noe rest-fargesyn; derfor brukes moderat 4:2:0 + ~2x kvantisering på Cr (rød–grønn) slik at opplevd kvalitet forblir svært høy (CVD-PSNR 32.0 dB). 10. CVD-MAC (CVD-Tilpasset) vinner klart på filstørrelse (+25.2% sparing mot vanlig JPEG), mens 8. rANS (12-bit ANS) er beste lettvektsvalg (9.7 ms).

### Tritanopi (Blå-gul-blind) — *Dikromasi (blå–gul)*
- **Påvirkede fotoreseptorer:** Mangler S-kjegler (kortbølget / blå) (<0,01 % (begge kjønn))
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.31R+0.65G+0.04B) | Subsampling Cb:4:1:0, Cr:4:2:0 | Q-skala Y:1.0x, Cb:3.8x, Cr:1.0x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.248 BPP` (**+26.9%** mot vanlig JPEG, kodetid 72.5 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.507 BPP` (**+9.0%**, kodetid **9.3 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.542 BPP` (**+10.3%**)
- **Bildekvalitet:** Standard RGB PSNR `27.58 dB` → **CVD-Perseptuell PSNR `30.82 dB`**
- **Faglig begrunnelse:** Manglende S-kjegler (blå–gul) lar oss komprimere Cb hardt (4:1:0 + 3.8x) mens rød–grønn (Cr) holdes skarp (CVD-PSNR 30.8 dB). 10. CVD-MAC (CVD-Tilpasset) tilpasser sparsomhetsprior direkte til Cb og gir +26.9% total datareduksjon. For sanntid er 8. rANS (12-bit ANS) (9.3 ms) raskest.

### Tritanomali (Blå-gul-svak) — *Anomal trikromasi (blå–gul)*
- **Påvirkede fotoreseptorer:** Svekket S-kjegle (~0,01 % (begge kjønn))
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.30R+0.62G+0.07B) | Subsampling Cb:4:2:0, Cr:4:2:0 | Q-skala Y:1.0x, Cb:2.0x, Cr:1.0x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.292 BPP` (**+23.9%** mot vanlig JPEG, kodetid 76.1 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.568 BPP` (**+4.6%**, kodetid **9.6 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.592 BPP` (**+6.7%**)
- **Bildekvalitet:** Standard RGB PSNR `30.63 dB` → **CVD-Perseptuell PSNR `31.74 dB`**
- **Faglig begrunnelse:** Ved anomal trikromasi har brukeren fortsatt noe rest-fargesyn; derfor brukes moderat 4:2:0 + ~2x kvantisering på Cb (blå–gul) slik at opplevd kvalitet forblir svært høy (CVD-PSNR 31.7 dB). 10. CVD-MAC (CVD-Tilpasset) vinner klart på filstørrelse (+23.9% sparing mot vanlig JPEG), mens 8. rANS (12-bit ANS) er beste lettvektsvalg (9.6 ms).

### Akromatopsi (Total) — *Monokromasi (total fargeblindhet)*
- **Påvirkede fotoreseptorer:** Ingen funksjonelle kjegler (kun staver) (~0,003 % (1 av 30 000))
- **Anbefalt farge- og kvantiseringsoppsett:** `Y=(0.21R+0.72G+0.07B) | Subsampling Cb:droppet (0), Cr:droppet (0) | Q-skala Y:1.0x, Cb:99.0x, Cr:99.0x`
- **Beste valg for maksimal kompresjon:** **10. CVD-MAC (CVD-Tilpasset)** — `1.133 BPP` (**+35.0%** mot vanlig JPEG, kodetid 67.7 ms)
- **Beste valg for sanntid / lav forsinkelse:** **8. rANS (12-bit ANS)** — `1.356 BPP` (**+19.9%**, kodetid **8.1 ms**)
- **Beste standardiserte binære koder:** **6. CABAC (H.264/HEVC)** — `1.412 BPP` (**+19.4%**)
- **Bildekvalitet:** Standard RGB PSNR `16.68 dB` → **CVD-Perseptuell PSNR `30.88 dB`**
- **Faglig begrunnelse:** Ved total fargeblindhet fjernes både Cb og Cr (4:0:0), som alene gir høy CVD-PSNR (30.9 dB). 10. CVD-MAC (CVD-Tilpasset) er best valg (+35.0% sparing mot vanlig JPEG, +19.6% ekstra over Huffman) ved å kode tomme kromakanaler med 1 bit og optimalisere Y-kanalen. For ekstrem hastighet anbefales 8. rANS (12-bit ANS) (8.1 ms).
