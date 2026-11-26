import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import lc
from build_language import generate_unique_roots
from curate_romanized_corpora import CORPORA, REPRESENTED_ARCHIVES, render


class RomanizedCorpusTests(unittest.TestCase):
    def test_every_archival_source_is_accounted_for(self):
        data_dir = ROOT / 'data'
        archives = {path.name for path in data_dir.iterdir()
                    if path.suffix.lower() == '.txt'
                    and not path.name.lower().endswith('-romanized.txt')}
        represented = set(REPRESENTED_ARCHIVES)
        for sources, _, _ in CORPORA.values():
            represented.update(sources)
        self.assertEqual(archives, represented)

    def test_curated_sources_can_supply_unique_roots(self):
        for language in CORPORA:
            with self.subTest(language=language):
                path = ROOT / 'data' / f'{language}-romanized.txt'
                self.assertEqual(path.read_text(encoding='utf-8'), render(language, ROOT / 'data'))
                roots = generate_unique_roots(lc, path, 1000, random.Random(37), 3, 10)
                self.assertEqual(len(roots), len(set(roots)))
                self.assertTrue(all(root.isascii() and root.isalpha() for root in roots))

    def test_historical_english_full_vocabulary_capacity(self):
        for language in ('old-english', 'middle-english'):
            with self.subTest(language=language):
                path = ROOT / 'data' / f'{language}-romanized.txt'
                roots = generate_unique_roots(lc, path, 4770, random.Random(12345), 4, 10)
                self.assertEqual(len(roots), len(set(roots)))


if __name__ == '__main__':
    unittest.main()
