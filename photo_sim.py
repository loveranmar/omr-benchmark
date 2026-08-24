"""
Synthetic phone-photo degradation for the OMR benchmark.

Turns a clean Verovio-rendered page into a simulated handheld phone capture at
three calibrated severities — the axis real users live on (photos of paper),
which the clean suite cannot measure:

  light    ≈ careful capture: desk scan-ish, good light, slight angle
  moderate ≈ typical handheld: visible perspective, uneven light, soft focus
  heavy    ≈ the kill zone: strong angle, shadow, page curl, dim light, JPEG mush

Deterministic per (source bytes, severity, seed): same inputs → same photo, so
benchmark runs are reproducible and degradation-curve deltas are attributable
to the pipeline, not the corpus.

Physical capture order is modelled: page curl (paper) → placement on a desk →
camera perspective → scene lighting (gradient + shadow + vignette) → optics
(defocus blur) → sensor noise → JPEG compression.
"""
from __future__ import annotations

import numpy as np

SEVERITIES = ("light", "moderate", "heavy")

_PARAMS = {
    #             corner   curl    light  shadow  blur   noise  jpeg
    #             jitter   amp     floor  depth   sigma  sigma  quality
    "light":    (0.012,   0.002,  0.93,  0.00,   0.6,   2.0,   92),
    "moderate": (0.030,   0.006,  0.82,  0.12,   1.1,   4.0,   78),
    "heavy":    (0.055,   0.012,  0.68,  0.25,   1.8,   8.0,   60),
}


def degrade_png(png_bytes: bytes, severity: str, seed: int) -> bytes:
    """Clean page PNG bytes → simulated phone-photo JPEG bytes."""
    import cv2

    if severity not in _PARAMS:
        raise ValueError(f"unknown severity {severity!r} (want one of {SEVERITIES})")
    jitter, curl_amp, light_floor, shadow_depth, blur_sigma, noise_sigma, jpeg_q = _PARAMS[severity]
    rng = np.random.default_rng(seed)

    page = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
    if page is None:
        raise ValueError("could not decode page image")
    h, w = page.shape[:2]

    # 1 — paper curl: per-column sinusoidal y displacement.
    if curl_amp > 0:
        phase = rng.uniform(0, np.pi)
        xs = np.arange(w, dtype=np.float32)
        offset = (curl_amp * h) * np.sin(np.pi * xs / w + phase)
        map_x = np.tile(xs, (h, 1))
        map_y = np.arange(h, dtype=np.float32).reshape(-1, 1) + offset.reshape(1, -1)
        page = cv2.remap(
            page, map_x, map_y.astype(np.float32), cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255),
        )

    # 2 — place on a desk: darker background with a margin.
    margin = int(0.05 * min(h, w))
    desk = np.array(
        [rng.integers(55, 90), rng.integers(95, 130), rng.integers(135, 170)], dtype=np.uint8
    )  # warm wood-ish BGR
    canvas = np.full((h + 2 * margin, w + 2 * margin, 3), desk, dtype=np.uint8)
    canvas[margin : margin + h, margin : margin + w] = page
    ch, cw = canvas.shape[:2]

    # 3 — camera perspective: jitter the four corners independently.
    j = jitter * min(ch, cw)
    src = np.array([[0, 0], [cw - 1, 0], [cw - 1, ch - 1], [0, ch - 1]], dtype=np.float32)
    dst = src + rng.uniform(-j, j, size=(4, 2)).astype(np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    canvas = cv2.warpPerspective(
        canvas, matrix, (cw, ch), flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT, borderValue=desk.tolist(),
    )

    # 4 — lighting: linear gradient + soft shadow band + mild vignette.
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    theta = rng.uniform(0, 2 * np.pi)
    ramp = (np.cos(theta) * xx / cw) + (np.sin(theta) * yy / ch)
    ramp = (ramp - ramp.min()) / max(ramp.max() - ramp.min(), 1e-6)
    light = light_floor + (1.0 - light_floor) * ramp
    if shadow_depth > 0:
        sx, sy = rng.uniform(0.15, 0.85) * cw, rng.uniform(0.1, 0.9) * ch
        sig = rng.uniform(0.18, 0.30) * max(ch, cw)
        blob = np.exp(-(((xx - sx) ** 2) + ((yy - sy) ** 2)) / (2 * sig * sig))
        light *= 1.0 - shadow_depth * blob
    cx, cy = cw / 2, ch / 2
    r = np.sqrt(((xx - cx) / cw) ** 2 + ((yy - cy) / ch) ** 2)
    light *= 1.0 - 0.12 * np.clip(r * 1.6 - 0.4, 0, 1)
    canvas = np.clip(canvas.astype(np.float32) * light[..., None], 0, 255).astype(np.uint8)

    # 5 — optics: defocus.
    if blur_sigma > 0:
        canvas = cv2.GaussianBlur(canvas, (0, 0), blur_sigma)

    # 6 — sensor noise.
    if noise_sigma > 0:
        noise = rng.normal(0, noise_sigma, canvas.shape).astype(np.float32)
        canvas = np.clip(canvas.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    # 7 — JPEG round-trip.
    ok, encoded = cv2.imencode(".jpg", canvas, [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_q)])
    if not ok:
        raise RuntimeError("JPEG encode failed")
    return encoded.tobytes()


def stable_seed(*parts) -> int:
    """Deterministic 32-bit seed from arbitrary string-able parts."""
    import zlib

    return zlib.crc32("|".join(str(p) for p in parts).encode("utf-8"))
