import csv
import contextlib
import io
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from build_language import Affix, Entry, EntryKey
from generate_daughter import main
from grammar_engine import generate_grammar, write_package


class DaughterBorrowingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        pool = [a + b + c for a in 'bdfgklmnprst' for b in 'aeiou' for c in 'klmnrs']
        self.grammar = generate_grammar(pool, random.Random(17), 'japanese')
        self.entries = [
            Entry(EntryKey('stone', 'n'), None, 1),
            Entry(EntryKey('river', 'n'), None, 2),
            Entry(EntryKey('stony', 'adj'), 'stone:n-NOM', 3),
        ]
        affixes = {'NOM': Affix('NOM', 'suffix', 'mi', 'test')}
        write_package(self.root / 'parent', 'Parent', self.grammar, self.entries,
                      {self.entries[0].key: 'luma', self.entries[1].key: 'korsa',
                       self.entries[2].key: 'lumami'}, affixes, 1)
        write_package(self.root / 'neighbor', 'Neighbor', self.grammar, self.entries,
                      {self.entries[0].key: 'qava', self.entries[1].key: 'xelu',
                       self.entries[2].key: 'qavami'}, affixes, 2)

    def daughter(self, name, parent='parent', rate='1'):
        with contextlib.redirect_stdout(io.StringIO()):
            main(['--parent', str(self.root / parent), '--neighbor', str(self.root / 'neighbor'),
                  '--borrowing-rate', rate, '--language-name', name,
                  '--output', str(self.root / name), '--seed', '42',
                  '--sound-rules', '0', '--lexical-replacement', '0', '--grammar-drift', '0'])
        data = json.loads((self.root / name / 'language.json').read_text(encoding='utf-8'))
        with (self.root / name / 'lineage.csv').open(encoding='utf-8', newline='') as file:
            rows = {row['English']: row for row in csv.DictReader(file)}
        return data, rows

    def test_borrowing_adapts_roots_and_rebuilds_derivatives(self):
        data, rows = self.daughter('daughter')
        forms = {item['gloss']: item['form'] for item in data['lexicon']}
        self.assertEqual(forms, {'stone': 'kava', 'river': 'selu', 'stony': 'kavami'})
        self.assertEqual(rows['stone']['Status'], 'borrowed')
        self.assertEqual(rows['stone']['Donor Language'], 'Neighbor')
        self.assertEqual(rows['stone']['Donor Form'], 'qava')
        self.assertEqual(rows['stone']['Donor SHA256'], data['lineage']['neighbors'][0]['sha256'])
        self.assertEqual(rows['stony']['Status'], 'inherited')
        self.assertIn('derived from changed root', rows['stony']['Changes'])
        self.assertEqual(data['lineage']['borrowed_roots'], 2)

    def test_repeatability_and_second_generation_ancestry(self):
        first, rows = self.daughter('first')
        second, _ = self.daughter('second')
        self.assertEqual([x['form'] for x in first['lexicon']],
                         [x['form'] for x in second['lexicon']])
        with contextlib.redirect_stdout(io.StringIO()):
            main(['--parent', str(self.root / 'first'), '--language-name', 'grandchild',
                  '--output', str(self.root / 'grandchild'), '--seed', '43',
                  '--sound-rules', '0', '--lexical-replacement', '0', '--grammar-drift', '0'])
        with (self.root / 'grandchild' / 'lineage.csv').open(encoding='utf-8', newline='') as file:
            grandchild = {row['English']: row for row in csv.DictReader(file)}
        self.assertEqual(grandchild['stone']['Status'], 'inherited')
        self.assertEqual(grandchild['stone']['Origin Language'], 'Neighbor')
        self.assertEqual(grandchild['stone']['Donor Form'], rows['stone']['Donor Form'])

    def test_zero_rate_preserves_inherited_forms(self):
        data, rows = self.daughter('no_loans', rate='0')
        self.assertEqual(data['lineage']['borrowed_roots'], 0)
        self.assertEqual(rows['stone']['Status'], 'inherited')
        self.assertEqual(next(x['form'] for x in data['lexicon'] if x['gloss'] == 'stony'), 'lumami')

    def test_multiple_neighbors_supply_distinct_concepts(self):
        write_package(self.root / 'stone_neighbor', 'StoneNeighbor', self.grammar,
                      self.entries[:1], {self.entries[0].key: 'qava'}, {}, 3)
        write_package(self.root / 'river_neighbor', 'RiverNeighbor', self.grammar,
                      self.entries[1:2], {self.entries[1].key: 'xelu'}, {}, 4)
        with contextlib.redirect_stdout(io.StringIO()):
            main(['--parent', str(self.root / 'parent'),
                  '--neighbor', str(self.root / 'stone_neighbor'),
                  '--neighbor', str(self.root / 'river_neighbor'),
                  '--borrowing-rate', '1', '--language-name', 'mixed',
                  '--output', str(self.root / 'mixed'), '--seed', '42',
                  '--sound-rules', '0', '--lexical-replacement', '0', '--grammar-drift', '0'])
        with (self.root / 'mixed' / 'lineage.csv').open(encoding='utf-8', newline='') as file:
            rows = {row['English']: row for row in csv.DictReader(file)}
        self.assertEqual(rows['stone']['Donor Language'], 'StoneNeighbor')
        self.assertEqual(rows['river']['Donor Language'], 'RiverNeighbor')


if __name__ == '__main__':
    unittest.main()
