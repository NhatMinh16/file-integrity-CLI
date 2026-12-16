# File Integrity CLI

File Integrity CLI is a Python command-line tool that detects changes in a
directory. It saves the relative path and SHA-256 hash of each file in a JSON
manifest, then compares that manifest with the directory's current state.

The project was inspired by a file recovery exercise at DWIL, where I used
SHA-256 to check whether a recovered file matched the original.

## Quick start

From the repository root, create a baseline and verify the demo files:

```bash
python3 integrity.py snapshot demo/files --output baseline-demo.json
python3 integrity.py verify demo/files --manifest baseline-demo.json
```

Expected output from `verify`:

```text
notes/todo.txt: OK
report.txt: OK
```

Keep the manifest outside the directory being scanned. Here,
`baseline-demo.json` is saved at the repository root, outside `demo/files/`.

## Try detecting a change

Run these commands in Bash or WSL. They use a temporary copy of the demo files.

```bash
demo_dir=$(mktemp -d)
cp -r demo/files "$demo_dir/files"

python3 integrity.py snapshot "$demo_dir/files" --output "$demo_dir/baseline.json"
printf '\nChanged for testing\n' >> "$demo_dir/files/report.txt"
python3 integrity.py verify "$demo_dir/files" --manifest "$demo_dir/baseline.json"
echo $?
```

Expected output after running `verify` and `echo $?`:

```text
notes/todo.txt: OK
report.txt: MODIFIED
1
```

## Verification results

| Status | Meaning |
| --- | --- |
| `OK` | The relative path and content hash match the baseline. |
| `MODIFIED` | The relative path matches, and the content hash differs. |
| `MISSING` | The path exists in the baseline and is absent from the current scan. |
| `ADDED` | The path exists in the current scan and is absent from the baseline. |

`verify` compares files by relative path. Renaming a file reports the old path
as `MISSING` and the new path as `ADDED`.

### Exit codes

| Code | Meaning |
| --- | --- |
| `0` | All files match the baseline. |
| `1` | Verification completed and found differences. |
| `2` | Verification could not complete, for example because the manifest was missing or invalid. |

## Run the tests

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub Actions runs the test suite on pushes and pull requests.
