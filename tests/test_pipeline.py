"""Enhetstester for CVD-fargerom, DCT/IDCT, alle 11 entropikodere og benchmark-motor."""

import unittest
import numpy as np

from src.cvd import CVD_PROFILES, rgb_to_cvd_ycbcr, cvd_ycbcr_to_rgb, simulate_cvd
from src.jpeg import STD_QY, forward_dct_quantize, inverse_dequantize_idct
from src.codecs import CODEC_NAMES
from src.pipeline import generate_synthetic_test_image, evaluate_all_codecs, run_full_cvd_benchmark


class TestCVDJpegPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.img = generate_synthetic_test_image(64, 64)

    def test_color_space_roundtrip(self) -> None:
        """RGB -> CVD YCbCr -> RGB skal være reversibel innen avrundingsfeil (+/- 1)."""
        for prof in CVD_PROFILES:
            Y, Cb, Cr = rgb_to_cvd_ycbcr(self.img, prof, use_adaptation=True)
            rec = cvd_ycbcr_to_rgb(Y, Cb, Cr, prof, use_adaptation=True)
            max_err = int(np.max(np.abs(self.img.astype(np.int16) - rec.astype(np.int16))))
            self.assertLessEqual(max_err, 1, f"For stort avvik i fargetransform for {prof}: {max_err}")

    def test_cvd_simulation_shape_and_dtype(self) -> None:
        for prof in CVD_PROFILES:
            sim = simulate_cvd(self.img, prof)
            self.assertEqual(sim.shape, self.img.shape)
            self.assertEqual(sim.dtype, np.uint8)

    def test_dct_idct_identity_q1(self) -> None:
        ch = self.img[:, :, 0].astype(np.float64)
        q1 = np.ones_like(STD_QY)
        zz, sh = forward_dct_quantize(ch, q1)
        rec = inverse_dequantize_idct(zz, sh, q1)
        max_err = float(np.max(np.abs(ch - rec)))
        self.assertLessEqual(max_err, 2.0)

    def test_all_11_codecs_produce_valid_output(self) -> None:
        fe, results = evaluate_all_codecs(self.img, "Protanopi (Rød-blind)", quality=75)
        self.assertEqual(len(results), len(CODEC_NAMES))
        self.assertEqual(fe["rgb_rec"].shape, self.img.shape)
        for r in results:
            self.assertGreater(r.compressed_bytes, 0)
            self.assertGreater(r.bpp, 0.0)
            self.assertGreater(r.cvd_psnr_db, 20.0)

    def test_full_benchmark_matrix_count(self) -> None:
        all_fe, all_res = run_full_cvd_benchmark(self.img, quality=75)
        self.assertEqual(len(all_fe), len(CVD_PROFILES))
        self.assertEqual(len(all_res), len(CVD_PROFILES) * len(CODEC_NAMES))


if __name__ == "__main__":
    unittest.main()
