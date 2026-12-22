#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan a local .pptx for PPT-Multi by Moonlight conventions.

Usage:
    python3 audit_pptx.py deck.pptx
    python3 audit_pptx.py deck.pptx --json
    python3 audit_pptx.py deck.pptx --min-pt 18

The scan is intentionally conservative: it reports explicit font sizes, RGB
colors, fonts, notes and embedded video objects. Theme-inherited values are
counted as unspecified. Real PowerPoint / LibreOffice render at 1280x720 is
still required for overflow, overlap and font-substitution checks.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter

try:
    from pptx import Presentation
except ImportError:  # pragma: no cover
    print("python-pptx is required: pip install python-pptx", file=sys.stderr)
    raise SystemExit(2)


TARGET_PALETTE = {
    "F7F2E8": "paper",
    "E8344A": "red",
    "0D5C9E": "blue",
    "F5D020": "yellow",
    "1A1A1A": "ink",
    "464A4A": "secondary-ink",
}

# Semantic chart colors observed in the final class-meeting deck are allowed;
# they are listed here only to make reports easier to read.
CHART_PALETTE = {
    "8FBFB8": "chart-teal",
    "E58A3A": "chart-orange",
    "9C7BB5": "chart-purple",
    "5F86B5": "chart-steel-blue",
    "9AA5B1": "chart-neutral",
    "C3CAD3": "chart-light-neutral",
    "B85C22": "chart-outline-orange",
    "2E7D76": "chart-outline-teal",
}

STANDARD_FONTS = {
    "Noto Sans SC",
    "思源黑体",
    "Source Han Sans SC",
    "微软雅黑",
    "Microsoft YaHei",
    "Bebas Neue",
    "Roboto Mono",
}

PAGE_LABEL_RE = re.compile(r"\b(\d{1,2})\s*/\s*(\d{1,2})\b")


def rgb_hex(color) -> str | None:
    try:
        return str(color.rgb).upper()
    except Exception:
        return None


def iter_shapes(shapes):
    """Yield leaf shapes, including members of grouped shapes."""
    for shape in shapes:
        try:
            if shape.shape_type == 6:  # MSO_SHAPE_TYPE.GROUP
                yield from iter_shapes(shape.shapes)
                continue
        except Exception:
            pass
        yield shape


def text_frames_of(shape):
    """Yield text frames from text boxes, tables, and grouped shapes."""
    try:
        if shape.has_text_frame:
            yield shape.text_frame
    except Exception:
        pass
    try:
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    yield cell.text_frame
    except Exception:
        pass


def is_media_shape(shape) -> bool:
    try:
        return int(shape.shape_type) == 16  # MSO_SHAPE_TYPE.MEDIA
    except Exception:
        return False


