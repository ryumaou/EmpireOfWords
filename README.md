# Empire Of Words

A set of Python scripts that allow a technically literate worldbuilder to create languages and language families for imagined worlds.

Based, in part, on Perl scripts originally created by Chris Pound, with additional inspiration from other conlanging sources.

Empire Of Words generates a language from a source text and an English vocabulary list. The resulting package contains a dictionary, grammar, inflectional paradigms, examples, and reference files. You can then translate supported English sentences, expand the vocabulary, evolve daughter languages, and generate names without rebuilding the original language.

The scripts require Python 3 and no third-party packages. Run the commands below from the project root. They use forward slashes, which Python also accepts on Windows. Choose a new language name when building so you do not overwrite an existing package.

## Create a language

The source text supplies character patterns for new words; the vocabulary file supplies English concepts. `vocabulary/MagicVocabulary.txt` is an example vocabulary, and entries such as `dog:n`, `run:v`, and `red:adj` can be added to your own file. Use `--seed` to reproduce the same build from the same inputs.

```sh
python -B src/build_language.py --language-name MyLanguage --source data/magic.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family naturalistic --seed 12345
```

For Japanese, Mandarin, or Tibetan-inspired word shapes, select one of the curated Romanized sources:

```sh
python -B src/build_language.py --language-name JapaneseInspired --source data/japanese-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family japanese --max-root 9 --seed 12345
python -B src/build_language.py --language-name MandarinInspired --source data/mandarin-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family sino-tibetan --max-root 9 --seed 12345
python -B src/build_language.py --language-name TibetanInspired --source data/tibetan-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family sino-tibetan --max-root 9 --seed 12345
```

These sources use one short word per line so the character model learns word endings instead of joining phrases. The Japanese file uses plain-vowel Hepburn-style spelling; the Mandarin file uses tone-free Pinyin (and plain `u` where Pinyin uses `ü`); the Tibetan file uses an approximate spoken-style spelling rather than written Tibetan transliteration. `--max-root 9` reduces mid-word truncation, especially for Japanese and Tibetan. The generator still works character by character, so it cannot enforce syllable structure, Mandarin tones, or exact pronunciation. The older `japanese-m.txt`, `japanese-f.txt`, `chinese.txt`, and `tibetan-sanitizied.txt` remain available for existing builds.

Other real-world sources have curated `data/<name>-romanized.txt` alternatives for Arabic, Assyrian, Egyptian, Hindi, Indonesian, Jaqaru, Kakadu, Malay, Maori, Mongolian, Sumerian, Swahili, Tamil, Thai, and Turkish. Use them in the same way, for example:

```sh
python -B src/build_language.py --language-name SwahiliInspired --source data/swahili-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --max-root 10 --seed 12345
python -B src/curate_romanized_corpora.py --check
```

These files retain short, distinct Latin-letter words from the archived inputs and remove punctuation, duplicates, obvious intrusions, and long joined forms. The curation script can regenerate them from the original files. The Assyrian, Egyptian, Sumerian, and Kakadu sources contain historical transcriptions or name lists; treat their output as broad inspiration, not a reconstruction of speech. The two-character generator can still produce unattested word shapes.

The remaining European and invented-world sources also have curated alternatives. For example, use `data/basque-romanized.txt`, `data/dwarvish2-romanized.txt`, or `data/palanisource-romanized.txt` with `--source` and `--max-root 10`. Numbered and named variants remain separate; related male/female name lists are combined. The script normalizes accented Latin vowels before filtering, which matters for `PalaniSource.txt`. Its `--check` mode verifies all generated alternatives against the archived inputs. `rokuganiwords2.txt` is the sole exception: it contains only one- and two-vowel fragments, so use `data/rokuganiwords-romanized.txt` for that source family.

For historical English-inspired roots, choose Old English or Middle English explicitly:

```sh
python -B src/build_language.py --language-name OldEnglishInspired --source data/old-english-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family germanic --min-root 4 --max-root 10 --seed 12345
python -B src/build_language.py --language-name MiddleEnglishInspired --source data/middle-english-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family germanic --min-root 4 --max-root 10 --seed 12345
```

