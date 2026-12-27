# muqarin

مقارن — مين نسخ من مين، في نص عربي أو كود.

A plagiarism checker for Arabic text and source code that runs entirely in the browser. Drop the submissions in, get a ranked list of which ones overlap, how much, and the exact passages they share. No upload, no account, no server.

![Comparing four Arabic submissions](screenshots/compare.png)

**Live:** https://mohaedgom3a09p-art.github.io/muqarin/

## The problem

A teaching assistant marking 60 submissions by eye catches the obvious copy and misses the one that changed a few words, reordered two sentences, or dropped the diacritics. The tools that do catch it are paid, upload student work to someone else's server, and mostly do not understand Arabic at all: to a byte comparison, `الشبكة` and `الشبكه` are different words, and `أحمد` and `احمد` are different names, so a copy that swaps one for the other scores zero.

The same is true of code. Rename `total` to `result`, `items` to `rows`, delete the comments, and a naive comparison sees a different program.

muqarin does the folding and the renaming before it compares anything.

## How it decides

1. **Normalise.** Arabic text is folded so that the same word written two ways becomes one token. Code has comments and docstrings removed, string literals and numbers replaced with markers, and identifiers renamed to `ID0`, `ID1`, ... in order of first appearance.
2. **Shingle.** The token stream is cut into overlapping windows of 3 tokens (4 for code). Each window is hashed with FNV-1a over its UTF-16 units.
3. **Winnow.** Only the minimum hash in each window of 3 is kept. This is the winnowing algorithm from Schleimer, Wilkerson and Aiken: it guarantees that any shared passage of 3 or more windows still produces a shared fingerprint, while throwing away most of them. A 4,000-word essay keeps a few hundred hashes instead of 4,000.
4. **Score.** Containment, not Jaccard: the share of the smaller document's fingerprints that appear in the larger one. A student who pastes a classmate's answer into a much longer essay still scores high, which Jaccard would hide.

| Containment | Label | What it means |
| --- | --- | --- |
| 95% and up | متطابق | identical after normalisation |
| 85% and up | شبه متطابق | same work, cosmetic edits |
| 60% and up | نسخ واضح | copied with additions or removals |
| 35% and up | فيه تشابه | shared source or a common template |
| 15% and up | تشابه بسيط | boilerplate, quotes, standard phrasing |
| below 15% | مستقل | no meaningful overlap |

## What the Arabic folding does

| Input | Folded to | Why |
| --- | --- | --- |
| `كِتَابٌ` | `كتاب` | diacritics removed |
| `كـــتاب` | `كتاب` | tatweel removed |
| `أ إ آ ٱ` | `ا` | alef forms unified |
| `ى` | `ي` | alef maqsura |
| `ة` | `ه` | teh marbuta |
| `ؤ` | `و` | hamza on waw |
| `ك` (Persian kaf) | `ك` | Persian kaf |
| `٣٢١` | `321` | Arabic-Indic digits |
| zero-width marks | removed | invisible characters that break matching |

Everything is lowercased afterwards, so `Hello` and `hello` are one token.

## The app

![The comparison screen](screenshots/home.png)

- Two modes: Arabic text, and code
- Drop files in or paste text; each document shows its token count
- `جرّب بمثال` loads four ready submissions, so the page can be tried before anything is uploaded
- Results are ranked by containment. Pairs above the threshold get a card with the passages they share, and the clean pairs collapse into a single line so the one that matters is not buried

## Code mode

![Comparing three Python submissions](screenshots/code.png)

`student_a.py` and `student_b.py` above are the same program with every variable renamed, and they score 100%. The third file is unrelated and scores 17%, which is the shared `def`, `for`, `return` skeleton.

The segmenter is a small state machine, not a set of regexes applied in sequence. It walks the source once and tracks whether it is inside code, a string literal, a line comment, a block comment, or a docstring, so `"http://example.com"` keeps its slashes and `#` inside a string does not start a comment. Only after that are string literals collapsed to `STR` and numbers to `NUM`.

## Two implementations, identical numbers

