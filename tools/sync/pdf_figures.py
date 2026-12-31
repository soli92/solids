#!/usr/bin/env python3
"""Deterministic extractor of the figures of a PDF: the image binaries, never the text.

Launched by `/sync-docs` BEFORE the `sync-docs` agent, which has no Bash: the script produces the image
files, the agent writes text and descriptions. Same scheme as `tools/sync/repo_enumerate.py`: the
part that needs a shell is deterministic code, the agent that reads untrusted input does not.

Standard library only. The PDF is untrusted input: the script executes nothing, follows no links, does not
decompress beyond `--max-bytes` per image (zip bomb defense), writes only in `--out`.

Formats:
  DCTDecode  (JPEG)       copied as is                        -> .jpg
  JPXDecode  (JPEG 2000)  copied as is                        -> .jp2
  FlateDecode             samples rebuilt as PNG              -> .png
                          (DeviceGray/RGB/CMYK, ICCBased with /N, Indexed over RGB; 8 bit;
                           PNG predictors 10-15 and TIFF 2 in the DecodeParms)
  other                   skipped and declared in the JSON (never an invented file)

Page: derived from the /Resources /XObject of the pages (also inside object streams); if it
cannot be found, `page: null` and it is declared. Images used only as a mask (SMask) are not figures.

Usage:
    python3 tools/sync/pdf_figures.py <file.pdf> --out raw/images [--prefix <date>-<name>] [--max-bytes N]
Prints a JSON on stdout. Exit code: 0 ok (even with 0 figures), 2 unreadable PDF or wrong arguments.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import struct
import sys
import zlib

MAX_BYTES = 64 * 1024 * 1024
OBJ_RE = re.compile(rb'(\d+)\s+(\d+)\s+obj\b')
REF_RE = re.compile(rb'(\d+)\s+(\d+)\s+R\b')


class PDFError(Exception):
    pass


# ---------------------------------------------------------------- lettura degli oggetti

def _dict_span(b: bytes, start: int) -> int:
    """Index right after the `>>` that closes the dictionary opened at `start` (which points to `<<`)."""
    depth, i, n = 0, start, len(b)
    while i < n - 1:
        if b[i:i + 2] == b'<<':
            depth += 1
            i += 2
            continue
        if b[i:i + 2] == b'>>':
            depth -= 1
            i += 2
            if depth == 0:
                return i
            continue
        if b[i:i + 1] == b'(':  # literal string: skip, with nested parentheses and escapes
            d, i = 1, i + 1
            while i < n and d:
                c = b[i:i + 1]
                if c == b'\\':
                    i += 2
                    continue
                d += (c == b'(') - (c == b')')
                i += 1
            continue
        i += 1
    raise PDFError('dizionario non chiuso')


def _objects(b: bytes) -> dict[int, tuple[bytes, bytes | None]]:
    """{number: (dictionary, raw stream or None)} for the plain objects in the file."""
    out: dict[int, tuple[bytes, bytes | None]] = {}
    for m in OBJ_RE.finditer(b):
        num, i = int(m.group(1)), m.end()
        while i < len(b) and b[i:i + 1] in b' \r\n\t':
            i += 1
        if b[i:i + 2] != b'<<':
            continue
        try:
            end_off = _dict_span(b, i)
        except PDFError:
            continue
        d = b[i:end_off]
        stream = None
        j = end_off
        while j < len(b) and b[j:j + 1] in b' \r\n\t':
            j += 1
        if b[j:j + 6] == b'stream':
            j += 6
            if b[j:j + 2] == b'\r\n':
                j += 2
            elif b[j:j + 1] in b'\r\n':
                j += 1
            stream = (j, d)  # length resolved later, it may be a reference
        out[num] = (d, stream)  # type: ignore[assignment]
    # risolve /Length (diretta o indiretta) e ritaglia gli stream
    def to_int(v: bytes) -> int | None:
        r = REF_RE.match(v.strip())
        if r:
            v = _raw_value(int(r.group(1)), b)
        mm = re.match(rb'\s*(\d+)', v)
        return int(mm.group(1)) if mm else None
    resolved: dict[int, tuple[bytes, bytes | None]] = {}
    for num, (d, s) in out.items():
        if s is None:
            resolved[num] = (d, None)
            continue
        begin = s[0]
        m = re.search(rb'/Length\s+((?:\d+\s+\d+\s+R)|\d+)', d)
        length = to_int(m.group(1)) if m else None
        if length is None or begin + length > len(b):  # fallback: fino a endstream
            k = b.find(b'endstream', begin)
            length = (k if k >= 0 else len(b)) - begin
        resolved[num] = (d, b[begin:begin + length])
    return resolved


def _raw_value(num: int, b: bytes) -> bytes:
    """Value of a non-dictionary object (e.g. `12 0 obj 5267 endobj`), for indirect /Length."""
    m = re.search(rb'(?<!\d)%d\s+0\s+obj\s+(.*?)\s*endobj' % num, b, re.S)
    return m.group(1) if m else b''


def _inflate(data: bytes, limit: int) -> bytes:
    d = zlib.decompressobj()
    out = d.decompress(data, limit + 1)
    if len(out) > limit or d.unconsumed_tail:
        raise PDFError('stream oltre il limite di decompressione')
    return out


def _objects_from_objstm(objects: dict, limit: int) -> dict[int, bytes]:
    """Oggetti compressi negli object stream (PDF 1.5+): {numero: testo dell'oggetto}."""
    extra_objs: dict[int, bytes] = {}
    for num, (d, s) in objects.items():
        if s is None or b'/ObjStm' not in d:
            continue
        try:
            data = _inflate(s, limit) if b'/FlateDecode' in d else s
        except (PDFError, zlib.error):
            continue
        n = int(re.search(rb'/N\s+(\d+)', d).group(1))
        first = int(re.search(rb'/First\s+(\d+)', d).group(1))
        nums = list(map(int, data[:first].split()))
        pairs = list(zip(nums[0::2], nums[1::2]))[:n]
        for k, (on, off) in enumerate(pairs):
            end_off = pairs[k + 1][1] if k + 1 < len(pairs) else len(data) - first
            extra_objs[on] = data[first + off:first + end_off]
    return extra_objs


# ---------------------------------------------------------------- PNG

def _png(width_px: int, height_px: int, components: int, rows: bytes) -> bytes:
    kind = {1: 0, 3: 2, 4: 6}[components]  # gray, RGB, RGBA (CMYK already converted)
    def chunk(t: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + t + data + struct.pack('>I', zlib.crc32(t + data) & 0xFFFFFFFF)
    raw = b''.join(b'\x00' + rows[y * width_px * components:(y + 1) * width_px * components]
                      for y in range(height_px))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width_px, height_px, 8, kind, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def _remove_predictor(data: bytes, width_px: int, comp: int, pred: int) -> bytes:
    row_len = width_px * comp
    if pred == 2:  # TIFF
        out = bytearray(data)
        for y in range(len(out) // row_len):
            for x in range(comp, row_len):
                out[y * row_len + x] = (out[y * row_len + x] + out[y * row_len + x - comp]) & 0xFF
        return bytes(out)
    out, prec = bytearray(), bytearray(row_len)
    for y in range(len(data) // (row_len + 1)):
        filter_name = data[y * (row_len + 1)]
        r = bytearray(data[y * (row_len + 1) + 1:(y + 1) * (row_len + 1)])
        for x in range(row_len):
            a = r[x - comp] if x >= comp else 0
            b_, c = prec[x], (prec[x - comp] if x >= comp else 0)
            if filter_name == 1:
                r[x] = (r[x] + a) & 0xFF
            elif filter_name == 2:
                r[x] = (r[x] + b_) & 0xFF
            elif filter_name == 3:
                r[x] = (r[x] + (a + b_) // 2) & 0xFF
            elif filter_name == 4:
                p = a + b_ - c
                pa, pb, pc = abs(p - a), abs(p - b_), abs(p - c)
                r[x] = (r[x] + (a if pa <= pb and pa <= pc else b_ if pb <= pc else c)) & 0xFF
        out += r
        prec = r
    return bytes(out)


# ---------------------------------------------------------------- estrazione

def _name_entry(d: bytes, key: bytes) -> bytes | None:
    m = re.search(rb'/' + key + rb'\s*(\[[^\]]*\]|/\w+|\d+\s+\d+\s+R)', d)
    return m.group(1) if m else None


def _components(cs: bytes | None, texts: dict[int, bytes]) -> tuple[int | None, str]:
    if cs is None:
        return None, 'assente'
    r = REF_RE.fullmatch(cs.strip())
    if r:
        cs = texts.get(int(r.group(1)), b'').strip()
    if cs.startswith(b'['):
        if b'/ICCBased' in cs:
            ref = REF_RE.search(cs)
            n = re.search(rb'/N\s+(\d+)', texts.get(int(ref.group(1)), b'')) if ref else None
            return (int(n.group(1)) if n else None), 'ICCBased'
        if b'/Indexed' in cs:
            return -1, 'Indexed'
        cs = cs.strip(b'[]').split()[0]
    name = cs.decode('latin-1').lstrip('/')
    return {'DeviceGray': 1, 'DeviceRGB': 3, 'DeviceCMYK': 4, 'CalGray': 1, 'CalRGB': 3}.get(name), name


def _pages_by_object(texts: dict[int, bytes]) -> dict[int, int]:
    """{numero dell'XObject immagine: pagina 1-based}, seguendo /Pages -> /Kids -> /Resources."""
    root_obj = next((n for n, t in texts.items() if re.search(rb'/Type\s*/Catalog', t)), None)
    if root_obj is None:
        return {}
    m = re.search(rb'/Pages\s+(\d+)\s+\d+\s+R', texts[root_obj])
    order: list[int] = []

    def visit(n: int, depth: int = 0) -> None:
        t = texts.get(n, b'')
        if depth > 50:
            return
        if re.search(rb'/Type\s*/Page\b', t):
            order.append(n)
            return
        kids = re.search(rb'/Kids\s*\[([^\]]*)\]', t)
        for r in REF_RE.finditer(kids.group(1) if kids else b''):
            visit(int(r.group(1)), depth + 1)
    if m:
        visit(int(m.group(1)))
    page_map: dict[int, int] = {}
    for idx, pn in enumerate(order, 1):
        t = texts.get(pn, b'')
        res = re.search(rb'/Resources\s+(\d+)\s+\d+\s+R', t)
        res_t = texts.get(int(res.group(1)), b'') if res else t
        xo = re.search(rb'/XObject\s*(<<.*?>>|\d+\s+\d+\s+R)', res_t, re.S)
        if not xo:
            continue
        body = xo.group(1)
        rr = REF_RE.fullmatch(body.strip())
        if rr:
            body = texts.get(int(rr.group(1)), b'')
        for r in REF_RE.finditer(body):
            page_map.setdefault(int(r.group(1)), idx)
    return page_map


def extract(pdf: pathlib.Path, out: pathlib.Path, prefix: str, limit: int = MAX_BYTES) -> dict:
    b = pdf.read_bytes()
    if not b.startswith(b'%PDF-'):
        raise PDFError('non e\' un PDF (intestazione %PDF- assente)')
    objects = _objects(b)
    texts = {n: d for n, (d, _) in objects.items()}
    texts.update(_objects_from_objstm(objects, limit))
    pages = _pages_by_object(texts)
    masks = {int(r.group(1)) for d in texts.values() for r in re.finditer(rb'/SMask\s+(\d+)\s+\d+\s+R', d)}

    figure, saltate = [], []
    images = sorted(n for n, (d, s) in objects.items()
                      if s is not None and re.search(rb'/Subtype\s*/Image', d) and n not in masks)
    out.mkdir(parents=True, exist_ok=True)
    for k, num in enumerate(images, 1):
        d, s = objects[num]
        w = int(re.search(rb'/Width\s+(\d+)', d).group(1))
        h = int(re.search(rb'/Height\s+(\d+)', d).group(1))
        filters = re.findall(rb'/(DCTDecode|JPXDecode|FlateDecode|LZWDecode|CCITTFaxDecode|JBIG2Decode|RunLengthDecode|ASCII85Decode|ASCIIHexDecode)', d)
        filter_name = filters[-1].decode() if filters else 'nessuno'
        entry = {'n': k, 'oggetto': num, 'page': pages.get(num), 'width': w, 'height': h, 'filtro': filter_name}
        name = f'{prefix}-fig-{k:02d}'
        try:
            if filters and filters[-1] in (b'DCTDecode', b'JPXDecode') and len(filters) == 1:
                ext = '.jpg' if filter_name == 'DCTDecode' else '.jp2'
                (out / (name + ext)).write_bytes(s)
                entry['file'] = str(out / (name + ext))
            elif filters == [b'FlateDecode'] or not filters:
                bpc = int((re.search(rb'/BitsPerComponent\s+(\d+)', d) or re.match(rb'(8)', b'8')).group(1))
                comp, cs = _components(_name_entry(d, b'ColorSpace'), texts)
                if bpc != 8 or comp in (None, -1):
                    raise PDFError(f'formato non gestito: {bpc} bit, spazio colore {cs}')
                data = _inflate(s, limit) if filters else s
                pm = re.search(rb'/Predictor\s+(\d+)', d)
                if pm and int(pm.group(1)) > 1:
                    data = _remove_predictor(data, w, comp, int(pm.group(1)))
                expected = w * h * comp
                if len(data) < expected:
                    raise PDFError(f'campioni insufficienti: {len(data)} invece di {expected}')
                data = data[:expected]
                if comp == 4 and cs in ('DeviceCMYK', 'ICCBased'):  # CMYK -> RGB ingenuo, dichiarato
                    rgb = bytearray()
                    for i in range(0, len(data), 4):
                        c, m_, y, kk = data[i:i + 4]
                        rgb += bytes((255 - min(255, c + kk), 255 - min(255, m_ + kk), 255 - min(255, y + kk)))
                    data, comp = bytes(rgb), 3
                    entry['nota'] = 'CMYK convertito in RGB senza profilo colore'
                (out / (name + '.png')).write_bytes(_png(w, h, comp, data))
                entry['file'] = str(out / (name + '.png'))
            else:
                raise PDFError(f'filtro non gestito: {"+".join(f.decode() for f in filters)}')
            figure.append(entry)
        except (PDFError, zlib.error, ValueError, AttributeError) as e:
            entry['saltata'] = str(e)
            saltate.append(entry)
    return {'pdf': str(pdf), 'figure': figure, 'saltate': saltate,
            'pagine_note': bool(pages), 'limite_bytes': limit}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path, required=True)
    ap.add_argument('--prefix')
    ap.add_argument('--max-bytes', type=int, default=MAX_BYTES)
    a = ap.parse_args(argv)
    try:
        outcome = extract(a.pdf, a.out, a.prefix or a.pdf.stem, a.max_bytes)
    except (OSError, PDFError) as e:
        print(json.dumps({'pdf': str(a.pdf), 'errore': str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(outcome, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
