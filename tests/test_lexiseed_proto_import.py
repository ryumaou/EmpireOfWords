import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import lc
from build_language import generate_unique_roots
from import_lexiseed_proto import romanize_segment, source_data


class LexiseedImportTests(unittest.TestCase):
    def test_segment_mapping_and_source_scope(self):
        self.assertEqual(romanize_segment('aː2'), 'aa')
        self.assertEqual(romanize_segment('tʃ'), 'ch')
        self.assertEqual(romanize_segment('ʔ'), '')
        with self.assertRaises(ValueError):
            romanize_segment('unlisted')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.js'
            path.write_text(
                "export default { sources: [{url: 'https://example.org', licence: 'CC0'}],\n"
                "words: { water: {f: 'w aː t ə r'}, bird: {'f': 'p i tʃ'} },\n"
                "gaps: [], daughters: { Other: {water: 'd o n o t u s e'} } };\n",
                encoding='utf-8')
            forms, sources = source_data(path)
        self.assertEqual(forms, ['w aː t ə r', 'p i tʃ'])
        self.assertEqual(sources, [{'url': 'https://example.org', 'licence': 'CC0'}])

    def test_checked_in_corpora_match_manifest_and_generate_roots(self):
        manifest = json.loads((ROOT / 'data/lexiseed-proto-sources.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest), 13)
        for label, metadata in manifest.items():
            with self.subTest(label=label):
                path = ROOT / 'data' / f'lexiseed-{label}-romanized.txt'
                lines = path.read_text(encoding='utf-8').splitlines()
                self.assertEqual(len(lines[4:]), metadata['forms'])
                self.assertEqual(len(set(lines[4:])), metadata['distinct_ascii_forms'])
                self.assertTrue(all(word.isascii() and word.isalpha() for word in lines[4:]))
                roots = generate_unique_roots(lc, path, 4770, random.Random(37), 3, 10)
                self.assertEqual(len(roots), len(set(roots)))


if __name__ == '__main__':
    unittest.main()