def audit(path: str, min_pt: float = 18.0) -> dict:
    prs = Presentation(path)
    width_emu = prs.slide_width
    height_emu = prs.slide_height
    width_in = round(width_emu / 914400, 3)
    height_in = round(height_emu / 914400, 3)
    width_px = round(width_emu / 9525)
    height_px = round(height_emu / 9525)
    report = {
        "file": path,
        "slide_count": len(prs.slides),
        "canvas_inches": [width_in, height_in],
        "canvas_px_96dpi": [width_px, height_px],
        "aspect_ratio": round(width_in / height_in, 3) if height_in else None,
        "palette_counts": Counter(),
        "fonts": Counter(),
        "slides": [],
        "summary": {},
    }

    min_font: float | None = None
    low_font_runs = 0
    below_14 = 0
    missing_notes = 0
    video_count = 0
    full_bleed_videos = 0
    page_labels: list[dict] = []

    for idx, slide in enumerate(prs.slides, 1):
        slide_report = {
            "slide": idx,
            "min_font_pt": None,
            "fonts": Counter(),
            "colors": Counter(),
            "below_threshold": [],
            "has_notes": False,
            "notes_char_count": 0,
            "text_char_count": 0,
            "videos": [],
            "page_labels": [],
        }
        # Background color is not always a solid RGB fill; never fail on theme.
        try:
            bg = rgb_hex(slide.background.fill.fore_color)
            if bg:
                slide_report["colors"][bg] += 1
                report["palette_counts"][bg] += 1
        except Exception:
            pass

        for shape in iter_shapes(slide.shapes):
            # Video / audio media objects
            if is_media_shape(shape):
                try:
                    w = round(shape.width / 9525)
                    h = round(shape.height / 9525)
                except Exception:
                    w = h = 0
                video_info = {
                    "shape": shape.name,
                    "width_px": w,
                    "height_px": h,
                    "full_bleed": bool(w >= width_px - 2 and h >= height_px - 2),
                }
                slide_report["videos"].append(video_info)
                video_count += 1
                if video_info["full_bleed"]:
                    full_bleed_videos += 1

            # Shape fill color
            try:
                if shape.fill.type is not None:
                    fill_hex = rgb_hex(shape.fill.fore_color)
                    if fill_hex:
                        slide_report["colors"][fill_hex] += 1
                        report["palette_counts"][fill_hex] += 1
            except Exception:
                pass

            # Line color
            try:
                line_hex = rgb_hex(shape.line.color)
                if line_hex:
                    slide_report["colors"][line_hex] += 1
                    report["palette_counts"][line_hex] += 1
            except Exception:
                pass

            for tf in text_frames_of(shape):
                for paragraph in tf.paragraphs:
                    for run in paragraph.runs:
                        text = run.text or ""
                        if not text.strip():
                            continue
                        slide_report["text_char_count"] += len(text)
                        # Page labels such as 03 / 08
                        for m in PAGE_LABEL_RE.finditer(text):
                            # Only count labels whose numerator matches this slide;
                            # this avoids false positives such as "23/25 块豆腐".
                            if int(m.group(1)) != idx:
                                continue
                            rec = {
                                "slide": idx,
                                "label": m.group(0).replace(" ", ""),
                                "numerator": int(m.group(1)),
                                "denominator": int(m.group(2)),
                                "shape": shape.name,
                            }
                            slide_report["page_labels"].append(rec)
                            page_labels.append(rec)
                        size = None
                        try:
                            if run.font.size is not None:
                                size = round(run.font.size.pt, 1)
                        except Exception:
                            size = None
                        if size is not None:
                            if slide_report["min_font_pt"] is None or size < slide_report["min_font_pt"]:
                                slide_report["min_font_pt"] = size
                            if min_font is None or size < min_font:
                                min_font = size
                            if size < min_pt:
                                low_font_runs += 1
                                if size < 14:
                                    below_14 += 1
                                slide_report["below_threshold"].append({
                                    "shape": shape.name,
                                    "pt": size,
                                    "text": text[:60],
                                })
                        try:
                            font_name = run.font.name
                            if font_name:
                                slide_report["fonts"][font_name] += 1
                                report["fonts"][font_name] += 1
                        except Exception:
                            pass
                        try:
                            text_hex = rgb_hex(run.font.color)
                            if text_hex:
                                slide_report["colors"][text_hex] += 1
                                report["palette_counts"][text_hex] += 1
                        except Exception:
                            pass

        try:
            notes_text = slide.notes_slide.notes_text_frame.text.strip()
            slide_report["has_notes"] = bool(notes_text)
            slide_report["notes_char_count"] = len(notes_text)
        except Exception:
            slide_report["has_notes"] = False
            slide_report["notes_char_count"] = 0
        if not slide_report["has_notes"]:
            missing_notes += 1

        report["slides"].append(slide_report)

    total_chars = sum(s["text_char_count"] for s in report["slides"])
    nonstandard_fonts = sorted(f for f in report["fonts"] if f not in STANDARD_FONTS)
    # Page-number hints: list labels found, and slides where no label text exists.
    slides_with_label = {rec["slide"] for rec in page_labels}
    slides_without_label = [s["slide"] for s in report["slides"] if s["slide"] not in slides_with_label]
    denominators = sorted({rec["denominator"] for rec in page_labels})

    report["summary"] = {
        "min_explicit_font_pt": min_font,
        "threshold_pt": min_pt,
        "low_font_runs_below_threshold": low_font_runs,
        "low_font_runs_below_14": below_14,
        "slides_without_notes": missing_notes,
        "total_visible_text_chars": total_chars,
        "video_count": video_count,
        "full_bleed_videos": full_bleed_videos,
        "page_label_denominators": denominators,
        "slides_without_page_label": slides_without_label,
        "nonstandard_fonts": nonstandard_fonts,
        "palette_hits": {k: report["palette_counts"].get(k, 0) for k in TARGET_PALETTE},
        "chart_palette_hits": {k: report["palette_counts"].get(k, 0) for k in CHART_PALETTE},
        "off_palette_colors": sorted(
            c for c in report["palette_counts"]
            if c not in TARGET_PALETTE and c not in CHART_PALETTE
        ),
    }
    # Convert counters for JSON output
    report["palette_counts"] = dict(report["palette_counts"])
    report["fonts"] = dict(report["fonts"])
    for s in report["slides"]:
        s["fonts"] = dict(s["fonts"])
        s["colors"] = dict(s["colors"])
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a .pptx for PPT-Multi by Moonlight conventions.")
    parser.add_argument("pptx", help="path to local .pptx")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--min-pt", type=float, default=18.0, help="flag explicit runs below this size (default: 18)")
    args = parser.parse_args()
    report = audit(args.pptx, args.min_pt)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    s = report["summary"]
    w, h = report["canvas_inches"]
    pxw, pxh = report["canvas_px_96dpi"]
    print(
        f"slides: {report['slide_count']}  canvas: {w}x{h} in ({pxw}x{pxh} px @96dpi)  "
        f"ratio: {report['aspect_ratio']}"
    )
    print(
        f"min explicit font: {s['min_explicit_font_pt']} pt  "
        f"below-{args.min_pt:g} runs: {s['low_font_runs_below_threshold']}  "
        f"below-14 runs: {s['low_font_runs_below_14']}"
    )
    print(
        f"slides without notes: {s['slides_without_notes']}  visible chars: {s['total_visible_text_chars']}  "
        f"videos: {s['video_count']} (full-bleed: {s['full_bleed_videos']})"
    )
    print(
        f"page-label denominators: {s['page_label_denominators']}  "
        f"slides without text page label: {s['slides_without_page_label']}"
    )
    print("palette hits:", s["palette_hits"])
    if s["chart_palette_hits"]:
        print("chart palette hits:", s["chart_palette_hits"])
    if s["off_palette_colors"]:
        print("other colors (review):", ", ".join(s["off_palette_colors"][:20]))
    if s["nonstandard_fonts"]:
        print("nonstandard fonts (review):", ", ".join(s["nonstandard_fonts"]))
    for slide in report["slides"]:
        flags = []
        if slide["min_font_pt"] is not None and slide["min_font_pt"] < args.min_pt:
            flags.append(f"min-font={slide['min_font_pt']}pt")
        if not slide["has_notes"]:
            flags.append("no-notes")
        if slide["videos"]:
            flags.append(f"video x{len(slide['videos'])}")
        if flags:
            print(f"slide {slide['slide']}: " + ", ".join(flags))
        for run in slide["below_threshold"][:8]:
            print(f"  - {run['pt']}pt [{run['shape']}] {run['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())