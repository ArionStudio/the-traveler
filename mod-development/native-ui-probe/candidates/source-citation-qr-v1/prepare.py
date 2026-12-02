#!/usr/bin/env python3
"""Prepare and independently decode one reviewed citation QR, offline only.

The mod does not depend on these Python packages. This does not enable a QR in
Flash or certify native rendering. The complete white quiet zone is in the data.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import qrcode
import zxingcpp
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = ROOT / 'docs/reviews/feasibility-evidence/wiki-catalogue-crosscheck.json'
CLAIM = 'lena-boundary'
URL = 'https://witcher.fandom.com/wiki/On_Death%27s_Bed'


def image_from_rows(rows, module_pixels):
    image = Image.new('RGB', (len(rows) * module_pixels,) * 2, 'white')
    drawing = ImageDraw.Draw(image)
    for y, row in enumerate(rows):
        for x, bit in enumerate(row):
            if bit == '1':
                drawing.rectangle((x * module_pixels, y * module_pixels,
                                   (x + 1) * module_pixels - 1,
                                   (y + 1) * module_pixels - 1), fill='black')
    return image


def prepare(output):
    raw = EVIDENCE.read_bytes()
    evidence = json.loads(raw)
    matches = [row for row in evidence['claimChecks'] if row['id'] == CLAIM]
    if len(matches) != 1 or matches[0]['status'] != 'source-conflict':
        raise ValueError('Exact reviewed claim and uncertainty required')
    source = matches[0]['sources']
    if len(source) != 1 or source[0]['url'] != URL or source[0]['kind'] != 'community-wiki':
        raise ValueError('Exact canonical article identity required')
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=1, border=4)
    qr.add_data(URL.encode('ascii'), optimize=0)
    qr.make(fit=True)
    rows = [''.join('1' if cell else '0' for cell in row) for row in qr.get_matrix()]
    width = len(rows)
    assert width <= 65 and all(len(row) == width for row in rows)
    assert all(row == '0' * width for row in rows[:4] + rows[-4:])
    assert all(row[:4] == '0000' and row[-4:] == '0000' for row in rows)
    checks = []
    for module_pixels in (2, 3, 4, 6):
        rendered = image_from_rows(rows, module_pixels)
        decoded = zxingcpp.read_barcode(rendered, formats=zxingcpp.BarcodeFormat.QRCode)
        if decoded is None or decoded.text != URL:
            raise ValueError('Independent decoder did not recover the exact article')
        checks.append({'modulePixels': module_pixels, 'pixels': width * module_pixels,
                       'decodedExactURL': True})
    output.mkdir(parents=True, exist_ok=False)
    matrix = dict(schemaVersion=1, claimId=CLAIM, canonicalHttps=URL,
                  quietZoneModules=4, errorCorrection='M', rows=rows)
    matrix_raw = (json.dumps(matrix, indent=2) + '\n').encode()
    (output / 'matrix.json').write_bytes(matrix_raw)
    image_from_rows(rows, 6).save(output / 'preview.png')
    report = dict(schemaVersion=1, kind='offline_citation_qr', claimId=CLAIM,
                  canonicalHttps=URL, evidenceSHA256=hashlib.sha256(raw).hexdigest(),
                  matrixSHA256=hashlib.sha256(matrix_raw).hexdigest(),
                  dependencies={name: importlib.metadata.version(name)
                                for name in ('qrcode', 'zxing-cpp', 'pillow')},
                  independentDecoding=checks, nativeRenderVerified=False,
                  phoneScanVerified=False, integratedIntoMod=False)
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    print(json.dumps(prepare(parser.parse_args().output), indent=2))
