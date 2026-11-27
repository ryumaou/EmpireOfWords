#!/usr/bin/env python3
"""Convert Lexiseed proto lexicons to ASCII word-shape corpora for Empire of Words.

Only the ancestor forms in words[*].f are used. Stress, tone, vowel length,
and some contrasts are approximated or lost in the ASCII spelling.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SEGMENTS = {
    'p': 'p', 'b': 'b', 't': 't', 'd': 'd', 'k': 'k', 'g': 'g',
    'q': 'q', 'ʔ': '', 'ʈ': 't', 'ɖ': 'd', 'c': 'ky', 'ɟ': 'gy',
    'pʰ': 'ph', 'tʰ': 'th', 'kʰ': 'kh', 'bʱ': 'bh', 'dʱ': 'dh',
    'ɡʱ': 'gh', 'tʼ': 't', 'kʼ': 'k', 'tˤ': 't', 'dˤ': 'd',
    'sˤ': 's', 'tʲ': 'ty', 'dʲ': 'dy', 'ᵐb': 'mb', 'ⁿd': 'nd',
    'ᵑɡ': 'ng', 'ts': 'ts', 'dz': 'dz', 'tʃ': 'ch', 'dʒ': 'j',
    'tɕ': 'ch', 'dʑ': 'j', 'tʂ': 'ch', 'tɬ': 'tl',
    'ɸ': 'f', 'f': 'f', 'v': 'v', 'β': 'v', 'θ': 'th', 'ð': 'dh',
    's': 's', 'z': 'z', 'ʃ': 'sh', 'ʒ': 'zh', 'ɕ': 'sh',
    'ʑ': 'zh', 'ʂ': 'sh', 'ç': 'hy', 'x': 'kh', 'ɣ': 'gh',
    'χ': 'kh', 'ʁ': 'r', 'ħ': 'h', 'ʕ': 'h', 'h': 'h',
    'ɬ': 'lh', 'sʲ': 'sy', 'm': 'm', 'n': 'n', 'ɲ': 'ny',
    'ŋ': 'ng', 'ɳ': 'n', 'nʲ': 'ny', 'l': 'l', 'ʎ': 'ly',
    'lʲ': 'ly', 'ɫ': 'l', 'r': 'r', 'ɾ': 'r', 'rʲ': 'ry',
    'ɻ': 'r', 'j': 'y', 'w': 'w',
    'i': 'i', 'y': 'ue', 'ɨ': 'i', 'ɯ': 'u', 'u': 'u',
    'e': 'e', 'ø': 'oe', 'ə': 'e', 'o': 'o', 'ɤ': 'o',
    'ɛ': 'e', 'ɔ': 'o', 'æ': 'ae', 'a': 'a', 'ɑ': 'a',
    'ẽ': 'en', 'õ': 'on',
}

FIELD = r'["\']?{}["\']?\s*:\s*(["\'])(.*?)\1'
WORDS_START = re.compile(r'(?m)^\s*["\']?words["\']?\s*:\s*\{')
GAPS_START = re.compile(r'(?m)^\s*["\']?gaps["\']?\s*:')


def quoted_values(text: str, key: str) -> list[str]:
    return [match.group(2) for match in re.finditer(FIELD.format(key), text, re.S)]


def source_data(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    text = path.read_text(encoding='utf-8')
    start = WORDS_START.search(text)
    end = GAPS_START.search(text)
    if not start or not end or end.start() <= start.end():
        raise ValueError(f'{path.name}: expected words before gaps')
    forms = quoted_values(text[start.end():end.start()], 'f')
    if not forms:
        raise ValueError(f'{path.name}: no ancestor forms')
    urls = quoted_values(text[:start.start()], 'url')
    licences = quoted_values(text[:start.start()], 'licence')
    if len(urls) != len(licences):
        raise ValueError(f'{path.name}: source URL/licence counts differ')
    return forms, [{'url': url, 'licence': licence}
                   for url, licence in zip(urls, licences)]


def romanize_segment(segment: str) -> str:
    match = re.fullmatch(r'(.+?)(ː)?([1-4])?', segment)
    if not match or match.group(1) not in SEGMENTS:
        raise ValueError(f'unknown source segment: {segment!r}')
    spelling = SEGMENTS[match.group(1)]
    if match.group(2) and spelling:
        spelling += spelling[-1]
    return spelling


def romanize_form(form: str) -> str:
    word = ''.join(romanize_segment(segment) for segment in form.split())
    if not word or not re.fullmatch(r'[a-z]+', word):
        raise ValueError(f'form cannot be rendered as ASCII letters: {form!r}')
    return word


def convert(source_dir: Path) -> tuple[dict[str, str], dict[str, object]]:
    outputs = {}
    provenance = {}
    for path in sorted(source_dir.glob('*.js')):
        if path.name == 'index.js':
            continue
        forms, sources = source_data(path)
        words = [romanize_form(form) for form in forms]
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        name = f'lexiseed-{path.stem}-romanized.txt'
        outputs[name] = '\n'.join([
            f'# Approximate ASCII forms converted from lexiseed-main/src/data/proto/{path.name}.',
            f'# Source SHA-256: {sha256}',
            '# Ancestor words[*].f only; stress/tone lost, vowel length shown by a doubled final letter.',
            '# Segment substitutions and source licences: see src/import_lexiseed_proto.py and data/lexiseed-proto-sources.json.',
            *words,
            '',
        ])
        provenance[path.stem] = {
            'module': f'lexiseed-main/src/data/proto/{path.name}',
            'sha256': sha256,
            'forms': len(forms),
            'distinct_ascii_forms': len(set(words)),
            'sources': sources,
        }
    if not outputs:
        raise ValueError(f'no proto .js modules found in {source_dir}')
    return outputs, provenance


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', required=True, type=Path,
                        help='lexiseed-main/src/data/proto directory')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'data')
    parser.add_argument('--check', action='store_true', help='verify existing outputs')
    args = parser.parse_args(argv)
    outputs, provenance = convert(args.source_dir)
    outputs['lexiseed-proto-sources.json'] = json.dumps(
        provenance, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    if not args.check:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    mismatches = []
    for name, content in outputs.items():
        target = args.output_dir / name
        if args.check:
            if not target.is_file() or target.read_text(encoding='utf-8') != content:
                mismatches.append(name)
        else:
            target.write_text(content, encoding='utf-8')
    if mismatches:
        parser.error('outdated outputs: ' + ', '.join(mismatches))
    print(f'{len(provenance)} lexicons, {sum(item["forms"] for item in provenance.values())} ancestor forms')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
