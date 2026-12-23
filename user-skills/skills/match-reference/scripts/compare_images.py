#!/usr/bin/env python3
"""3-panel side-by-side visual diff helper for the match-reference skill.

Produces a labeled composite PNG:
  [ REFERENCE ] | [ BUILD ] | [ DIFF (boosted + coherent mismatch boxes) ]
and prints structured JSON metrics (sizes, mean diff, % changed, and top
vertical mismatch bands) to stdout.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont


def _load_rgb(path: Path) -> Image.Image:
    img = Image.open(path)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        bg.alpha_composite(img.convert("RGBA"))
        return bg.convert("RGB")
    return img.convert("RGB")


def _pad_to(img: Image.Image, size: tuple[int, int], fill: tuple[int, int, int]) -> Image.Image:
    if img.size == size:
        return img
    canvas = Image.new("RGB", size, fill)
    canvas.paste(img, (0, 0))
    return canvas


def _analyze_diff(
    ref: Image.Image,
    build: Image.Image,
    threshold: int,
    band_height: int,
) -> tuple[Image.Image, dict[str, object]]:
    w = max(ref.width, build.width)
    h = max(ref.height, build.height)
    pad_color = (42, 42, 46)
    ref_p = _pad_to(ref, (w, h), pad_color)
    build_p = _pad_to(build, (w, h), pad_color)

    diff = ImageChops.difference(ref_p, build_p)
    # Build per-pixel max-channel diff in grayscale
    r, g, b = diff.split()
    max_diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    raw_bytes = max_diff.tobytes()
    total_px = w * h

    sum_diff = sum(raw_bytes)
    mean_abs = round(sum_diff / total_px, 2) if total_px else 0.0
    changed_mask = bytes(255 if v > threshold else 0 for v in raw_bytes)
    changed_count = changed_mask.count(255)
    pct_changed = round((changed_count / total_px) * 100.0, 2) if total_px else 0.0

    # Vertical band analysis (top-down layout regions)
    bands: list[dict[str, object]] = []
    for y0 in range(0, h, band_height):
        y1 = min(h, y0 + band_height)
        start = y0 * w
        end = y1 * w
        slice_mask = changed_mask[start:end]
        b_px = (y1 - y0) * w
        b_changed = slice_mask.count(255)
        b_pct = round((b_changed / b_px) * 100.0, 2) if b_px else 0.0
        if b_pct >= 1.5:
            bands.append({"y_start": y0, "y_end": y1, "pct_changed": b_pct})

    # Merge contiguous mismatch bands for clean reporting & highlight boxes
    merged_bands: list[dict[str, object]] = []
    for b_item in bands:
        if merged_bands and b_item["y_start"] <= merged_bands[-1]["y_end"]:
            prev = merged_bands[-1]
            prev_h = int(prev["y_end"]) - int(prev["y_start"])
            cur_h = int(b_item["y_end"]) - int(b_item["y_start"])
            weighted = (float(prev["pct_changed"]) * prev_h + float(b_item["pct_changed"]) * cur_h) / (
                prev_h + cur_h
            )
            prev["y_end"] = b_item["y_end"]
            prev["pct_changed"] = round(weighted, 2)
        else:
            merged_bands.append(dict(b_item))

    # Build visually crisp heatmap diff panel (3x boosted diff blended over dimmed reference)
    dim_ref = ref_p.point(lambda p: int(p * 0.28))
    boosted_r = max_diff.point(lambda p: min(255, p * 4) if p > threshold else 0)
    boosted_g = max_diff.point(lambda p: min(255, int(p * 1.4)) if p > threshold else 0)
    boosted_b = Image.new("L", (w, h), 0)
    heat = Image.merge("RGB", (boosted_r, boosted_g, boosted_b))
    diff_panel = ImageChops.screen(dim_ref, heat)

    draw = ImageDraw.Draw(diff_panel)
    # Draw subtle outline boxes around top mismatch bands
    for band in sorted(merged_bands, key=lambda x: float(x["pct_changed"]), reverse=True)[:8]:
        y0 = int(band["y_start"])
        y1 = int(band["y_end"]) - 1
        draw.rectangle([(1, y0), (w - 2, max(y0, y1))], outline=(255, 82, 82), width=2)

    metrics = {
        "ref_size": [ref.width, ref.height],
        "build_size": [build.width, build.height],
        "canvas_size": [w, h],
        "size_match": ref.size == build.size,
        "threshold": threshold,
        "mean_max_channel_diff": mean_abs,
        "pct_pixels_changed": pct_changed,
        "top_mismatch_bands": sorted(
            merged_bands, key=lambda x: float(x["pct_changed"]), reverse=True
        )[:8],
    }
    return diff_panel, metrics


def _scale_if_wide(img: Image.Image, max_width: int) -> Image.Image:
    if max_width <= 0 or img.width <= max_width:
        return img
    ratio = max_width / float(img.width)
    new_h = max(1, int(round(img.height * ratio)))
    return img.resize((max_width, new_h), Image.Resampling.LANCZOS)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Create a 3-panel visual diff composite PNG")
    parser.add_argument("--ref", required=True, help="Path to reference screenshot")
    parser.add_argument("--build", required=True, help="Path to live build screenshot")
    parser.add_argument("--out", required=True, help="Path to output composite PNG")
    parser.add_argument("--threshold", type=int, default=15, help="Per-channel diff threshold (default: 15)")
    parser.add_argument("--band-height", type=int, default=64, help="Vertical band height in px (default: 64)")
    parser.add_argument("--max-panel-width", type=int, default=900, help="Max width per panel in composite (0=full)")
    args = parser.parse_args(argv)

    ref_path = Path(args.ref)
    build_path = Path(args.build)
    out_path = Path(args.out)

    for label, p in (("ref", ref_path), ("build", build_path)):
        if not p.is_file():
            print(json.dumps({"error": f"{label} image not found: {p}"}))
            return 2

    ref_img = _load_rgb(ref_path)
    build_img = _load_rgb(build_path)

    diff_panel, metrics = _analyze_diff(ref_img, build_img, args.threshold, args.band_height)

    w, h = metrics["canvas_size"]  # type: ignore[misc]
    pad_color = (42, 42, 46)
    p_ref = _scale_if_wide(_pad_to(ref_img, (w, h), pad_color), args.max_panel_width)
    p_build = _scale_if_wide(_pad_to(build_img, (w, h), pad_color), args.max_panel_width)
    p_diff = _scale_if_wide(diff_panel, args.max_panel_width)

    pw, ph = p_ref.size
    gutter = 8
    header_h = 34
    total_w = pw * 3 + gutter * 2
    total_h = ph + header_h

    comp = Image.new("RGB", (total_w, total_h), (24, 24, 28))
    comp.paste(p_ref, (0, header_h))
    comp.paste(p_build, (pw + gutter, header_h))
    comp.paste(p_diff, (pw * 2 + gutter * 2, header_h))

    draw = ImageDraw.Draw(comp)
    font = ImageFont.load_default()
    labels = [
        f"REFERENCE ({ref_img.width}x{ref_img.height})",
        f"BUILD ({build_img.width}x{build_img.height})",
        f"DIFF >{args.threshold} ({metrics['pct_pixels_changed']}% px)",
    ]
    for i, text in enumerate(labels):
        x = i * (pw + gutter) + 10
        draw.text((x, 10), text, fill=(235, 235, 240), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    comp.save(out_path, format="PNG", optimize=True)

    metrics["out"] = str(out_path.resolve())
    metrics["composite_size"] = [total_w, total_h]
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
