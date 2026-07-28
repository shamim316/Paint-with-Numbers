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
MAX_COLORS = 18         # default k-means palette size for photographic sources
MIN_REGION_AREA = 900   # px; smaller regions get merged into a neighbor
CONTOUR_EPSILON = 1.2   # Douglas-Peucker tolerance, px
REGION_BUDGET = (400, 800)  # target region count for photographic sources


def find_source(pid: str) -> str:
    """Prefer a photo (.jpg) over the procedural fallback (.png)."""
    for ext in (".jpg", ".jpeg", ".png"):
        path = os.path.join(SOURCES_DIR, pid + ext)
        if os.path.exists(path):
            return path
    raise FileNotFoundError(f"no source image for {pid}")


def load_and_quantize(path: str, n_colors: int, crop=None):
    """Return (index_map HxW int32, palette list of hex, is_photo)."""
    bgr = cv2.imread(path)
    if bgr is None:
        raise FileNotFoundError(path)
    if crop:
        h, w = bgr.shape[:2]
        x0, y0 = int(crop[0] * w), int(crop[1] * h)
        bgr = bgr[y0 : y0 + int(crop[3] * h), x0 : x0 + int(crop[2] * w)]
    h, w = bgr.shape[:2]
    scale = MAX_DIM / max(h, w)
    if scale < 1:
        bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    colors, inverse = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
    if len(colors) <= n_colors:
        # already-flat source: exact palette, no k-means needed
        index_map = inverse.reshape(rgb.shape[:2]).astype(np.int32)
        palette = colors
        is_photo = False
    else:
        # photographic source: posterize with mean-shift, smooth, k-means in Lab
        smoothed = cv2.pyrMeanShiftFiltering(rgb, sp=10, sr=22)
        smoothed = cv2.bilateralFilter(smoothed, d=9, sigmaColor=60, sigmaSpace=9)
        lab = cv2.cvtColor(smoothed, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 0.5)
        _, labels, centers = cv2.kmeans(lab, n_colors, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
        index_map = labels.reshape(rgb.shape[:2]).astype(np.int32)
        centers_lab = centers.reshape(1, -1, 3).astype(np.uint8)
        palette = cv2.cvtColor(centers_lab, cv2.COLOR_LAB2RGB).reshape(-1, 3)
        is_photo = True

    hex_palette = ["#%02x%02x%02x" % tuple(c) for c in palette]
    return index_map, hex_palette, is_photo


def merge_small_regions(index_map: np.ndarray, min_area: int) -> np.ndarray:
    """Reassign components smaller than min_area to their dominant neighbor's color.

    Works on per-region bounding boxes so photographic sources (thousands of
    specks on the first pass) stay fast.
    """
    kernel = np.ones((3, 3), np.uint8)
    h, w = index_map.shape
    for _ in range(12):
        # background=-1: index 0 is a real color, not background
        labels = measure.label(index_map, connectivity=1, background=-1)
        small = [p for p in measure.regionprops(labels) if p.area < min_area]
        if not small:
            break
        # process smallest first so specks dissolve into real regions
        for p in sorted(small, key=lambda p: p.area):
            minr, minc, maxr, maxc = p.bbox
            r0, c0 = max(minr - 1, 0), max(minc - 1, 0)
            r1, c1 = min(maxr + 1, h), min(maxc + 1, w)
            sub_labels = labels[r0:r1, c0:c1]
            mask = sub_labels == p.label
            ring = cv2.dilate(mask.astype(np.uint8), kernel, iterations=1).astype(bool) & ~mask
            sub_index = index_map[r0:r1, c0:c1]
            own_color = sub_index[mask][0]
            neighbor_colors = sub_index[ring]
            neighbor_colors = neighbor_colors[neighbor_colors != own_color]
            if len(neighbor_colors) == 0:
                continue
            dominant = np.bincount(neighbor_colors).argmax()
            sub_index[mask] = dominant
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


def count_regions(index_map: np.ndarray) -> int:
    return int(measure.label(index_map, connectivity=1, background=-1).max())


def generate(entry: dict) -> dict:
    pid = entry["id"]
    src = find_source(pid)
    print(f"[{pid}] processing {src}")
    n_colors = int(entry.get("colors", MAX_COLORS))
    index_map, palette, is_photo = load_and_quantize(src, n_colors, entry.get("crop"))

    min_area = int(entry.get("minArea", MIN_REGION_AREA if not is_photo else 150))
    index_map = merge_small_regions(index_map, min_area)
    # keep photo puzzles inside the region budget by raising the merge threshold
    if is_photo:
        n = count_regions(index_map)
        while n > REGION_BUDGET[1]:
            min_area = int(min_area * 1.5)
            print(f"[{pid}] {n} regions > budget, re-merging with minArea={min_area}")
            index_map = merge_small_regions(index_map, min_area)
            n = count_regions(index_map)
        if n < REGION_BUDGET[0]:
            print(f"[{pid}] WARNING: only {n} regions (budget {REGION_BUDGET[0]}-{REGION_BUDGET[1]}); "
                  f"consider lowering minArea or raising colors in catalog.json")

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
        "credit": entry.get("credit"),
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
        public = {k: v for k, v in entry.items() if k not in ("colors", "crop", "minArea")}
        existing[entry["id"]] = {**public, **stats}

    # manifest keeps catalog order
    manifest = {"puzzles": [existing[e["id"]] for e in catalog["puzzles"] if e["id"] in existing]}
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"wrote {manifest_path}")


if __name__ == "__main__":
    main(sys.argv[1:])
