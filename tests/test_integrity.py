from integrity import compare_snapshots
import sys, subprocess, hashlib, json

def test_compare_snapshots_reports_all_statuses():
    baseline = {"same.txt": "a", "report.txt": "b", "old.txt": "c"}
    current = {"same.txt": "a", "report.txt": "d", "new.txt": "e"}

    assert compare_snapshots(baseline, current) == {
        "same.txt": "OK",
        "report.txt": "MODIFIED",
        "old.txt": "MISSING",
        "new.txt": "ADDED",
    }
    
def test_verify_returns_zero_for_matching_files(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "report.txt").write_text("Hello\n", encoding="utf-8")
    manifest = tmp_path / "baseline.json"
    
    snapshot = subprocess.run(
        [sys.executable, "integrity.py", "snapshot", str(folder), "--output", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert snapshot.returncode == 0, snapshot.stderr

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["report.txt: OK"]
    
def test_verify_returns_one_for_modified_file(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    (folder / "report.txt").write_text("Hello\n", encoding="utf-8")
    manifest = tmp_path / "baseline.json"
    
    snapshot = subprocess.run(
        [sys.executable, "integrity.py", "snapshot", str(folder), "--output", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert snapshot.returncode == 0, snapshot.stderr

    (folder / "report.txt").write_text("Goodbye\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stderr
    assert result.stdout.splitlines() == ["report.txt: MODIFIED"]
    
def test_verify_returns_two_for_missing_manifest(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    manifest = tmp_path / "missing.json"

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, result.stderr
    assert "Error:" in result.stderr
    
def test_verify_returns_two_for_invalid_json(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    manifest = tmp_path / "broken.json"
    manifest.write_text("{\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, result.stderr
    assert "Error:" in result.stderr
    
def test_verify_returns_two_for_non_object_json(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    manifest = tmp_path / "array.json"
    manifest.write_text("[1, 2, 3]\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, result.stderr
    assert "Manifest must be a JSON object." in result.stderr
    
def test_verify_returns_two_for_invalid_hash(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    manifest = tmp_path / "invalid.json"
    manifest.write_text('{"report.txt": "not-a-valid-hash"}\n', encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2, result.stderr
    assert "Invalid SHA-256 hash for 'report.txt'." in result.stderr
    
def test_verify_returns_zero_for_uppercase_hash(tmp_path):
    folder = tmp_path / "test_folder"
    folder.mkdir()
    report = folder / "report.txt"
    report.write_text("Hello\n", encoding="utf-8")
    uppercase_hash = hashlib.sha256(report.read_bytes()).hexdigest().upper()
    manifest = tmp_path / "uppercase.json"
    manifest.write_text(f'{{"report.txt": "{uppercase_hash}"}}\n', encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "integrity.py", "verify", str(folder), "--manifest", str(manifest)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["report.txt: OK"]