The Old English source selects historical forms from [Beowulf](https://heorot.dk/beowulf-rede-text.html) and checks spelling against [St Andrews' Old English vocabulary](https://www.st-andrews.ac.uk/~cr30/vocabulary/index.htm); the curation converts `þ` and `ð` to `th`, `æ` to `ae`, and removes vowel accents for ASCII generation. The Middle English source combines the archived Chaucer-based `mid-english.txt` with forms from the public-domain [Piers Plowman prologue](https://en.wikisource.org/wiki/Piers_Ploughman_(Wright)/Prologue). These are spelling-pattern sources, not reconstructions of historical pronunciation.

The `data/lexiseed-*-romanized.txt` files convert all 13 lexicons from the sibling `lexiseed-main/src/data/proto` directory (excluding its registry `index.js`). Each corpus uses only ancestor `words[*].f` forms; gaps, affixes, and daughter validation forms are not mixed into the word source. For example:

```sh
python -B src/build_language.py --language-name JaponicAncestorInspired --source data/lexiseed-protojaponic-romanized.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-family japanese --max-root 10 --seed 12345
python -B src/import_lexiseed_proto.py --source-dir ../lexiseed-main/src/data/proto --check
```

The conversion maps source sound segments to approximate ASCII spellings, doubles long vowels, and drops stress and tone. See `src/import_lexiseed_proto.py` for the exact mapping and `data/lexiseed-proto-sources.json` for each source module's hash, cited URLs, and licences. These corpora supply word-shape inspiration, not exact historical pronunciations.

The package is written to `output/MyLanguage/`. Select a grammar profile with `--grammar-family` or override individual choices such as `--word-order SOV`, `--cases 5`, and `--morphophonemics none`. Run `python -B src/build_language.py --help` for all options.

To include another vocabulary file or seed words needed by a sentence collection during creation:

```sh
python -B src/build_language.py --language-name MyLanguageWithExtras --source data/magic.txt --vocabulary vocabulary/MagicVocabulary.txt --supplemental-vocabulary vocabulary/extra_words_example.txt --translations translations/sentences_default.txt --seed 12345
```

To build a different language with the same grammar, use the first package's `grammar.json`:

```sh
python -B src/build_language.py --language-name RelatedLanguage --source data/magic.txt --vocabulary vocabulary/MagicVocabulary.txt --grammar-file output/MyLanguage/grammar.json --seed 54321
```

## Translate English

Translate a single sentence or a text file using an existing package:

```sh
python -B src/translate.py --language output/MyLanguage --sentence "The dog sees the cat."
python -B src/translate.py --language output/MyLanguage --input translations/sentences_default.txt --diagnostics
```

Batch output is written under `output/MyLanguage/translations/` by default. Diagnostics show completed, partial, unsupported, and missing-vocabulary cases. The translator reports constructions it cannot safely express; it does not guarantee correct translation of arbitrary English.

## Expand vocabulary

Create a UTF-8 text file with one independent `gloss:pos` entry per line, such as `robin:n` or `wander:v`, then add its roots to an existing language:

```sh
python -B src/add_words.py --language output/MyLanguage --words vocabulary/my_words.txt --seed 67890
```

Existing words and grammar are preserved. The package records the additions and keeps a backup of its previous `language.json`. For derived entries, edit a vocabulary definition and build a new language.

## Validate and compare languages

Validate a package, optionally against an English sentence file:

```sh
python -B src/validate_language.py --language output/MyLanguage
python -B src/validate_language.py --language output/MyLanguage --translations translations/sentences_default.txt
```

Compare generated packages and their grammar behavior:

```sh
python -B src/audit_languages.py --languages output/MyLanguage output/RelatedLanguage --output language_audit
```

## Create a language family

Evolve a daughter language from an existing package. The daughter records inherited forms, sound changes, lexical innovations, and its parent language.

```sh
python -B src/generate_daughter.py --parent output/MyLanguage --language-name DaughterLanguage --profile balanced --seed 24680
```

Profiles are `conservative`, `balanced`, and `divergent`. You can also set `--sound-rules`, `--lexical-replacement`, and `--grammar-drift`. Generate multiple daughters from one parent to create branches.

To borrow words from a neighboring language package:

```sh
python -B src/generate_daughter.py --parent output/MyLanguage --neighbor output/RelatedLanguage --borrowing-rate 0.05 --language-name ContactDaughter --seed 24680
```

Repeat `--neighbor` to offer several donors. The borrowing rate is a fraction of roots left after local lexical replacement; borrowing requires an exact English gloss and part-of-speech match in a neighbor. The actual count can be lower when no donor matches or every adapted form collides with an existing word. Available donors are chosen with the seed. New loans receive simple spelling repairs for letters absent from the inherited daughter vocabulary, then words derived from changed roots are rebuilt. `lineage.csv` records the donor language, original donor form, and donor package hash. If no neighbor or borrowing rate is supplied, no loans are added.

## Generate names

Personal names follow the language's word shapes. Family and clan names combine concepts from `vocabulary/NamingVocabulary.txt` using the language's actual words. Full names combine both.

```sh
python -B src/generate_names.py --language output/MyLanguage --mode personal --count 50 --seed 12345
python -B src/generate_names.py --language output/MyLanguage --mode family --naming-vocabulary vocabulary/NamingVocabulary.txt --count 50 --seed 12345
python -B src/generate_names.py --language output/MyLanguage --mode full --count 25 --seed 12345
```

Results are written under `output/MyLanguage/names/` by default.

## Check the installation

```sh
python -B src/verify_install.py
python -B -m unittest discover -s tests -q
```
