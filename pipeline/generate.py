#!/usr/bin/env python3
"""Turn a source illustration into a paint-by-numbers puzzle template.

Reads catalog.json for metadata, processes each image in sources/, and writes
per-puzzle assets plus a manifest into app/public/puzzles/:

  <id>/template.json   regions (SVG paths + label placement) and palette
  <id>/thumbnail.webp  colored preview
  <id>/outline.webp    grey outline preview for unstarted puzzles
  manifest.json        catalog with generated stats (region/color counts)

Pipeline: smooth -> quantize (k-means in Lab, or exact colors when the source
is already flat) -> connected components -> merge tiny regions -> vectorize
contours -> polylabel for number placement.

Usage: python3 generate.py [puzzle-id ...]
"""

import json
import os
import sys

import cv2
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import polylabel
from skimage import measure

PIPELINE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_DIR = os.path.join(PIPELINE_DIR, "sources")
OUT_DIR = os.path.normpath(os.path.join(PIPELINE_DIR, "..", "app", "public", "puzzles"))

MAX_DIM = 1600          # working resolution
MAX_COLORS = 18         # k-means cap for photographic sources
MIN_REGION_AREA = 900   # px; smaller regions get merged into a neighbor
CONTOUR_EPSILON = 1.2   # Douglas-Peucker tolerance, px


def load_and_quantize(path: str):
    """Return (index_map HxW int32, palette list of hex)."""
    bgr = cv2.imread(path)
    if bgr is None:
        raise FileNotFoundError(path)
    h, w = bgr.shape[:2]
    scale = MAX_DIM / max(h, w)
    if scale < 1:
        bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    colors, inverse = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
    if len(colors) <= MAX_COLORS:
        # already-flat source: exact palette, no k-means needed
        index_map = inverse.reshape(rgb.shape[:2]).astype(np.int32)
        palette = colors
    else:
        # photographic source: smooth, then k-means in Lab space
        smoothed = cv2.bilateralFilter(rgb, d=9, sigmaColor=60, sigmaSpace=9)
        smoothed = cv2.bilateralFilter(smoothed, d=9, sigmaColor=60, sigmaSpace=9)
        lab = cv2.cvtColor(smoothed, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 0.5)
        _, labels, centers = cv2.kmeans(lab, MAX_COLORS, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
        index_map = labels.reshape(rgb.shape[:2]).astype(np.int32)
        centers_lab = centers.reshape(1, -1, 3).astype(np.uint8)
        palette = cv2.cvtColor(centers_lab, cv2.COLOR_LAB2RGB).reshape(-1, 3)

    hex_palette = ["#%02x%02x%02x" % tuple(c) for c in palette]
    return index_map, hex_palette


def merge_small_regions(index_map: np.ndarray, min_area: int) -> np.ndarray:
    """Reassign components smaller than min_area to their dominant neighbor's color."""
    kernel = np.ones((3, 3), np.uint8)
    for _ in range(12):
        # background=-1: index 0 is a real color, not background
        labels = measure.label(index_map, connectivity=1, background=-1)
        counts = np.bincount(labels.ravel())
        small_ids = np.flatnonzero((counts > 0) & (counts < min_area))
        small_ids = small_ids[small_ids != 0]
        if len(small_ids) == 0:
            break
        # process smallest first so specks dissolve into real regions
        for rid in sorted(small_ids, key=lambda r: counts[r]):
            mask = (labels == rid).astype(np.uint8)
            ring = cv2.dilate(mask, kernel, iterations=1).astype(bool) & ~mask.astype(bool)
            neighbor_colors = index_map[ring]
            own_color = index_map[labels == rid][0]
            neighbor_colors = neighbor_colors[neighbor_colors != own_color]
            if len(neighbor_colors) == 0:
                continue
            dominant = np.bincount(neighbor_colors).argmax()
            index_map[labels == rid] = dominant
    return index_map


def contour_to_path(contour: np.ndarray) -> str:
    pts = contour.reshape(-1, 2)
    parts = [f"M{pts[0][0]} {pts[0][1]}"]
    parts += [f"L{x} {y}" for x, y in pts[1:]]
    parts.append("Z")
    return "".join(parts)


def vectorize_regions(index_map: np.ndarray):
    """Yield dicts: color index, svg path (outer + holes), label point/radius, area."""
    labels = measure.label(index_map, connectivity=1, background=-1)
    regions = []
    for props in measure.regionprops(labels):
        rid = props.label
        color = int(index_map[tuple(props.coords[0])])
        minr, minc, maxr, maxc = props.bbox
        # pad so contours at the bbox edge close properly
        mask = np.zeros((maxr - minr + 4, maxc - minc + 4), np.uint8)
        mask[2:-2, 2:-2] = (labels[minr:maxr, minc:maxc] == rid).astype(np.uint8)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        offset = np.array([minc - 2, minr - 2])
        path_parts, outer_poly, holes = [], None, []
        for ci, cnt in enumerate(contours):
            approx = cv2.approxPolyDP(cnt, CONTOUR_EPSILON, True)
            if len(approx) < 3:
                continue
            pts = approx.reshape(-1, 2) + offset
            path_parts.append(contour_to_path(pts.reshape(-1, 1, 2)))
            is_outer = hierarchy[0][ci][3] == -1
            if is_outer and (outer_poly is None or cv2.contourArea(approx) > outer_poly[1]):
                outer_poly = (pts, cv2.contourArea(approx))
            elif not is_outer:
                holes.append(pts)
        if outer_poly is None:
            continue
        try:
            poly = Polygon(outer_poly[0], [h for h in holes if len(h) >= 3])
            if not poly.is_valid:
                poly = poly.buffer(0)
            if poly.is_empty:
                continue
            if poly.geom_type == "MultiPolygon":
                poly = max(poly.geoms, key=lambda g: g.area)
            point = polylabel(poly, tolerance=1.0)
            radius = poly.exterior.distance(point)
            for hole in poly.interiors:
                radius = min(radius, point.distance(hole))
        except Exception:
            cy, cx = props.centroid
            point, radius = None, 0
            label_x, label_y = float(cx), float(cy)
        if point is not None:
            label_x, label_y = point.x, point.y
        regions.append({
            "color": color,
            "path": "".join(path_parts),
            "label": {"x": round(label_x, 1), "y": round(label_y, 1), "r": round(float(radius), 1)},
            "area": int(props.area),
        })
    # stable ordering: top-to-bottom, left-to-right by label position
    regions.sort(key=lambda r: (r["label"]["y"], r["label"]["x"]))
    for i, r in enumerate(regions):
        r["id"] = i
    return regions


def save_previews(index_map: np.ndarray, palette: list[str], out_dir: str):
    rgb_palette = np.array(
        [[int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)] for h in palette], np.uint8
    )
    colored = rgb_palette[index_map]
    h, w = colored.shape[:2]
    scale = 600 / max(h, w)
    size = (int(w * scale), int(h * scale))

    thumb = cv2.resize(colored, size, interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out_dir, "thumbnail.webp"),
                cv2.cvtColor(thumb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 82])

    # outline: region boundaries in grey on white
    edges = np.zeros((h, w), bool)
    edges[:-1, :] |= index_map[:-1, :] != index_map[1:, :]
    edges[:, :-1] |= index_map[:, :-1] != index_map[:, 1:]
    outline = np.full((h, w, 3), 250, np.uint8)
    outline[edges] = (168, 162, 152)
    outline = cv2.resize(outline, size, interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out_dir, "outline.webp"),
                cv2.cvtColor(outline, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 82])


