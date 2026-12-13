"""Compatibility for CSS hexadecimal alpha colours in SVG gradient stops."""

import gzip
import io
import re

# Match complete tags, skipping comments, CDATA and processing instructions.
_TAG = re.compile(rb'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|<(?:[^<>"\']|"[^"]*"|\'[^\']*\')*>', re.S)
_STOP = re.compile(rb'<(?:[\w.-]+:)?stop(?=[\s/>])')
_ATTR = re.compile(rb'([^\s=<>/]+)(\s*=\s*)(["\'])(.*?)\3', re.S)
_HEX = re.compile(rb'#[0-9a-fA-F]{8}')


def _normalize_stop(match):
    tag = match.group()
    if not _STOP.match(tag):
        return tag

    def replace(attribute):
        name, equals, quote, value = attribute.groups()
        if name != b'stop-color' or not _HEX.fullmatch(value.strip()):
            return attribute.group()
        r, g, b, a = bytes.fromhex(value.strip()[1:].decode('ascii'))
        rgba = f'rgba({r},{g},{b},{a / 255:.16g})'.encode('ascii')
        return name + equals + quote + rgba + quote

    return _ATTR.sub(replace, tag)


def normalize_svg(file_obj):
    """Normalize gradient stop attributes, preserving the original base URL."""
    data = file_obj.read()
    if data.startswith(b'\x1f\x8b'):
        data = gzip.decompress(data)
    if b'stop-color' in data:
        data = _TAG.sub(_normalize_stop, data)
    result = io.BytesIO(data)
    if hasattr(file_obj, 'name'):
        result.name = file_obj.name
    return result
