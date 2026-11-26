#!/usr/bin/env python3
"""Build compact, Latin-letter seed corpora from the repository's archival sources.

These are spelling-pattern inputs for lc.py, not verified dictionaries or
pronunciation transcriptions. Keep the source files untouched for older builds.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path

from lc import read_source_text


ROOT = Path(__file__).resolve().parent.parent
# The cap avoids long compounds being cut in the middle by the word generator.
# Sources remain separate so a mixed or historical spelling can be traced.
CORPORA = {
    'arabic': (('arabic-f.txt', 'arabic-m.txt', 'arabic-s.txt'), 10, 'Arabic name patterns'),
    'assyrian': (('assyrian.txt',), 12, 'Historical Assyrian name patterns'),
    'egyptian': (('egyptian.txt',), 10, 'Historical Egyptian transcription patterns'),
    'hindi': (('hindi-f.txt', 'hindi-m.txt'), 11, 'Hindi and Sanskrit-derived name patterns'),
    'indonesian': (('indonesian.txt',), 10, 'Indonesian word patterns'),
    'jaqaru': (('jaqaru.txt',), 12, 'Jaqaru source spelling patterns'),
    'kakadu': (('kakadu.txt',), 12, 'Archival Kakadu name patterns'),
    'malay': (('malay.txt',), 10, 'Malay word patterns'),
    'maori': (('maori.txt',), 12, 'Maori name and word patterns'),
    'mongolian': (('mongolian-sanitized2.txt',), 11, 'Mongolian spelling patterns'),
    'old-english': (('old-english-source.txt',), 12, 'Old English historical spelling patterns'),
    'middle-english': (('mid-english.txt', 'middle-english-source.txt'), 12,
                       'Middle English historical spelling patterns'),
    'sumerian': (('sumerian.txt',), 10, 'Historical Sumerian transcription patterns'),
    'swahili': (('swahili.txt',), 11, 'Swahili word patterns'),
    'tamil': (('tamil.txt',), 12, 'Tamil Latin transcription patterns'),
    'thai': (('thai-f.txt', 'thai-m.txt'), 11, 'Thai name patterns'),
    'turkish': (('turkish.txt',), 11, 'Turkish ASCII spelling patterns'),
}

# Merge name lists that share a source label. Keep numbered and named
# worldbuilding variants separate: their differences are useful source choices.
OTHER_GROUPS = {
    'albanian': ('albanian.txt',),
    'basque': ('basque.txt', 'basque-f.txt', 'basque-m.txt'),
    'celtic': ('celtic-f.txt', 'celtic-m.txt'),
    'english': ('english.txt', 'english-f.txt', 'english-m.txt', 'english-s.txt'),
    'greek': ('greek-f.txt', 'greek-m.txt'),
    'italian': ('italian.txt',),
    'latvian': ('latvian-f.txt', 'latvian-m.txt'),
    'mgreek': ('mgreek-f.txt', 'mgreek-m.txt', 'mgreek-s.txt'),
    'spanish': ('spanish-f.txt', 'spanish-m.txt', 'spanish-s.txt'),
    'viking': ('viking-f.txt', 'viking-m.txt'),
}
for label, sources in OTHER_GROUPS.items():
    CORPORA[label] = (sources, 12, f'{label.title()} source spelling patterns')

# These archived variants already have a manually curated successor or are
# alternate encodings of a source represented above.
REPRESENTED_ARCHIVES = {
    'chinese.txt', 'japanese-f.txt', 'japanese-m.txt',
    'tibetan.txt', 'tibetan-sanitizied.txt',
    'mongolian.txt', 'mongolian-sanitized.txt',
    # This file is a one- and two-vowel fragment list, not a word corpus.
    'rokuganiwords2.txt',
}


def add_remaining_sources() -> None:
    data_dir = ROOT / 'data'
    represented = set(REPRESENTED_ARCHIVES)
    for sources, _, _ in CORPORA.values():
        represented.update(sources)
    for path in sorted(data_dir.iterdir(), key=lambda p: p.name.lower()):
        if path.suffix.lower() != '.txt' or path.name.lower().endswith('-romanized.txt'):
            continue
        if path.name in represented:
            continue
        label = path.stem.lower()
        if label in CORPORA:
            raise ValueError(f'curated corpus name collision: {path.name}')
        CORPORA[label] = ((path.name,), 12, f'{path.stem} source spelling patterns')
        represented.add(path.name)


add_remaining_sources()

EXCLUDE = {
    'arabic': {'crear', 'cautir', 'vicr', 'subduer'},
    'assyrian': {'assyria', 'babylon', 'carchemixh', 'tigris', 'sidon', 'elam', 'urartu', 'nineveh'},
    'indonesian': {'aerogramme', 'kodak', 'tustel'},
    'maori': {'hawepootki'},
    'mongolian': {'amerikayin'},
    'turkish': {'adida'},
}


def normalize(language: str, piece: str) -> str:
    substitutions = {'ß': 'ss', 'æ': 'ae', 'œ': 'oe', 'ø': 'o',
                     'ð': 'th' if language == 'old-english' else 'd',
                     'þ': 'th', 'ł': 'l'}
    latin = unicodedata.normalize('NFKD', piece.lower()).translate(str.maketrans(substitutions))
    word = re.sub(r'[^a-z]', '', latin)
    if language == 'mongolian':
        # The archival text uses q/c from a written-Mongolian transliteration.
        # These substitutions make its spelling more approachable in English.
        word = word.replace('q', 'kh').replace('c', 'ch')
    elif language == 'sumerian':
        # The source uses sz for the sound usually written with s-caron.
        word = word.replace('sz', 'sh')
    return word


def curated_words(language: str, source_dir: Path) -> list[str]:
    sources, maximum, _ = CORPORA[language]
    words = set()
    for filename in sources:
        source = '\n'.join(line.split('#', 1)[0]
                           for line in read_source_text(source_dir / filename).splitlines())
        for piece in re.split(r'[\s-]+', source):
            word = normalize(language, piece)
            if (3 <= len(word) <= maximum and word not in EXCLUDE.get(language, set())
                    and not re.search(r'(.)\1{3}', word)):
                words.add(word)
    return sorted(words)


def render(language: str, source_dir: Path) -> str:
    sources, _, description = CORPORA[language]
    lines = [
        f'# {description}; Latin-letter seeds for lc.py, not a pronunciation guide.',
        '# Curated from: ' + ', '.join(sources),
        '# One word per line; punctuation, duplicates, and very long compounds removed.',
        *curated_words(language, source_dir),
    ]
    return '\n'.join(lines) + '\n'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='verify checked-in corpora match their sources')
    args = parser.parse_args(argv)
    source_dir = ROOT / 'data'
    mismatches = []
    for language in CORPORA:
        target = source_dir / f'{language}-romanized.txt'
        content = render(language, source_dir)
        if args.check:
            if not target.is_file() or target.read_text(encoding='utf-8') != content:
                mismatches.append(str(target))
        else:
            target.write_text(content, encoding='utf-8')
        print(f'{language}: {len(curated_words(language, source_dir))} words')
    if mismatches:
        parser.error('outdated corpora: ' + ', '.join(mismatches))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
