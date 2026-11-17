"""Render the site portion of PDF sheet 3 into the viewer's terrain texture coordinates."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from extract_sheet_lots import PLAN_PDF, LOTIFICATION_PAGE
from register_sheet_lots import FROM_GEOGRAPHIC, ROOT, registration

SIZE = 2048
TILE = 64
RENDER_SCALE = 3
# Local PDF points. Keep the site and PR-132; remove sheet framing and the area table.
SITE_CLIP = (76, 135, 1985, 1630)
TABLE_EXCLUSION = (1808, 726, 1985, 1520)
INK_COLOR = (255, 230, 149)
ASSET = Path('assets/aligned/sheet3-ink.png')
PROVENANCE = Path('assets/aligned/sheet3-ink.json')
META = Path('src/data/meta.json')


def sheet_point(lon, lat, coefficients):
    """Invert the lot registration from a viewer geography point into PDF points."""
    tx, ty, a, b = coefficients
    east, north = FROM_GEOGRAPHIC.transform(lon, lat)
    x, y = east - tx, north - ty
    denominator = a * a + b * b
    return (a * x + b * y) / denominator, (b * x - a * y) / denominator


def mesh_tiles(meta, coefficients, source_origin):
    """Use 64-pixel quads for the WGS84-to-sheet transform. Check each tile midpoint."""
    def source_point(x, y):
        lon = meta['minlon'] + (meta['maxlon'] - meta['minlon']) * x / SIZE
        lat = meta['maxlat'] - (meta['maxlat'] - meta['minlat']) * y / SIZE
        sx, sy = sheet_point(lon, lat, coefficients)
        return sx * RENDER_SCALE - source_origin[0], sy * RENDER_SCALE - source_origin[1]

    grid = {(x, y): source_point(x, y) for x in range(0, SIZE + 1, TILE)
            for y in range(0, SIZE + 1, TILE)}
    tiles = []
    for x in range(0, SIZE, TILE):
        for y in range(0, SIZE, TILE):
            corners = [grid[x, y], grid[x, y + TILE], grid[x + TILE, y + TILE], grid[x + TILE, y]]
            midpoint = tuple(sum(point[i] for point in corners) / 4 for i in range(2))
            direct = source_point(x + TILE / 2, y + TILE / 2)
            if math.dist(midpoint, direct) > .03 * RENDER_SCALE:
                raise ValueError('Texture interpolation exceeds 0.03 PDF points')
            quad = tuple(value for point in corners for value in point)
            tiles.append(((x, y, x + TILE, y + TILE), quad))
    return tiles


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected_provenance(root=ROOT):
    reg, _, _, _ = registration(root)
    return {
        'source_page': LOTIFICATION_PAGE,
        'sheet': 'SI101',
        'document_crs': 'EPSG:32161',
        'texture_crs': 'EPSG:4326, viewer geographic extent',
        'size': [SIZE, SIZE],
        'clip_pt': list(SITE_CLIP),
        'table_exclusion_pt': list(TABLE_EXCLUSION),
        'source_sha256': sha256(root / PLAN_PDF),
        'terrain_meta_sha256': sha256(root / META),
        'generator_sha256': sha256(root / 'scripts/render_aligned_plan.py'),
        'coefficients': reg['coefficients'],
    }


def render(root=ROOT):
    provenance = expected_provenance(root)
    meta = json.loads((root / META).read_text())
    with pymupdf.open(root / PLAN_PDF) as document:
        page = document[LOTIFICATION_PAGE - 1]
        page.remove_rotation()
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(RENDER_SCALE, RENDER_SCALE),
                                 clip=pymupdf.Rect(SITE_CLIP), colorspace=pymupdf.csGRAY, alpha=False)
        grayscale = Image.frombytes('L', (pixmap.width, pixmap.height), pixmap.samples)
    ink = ImageOps.invert(grayscale)
    ImageDraw.Draw(ink).rectangle(
        tuple(int(value * RENDER_SCALE - (pixmap.x if i % 2 == 0 else pixmap.y))
              for i, value in enumerate(TABLE_EXCLUSION)), fill=0)
    # Strengthen thin ink for reading over imagery, keeping white paper transparent.
    ink = ink.filter(ImageFilter.MaxFilter(5))
    tiles = mesh_tiles(meta, provenance['coefficients'], (pixmap.x, pixmap.y))
    alpha = ink.transform((SIZE, SIZE), Image.Transform.MESH, tiles, Image.Resampling.BILINEAR)
    # Quantize coverage only, leaving spatial alignment unchanged.
    alpha = alpha.point(lambda intensity: min(255, round(intensity / 8) * 8))
    if alpha.getextrema() != (0, 255):
        raise ValueError('Plan texture must have both ink and transparent paper')
    texture = Image.new('RGBA', (SIZE, SIZE), (*INK_COLOR, 0))
    texture.putalpha(alpha)
    asset = root / ASSET
    asset.parent.mkdir(parents=True, exist_ok=True)
    texture.save(asset, optimize=True)
    provenance['asset_sha256'] = sha256(asset)
    (root / PROVENANCE).write_text(json.dumps(provenance, indent=2) + '\n')
    print(f'Saved {ASSET} ({asset.stat().st_size:,} bytes)')


def verify(root=ROOT):
    saved = json.loads((root / PROVENANCE).read_text())
    expected = expected_provenance(root)
    meta = json.loads((root / META).read_text())
    mesh_tiles(meta, expected['coefficients'], (0, 0))
    for actual, target in zip(saved.pop('coefficients'), expected.pop('coefficients'), strict=True):
        if not math.isclose(actual, target, rel_tol=0, abs_tol=1e-10):
            raise ValueError('Overlay registration changed; regenerate the texture')
    if saved.pop('asset_sha256') != sha256(root / ASSET) or saved != expected:
        raise ValueError('Overlay source or asset changed; regenerate the texture')
    with Image.open(root / ASSET) as texture:
        if texture.mode != 'RGBA' or texture.size != (SIZE, SIZE):
            raise ValueError('Overlay texture dimensions or mode do not match the viewer')
        low, high = texture.getchannel('A').getextrema()
        if low != 0 or high < 128:
            raise ValueError('Overlay needs readable ink and transparent paper')
    print(f'Validated source, terrain extent and alpha texture for sheet {LOTIFICATION_PAGE}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate the checked-in asset and source registration')
    args = parser.parse_args()
    verify() if args.check else render()