def generate(entry: dict) -> dict:
    pid = entry["id"]
    src = os.path.join(SOURCES_DIR, f"{pid}.png")
    print(f"[{pid}] processing {src}")
    index_map, palette = load_and_quantize(src)
    index_map = merge_small_regions(index_map, MIN_REGION_AREA)

    # drop palette entries that vanished during merging, remap indices
    used = np.unique(index_map)
    remap = {int(old): new for new, old in enumerate(used)}
    index_map = np.vectorize(remap.get)(index_map).astype(np.int32)
    palette = [palette[int(old)] for old in used]

    regions = vectorize_regions(index_map)
    h, w = index_map.shape

    out_dir = os.path.join(OUT_DIR, pid)
    os.makedirs(out_dir, exist_ok=True)
    template = {
        "id": pid,
        "title": entry["title"],
        "place": entry["place"],
        "continent": entry["continent"],
        "difficulty": entry["difficulty"],
        "width": w,
        "height": h,
        "palette": palette,
        "regions": [
            {"id": r["id"], "color": r["color"], "path": r["path"], "label": r["label"]}
            for r in regions
        ],
    }
    with open(os.path.join(out_dir, "template.json"), "w") as f:
        json.dump(template, f, separators=(",", ":"))
    save_previews(index_map, palette, out_dir)

    stats = {"regionCount": len(regions), "colorCount": len(palette)}
    print(f"[{pid}] {stats['regionCount']} regions, {stats['colorCount']} colors")
    return stats


def main(only: list[str]):
    with open(os.path.join(PIPELINE_DIR, "catalog.json")) as f:
        catalog = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)

    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    manifest = {"puzzles": []}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
    existing = {p["id"]: p for p in manifest["puzzles"]}

    for entry in catalog["puzzles"]:
        if only and entry["id"] not in only:
            continue
        stats = generate(entry)
        existing[entry["id"]] = {**entry, **stats}

    # manifest keeps catalog order
    manifest = {"puzzles": [existing[e["id"]] for e in catalog["puzzles"] if e["id"] in existing]}
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"wrote {manifest_path}")


if __name__ == "__main__":
    main(sys.argv[1:])