`similarity.js`, `fingerprint.js` and `normalize.js` are the browser build. `server/algorithm.py` is a port used by the CLI and the HTTP backend. They are not approximations of each other: the hash is FNV-1a over UTF-16 units in both, and the tests pin the same value (`hash_string("abc") == 440920331` in Python, `hashString("abc") == 440920331` in JavaScript). The same folder of submissions gives the same percentages from either one.

## The backend

The page needs no backend. The backend is for a whole class at once, or for a marking script.

```bash
python3 -m server.cli demo/text --mode text
python3 -m server.cli demo/code --mode code --json report.json
```

```
compared 4 documents, 6 pairs, 1 flagged

 81%  ahmed.txt                mahmoud.txt              نسخ واضح
        5 words: اساس الاتصال بين الاجهزه البروتوكول
        10 words: طريقه تبادل البيانات بين الطرفين وكل جهاز له عنوان خاص
```

`--mode auto` (the default) decides per file: `.py .js .mjs .ts .java .c .h .cpp .cs .php .rb .go .rs` are compared as code, `.txt .md .text` as text. `--mode code` forces every file through the code path, which is the wrong thing to do to a folder of essays, so it warns when it sees a file with no Latin identifiers.

| Endpoint | Method | Body | Returns |
| --- | --- | --- | --- |
| `/health` | GET | none | `{"ok": true, "version": "1.0.0"}` |
| `/compare` | POST | `{"mode": "text"\|"code", "documents": [{"name": "...", "text": "..."}]}` | every pair with `containment`, `jaccard`, `shared`, `band`, `label` |
| `/compare-files` | POST | multipart, `files` (2 or more), `mode` | same, names taken from the uploads |

```bash
python3 -m server.app
curl -s localhost:8100/compare -H 'content-type: application/json' \
  -d '{"mode":"text","documents":[{"name":"a","text":"الشبكات أساس الاتصال"},{"name":"b","text":"الشبكات اساس الاتصال"}]}'
```

Limits: 200 documents per request, 400,000 characters per document, 32 MB per upload.

### What hosting it needs

- **The page:** nothing. Static files, GitHub Pages, no build step, no keys.
- **The CLI:** Python 3.9 or newer. Standard library only.
- **The HTTP API:** Python 3.9+, `pip install -r server/requirements.txt` (Flask), then `python3 -m server.app`. It listens on `127.0.0.1:8100` by default and reads `HOST` and `PORT` from the environment. It keeps no state, writes no files, and needs no database, so any container host that runs `pip install` and one process works: Render, Railway, Fly.io, a VPS behind nginx. On a host that sleeps idle apps the first request after a sleep takes a few seconds to wake.

## Tests

```bash
node --test tests/          # 23 tests
python3 -m unittest discover -s server/tests    # 55 tests
```

The JavaScript suite covers folding, shingling, winnowing, containment, verdict bands and matched passages. The Python suite adds the CLI loader, the Flask endpoints, and the cross-language hash pin.

## Known limits

- **Paraphrase in the student's own words is not caught.** Folding handles spelling variation, not a rewritten sentence. A paragraph reworded with synonyms will score low, and that is by design: the tool reports shared text, not shared ideas.
- **Translation and manual restructuring** defeat it for the same reason.
- **Very short submissions** (under about 20 words) produce too few fingerprints to be meaningful. Two 10-word answers can score 0% or 100% on almost nothing.
- **`#` in C and shell sources** is treated as a comment marker, so `#include` and `#define` lines are stripped. They are boilerplate anyway, but a file made mostly of macros will compare thin.
- **Regex literals in JavaScript** are tokenised as punctuation, not parsed, so a regex containing `//` can swallow the rest of its line.
- **The threshold bands are judgement calls**, tuned on a few dozen samples of Arabic coursework. A department with a different house style should look at the 15% line, which is where shared boilerplate usually sits.
- **The browser build compares what you drop in, and nothing else.** It does not search the web for the source, and it cannot check against last year's cohort unless you add those files to the pile.

## Licence

MIT. See [LICENSE](LICENSE).
