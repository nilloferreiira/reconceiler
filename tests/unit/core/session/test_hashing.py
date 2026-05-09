import os
import time

import pytest

from reconciler.core.session.hashing import compute_file_hash


class TestComputeFileHash:
    def test_returns_file_hash(self, tmp_path):
        f = tmp_path / "file.txt"
        f.write_bytes(b"hello")
        result = compute_file_hash(f)
        assert result.value  # non-empty hex string

    def test_deterministic_same_content(self, tmp_path):
        f = tmp_path / "file.txt"
        f.write_bytes(b"same content")
        h1 = compute_file_hash(f)
        h2 = compute_file_hash(f)
        assert h1 == h2

    def test_different_content_produces_different_hash(self, tmp_path):
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_bytes(b"content A")
        f2.write_bytes(b"content B")
        assert compute_file_hash(f1) != compute_file_hash(f2)

    def test_single_byte_change_changes_hash(self, tmp_path):
        f = tmp_path / "file.bin"
        data = bytearray(1000)
        f.write_bytes(bytes(data))
        h1 = compute_file_hash(f)

        data[500] = 0xFF
        f.write_bytes(bytes(data))
        h2 = compute_file_hash(f)

        assert h1 != h2

    def test_raises_file_not_found(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            compute_file_hash(tmp_path / "nonexistent.txt")

    def test_hash_is_hex_string(self, tmp_path):
        f = tmp_path / "f.bin"
        f.write_bytes(b"data")
        h = compute_file_hash(f)
        int(h.value, 16)  # must be valid hex — raises ValueError if not

    @pytest.mark.slow
    def test_large_file_under_one_second(self, tmp_path):
        f = tmp_path / "big.bin"
        f.write_bytes(os.urandom(50 * 1024 * 1024))  # 50 MB
        start = time.monotonic()
        compute_file_hash(f)
        elapsed = time.monotonic() - start
        assert elapsed < 1.0, f"Hashing took {elapsed:.2f}s (limit: 1s)"
