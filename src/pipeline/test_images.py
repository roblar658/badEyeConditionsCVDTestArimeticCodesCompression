"""Testbildegenerator og innlasting av bildebibliotek fra assets/bilder/."""

import math
import os
from typing import Dict, List, Tuple
import numpy as np
from PIL import Image


def generate_synthetic_test_image(width: int = 256, height: int = 256) -> np.ndarray:
    """1. ColorChecker + Ishihara-inspirert fargeblindhetstestbilde."""
    img = np.zeros((height, width, 3), dtype=np.float64)
    y = np.linspace(0, 1, height)[:, None]
    x = np.linspace(0, 1, width)[None, :]

    img[:, :, 0] = 120 + 95 * np.sin(2.5 * math.pi * x) * np.cos(1.5 * math.pi * y)
    img[:, :, 1] = 125 + 95 * np.cos(2.0 * math.pi * y) * (1 - 0.4 * x)
    img[:, :, 2] = 130 + 100 * np.sin(2.0 * math.pi * (x + y))

    h2, w2 = height // 2, width // 2
    yy, xx = np.mgrid[0:h2, 0:w2]
    wave = 45 * np.sin(xx * 0.45) * np.cos(yy * 0.45)
    img[h2:, w2:, 0] = np.clip(140 + wave + 40 * (xx / w2), 0, 255)
    img[h2:, w2:, 1] = np.clip(120 - wave * 0.8 + 50 * (yy / h2), 0, 255)
    img[h2:, w2:, 2] = np.clip(110 + wave * 0.5, 0, 255)

    patches = [
        (200, 50, 50),   (50, 175, 70),   (55, 95, 200),   (225, 205, 45),
        (195, 75, 165),  (45, 185, 195),  (220, 125, 45),  (95, 65, 175),
        (180, 145, 120), (80, 130, 60),   (235, 235, 235), (45, 45, 45),
    ]
    pw = max(12, (width // 2 - 20) // 4)
    ph = max(12, (height // 2 - 20) // 3)
    for idx, col in enumerate(patches):
        r, c = idx // 4, idx % 4
        y0, x0 = 10 + r * (ph + 4), 10 + c * (pw + 4)
        img[y0:y0 + ph, x0:x0 + pw] = col

    cy, cx = int(height * 0.75), int(width * 0.25)
    rad = min(height, width) // 6
    Y_g, X_g = np.ogrid[:height, :width]
    dist = (Y_g - cy) ** 2 + (X_g - cx) ** 2
    img[dist <= rad ** 2] = (70, 165, 85)
    img[dist <= (rad * 0.62) ** 2] = (205, 75, 65)
    img[dist <= (rad * 0.30) ** 2] = (65, 110, 220)

    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def generate_autumn_lake_scene(width: int = 320, height: int = 240) -> np.ndarray:
    """2. Syntetisk høstlandskap med rød/oransje/grønn skog, blå innsjø og solnedgang."""
    y = np.linspace(0, 1, height)[:, None]
    x = np.linspace(0, 1, width)[None, :]
    img = np.zeros((height, width, 3), dtype=np.float64)

    # Himmel (øverste halvdel): gyllen solnedgang -> dyp blå topp
    sky_r = 250 * np.exp(-((y - 0.45) ** 2) / 0.08) + 60 * (1 - y)
    sky_g = 175 * np.exp(-((y - 0.48) ** 2) / 0.06) + 95 * (1 - y)
    sky_b = 220 * (1 - y) ** 1.3 + 55
    img[:, :, 0] = sky_r
    img[:, :, 1] = sky_g
    img[:, :, 2] = sky_b

    # Fjell- og skogsilhuett i midten
    horizon = 0.52
    ridge = horizon - 0.14 * np.sin(3.2 * math.pi * x + 0.4) ** 2 - 0.06 * np.cos(7.5 * math.pi * x)
    tree_mask = (y >= ridge) & (y < horizon)
    # Rød/oransje/grønn høstfarge-variasjon
    foliage_phase = np.sin(18 * x) * np.cos(25 * y)
    img[:, :, 0] = np.where(tree_mask, 165 + 70 * np.sin(12 * x + 1.0) + 20 * foliage_phase, img[:, :, 0])
    img[:, :, 1] = np.where(tree_mask, 110 + 65 * np.cos(14 * x) - 18 * foliage_phase, img[:, :, 1])
    img[:, :, 2] = np.where(tree_mask, 35 + 25 * np.sin(8 * x), img[:, :, 2])

    # Innsjø (nederste halvdel) med speiling og bølger
    water = y >= horizon
    ripple = 12 * np.sin(110 * y + 18 * np.sin(9 * x))
    img[:, :, 0] = np.where(water, 45 + 65 * np.exp(-((y - horizon) * 4)) + ripple * 0.5, img[:, :, 0])
    img[:, :, 1] = np.where(water, 85 + 50 * np.exp(-((y - horizon) * 4)) + ripple * 0.6, img[:, :, 1])
    img[:, :, 2] = np.where(water, 145 + 55 * (y - horizon) + ripple, img[:, :, 2])

    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def generate_traffic_signal_scene(width: int = 320, height: int = 240) -> np.ndarray:
    """3. Kveldscene med skarpe trafikklys (rød/gul/grønn) og blå neonskilt (CVD-kritisk)."""
    img = np.full((height, width, 3), 24.0, dtype=np.float64)
    Y_g, X_g = np.ogrid[:height, :width]

    # Våt asfalt-gradient nederst
    wet = Y_g > int(height * 0.62)
    img[:, :, 0] = np.where(wet, 32 + 18 * np.sin(X_g * 0.08), img[:, :, 0])
    img[:, :, 1] = np.where(wet, 34 + 16 * np.sin(X_g * 0.08 + 1.0), img[:, :, 1])
    img[:, :, 2] = np.where(wet, 48 + 25 * np.cos(X_g * 0.06), img[:, :, 2])

    # Bygningsblokker
    img[20:155, 10:95] = (46, 38, 42)
    img[15:155, 225:310] = (42, 40, 48)

    # Trafikklyskasse i midten
    img[35:135, 140:180] = (18, 18, 22)
    lights = [
        (55, 160, (245, 45, 40)),   # Rød
        (85, 160, (245, 205, 35)),  # Gul
        (115, 160, (35, 225, 95)),  # Grønn
    ]
    for ly, lx, col in lights:
        d2 = (Y_g - ly) ** 2 + (X_g - lx) ** 2
        glow = np.exp(-d2 / 260.0)
        for ch in range(3):
            img[:, :, ch] += glow * col[ch] * 0.75
        img[d2 <= 100] = col

    # Blå neonskilt til venstre og varmt gult butikkvindu til høyre
    img[50:110, 30:75] = (25, 130, 245)
    img[65:95, 40:65] = (120, 215, 255)
    img[80:145, 240:295] = (245, 190, 65)

    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def generate_color_grid_textures(width: int = 320, height: int = 240) -> np.ndarray:
    """4. Farge- og frekvenstest (høyfrekvente striper i rød-grønn og blå-gul akse)."""
    img = np.zeros((height, width, 3), dtype=np.float64)
    yy, xx = np.mgrid[0:height, 0:width]
    h2, w2 = height // 2, width // 2

    # Q1: Rød-grønn isoluminant sinus-gitter (Protanopi/Deuteranopi)
    s1 = 0.5 + 0.5 * np.sin(xx[:h2, :w2] * 0.35 + yy[:h2, :w2] * 0.15)
    img[:h2, :w2, 0] = 60 + 170 * s1
    img[:h2, :w2, 1] = 200 - 140 * s1
    img[:h2, :w2, 2] = 65

    # Q2: Blå-gul sinus-gitter (Tritanopi)
    s2 = 0.5 + 0.5 * np.cos(xx[:h2, w2:] * 0.30 - yy[:h2, w2:] * 0.25)
    img[:h2, w2:, 0] = 55 + 185 * s2
    img[:h2, w2:, 1] = 85 + 145 * s2
    img[:h2, w2:, 2] = 230 - 185 * s2

    # Q3: Fullspektrum fargesirkel (HSV-lignende)
    cy, cx = h2 + h2 // 2, w2 // 2
    dy, dx = yy[h2:, :w2] - cy, xx[h2:, :w2] - cx
    ang = np.arctan2(dy, dx)
    rad = np.clip(np.hypot(dy, dx) / (min(h2, w2) * 0.48), 0, 1)
    img[h2:, :w2, 0] = 128 + 120 * rad * np.cos(ang)
    img[h2:, :w2, 1] = 128 + 120 * rad * np.cos(ang - 2.094)
    img[h2:, :w2, 2] = 128 + 120 * rad * np.cos(ang + 2.094)

    # Q4: Luminans-soneplate (test for Akromatopsi)
    r2 = (yy[h2:, w2:] - (h2 + h2 // 2)) ** 2 + (xx[h2:, w2:] - (w2 + w2 // 2)) ** 2
    zp = 128 + 115 * np.cos(r2 * 0.018)
    img[h2:, w2:, 0] = zp
    img[h2:, w2:, 1] = zp
    img[h2:, w2:, 2] = zp

    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def ensure_default_assets(assets_dir: str) -> List[str]:
    """Oppretter standard testbilder i assets/bilder/ dersom mappen er tom."""
    os.makedirs(assets_dir, exist_ok=True)
    defaults = [
        ("01_colorchecker_ishihara.png", generate_synthetic_test_image(256, 256)),
        ("02_hostlandskap_innsjo.png", generate_autumn_lake_scene(320, 240)),
        ("03_trafikklys_kveld.png", generate_traffic_signal_scene(320, 240)),
        ("04_cvd_frekvensgitter.png", generate_color_grid_textures(320, 240)),
    ]
    paths: List[str] = []
    for fname, arr in defaults:
        p = os.path.join(assets_dir, fname)
        if not os.path.exists(p):
            Image.fromarray(arr).save(p)
        paths.append(p)
    return paths


def list_asset_images(assets_dir: str) -> List[Tuple[str, str]]:
    """Returnerer liste av (visningsnavn, full_sti) for alle bilder i assets/bilder/."""
    if not os.path.isdir(assets_dir):
        return []
    exts = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp")
    items = []
    for fn in sorted(os.listdir(assets_dir)):
        if fn.lower().endswith(exts):
            items.append((fn, os.path.join(assets_dir, fn)))
    return items
