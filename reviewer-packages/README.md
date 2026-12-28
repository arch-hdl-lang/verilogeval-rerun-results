# VerilogEval v51 reviewer package

Browse the [results](task7a-verilogeval-v51-2026-09-18/10-results.md) and [tables](task7a-verilogeval-v51-2026-09-18/tables) here. The full package includes the raw outputs, frozen inputs and verification scripts. Some report links require the extracted package.

From the root of this branch, run the following in a fresh checkout with Python 3, shasum and unzip installed. The nine parts reconstruct the original ZIP. Extract it into a separate directory to keep the tracked files intact.

```sh
set -e
cd reviewer-packages
name=task7a-verilogeval-v51-2026-09-18
cat "$name".zip.part-0[0-8] > "$name.zip"
shasum -a 256 -c "$name.zip.sha256"
unzip -q "$name.zip" -d extracted
cd "extracted/$name"
python3 -B verify_package.py
```
