"""Tests for cookie decryption helpers used by the Brave/Chromium importer."""
import hashlib
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "files"))

from cryptography.hazmat.primitives import padding  # noqa: E402
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402

from bunbungo_import import SAMESITE, SOURCES, _decrypt, _derive  # noqa: E402


def encrypt_v10(plaintext, key, prefix=b"v10"):
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    encryptor = Cipher(algorithms.AES(key), modes.CBC(b" " * 16)).encryptor()
    return prefix + encryptor.update(padded) + encryptor.finalize()


class ImportCryptoTestCase(unittest.TestCase):
    def test_sources_and_samesite(self):
        self.assertEqual(set(SOURCES), {"brave", "chromium"})
        self.assertEqual(len(SAMESITE), 3)

    def test_derive_v10_key(self):
        key = _derive(b"peanuts")
        self.assertEqual(len(key), 16)
        expected = hashlib.pbkdf2_hmac("sha1", b"peanuts", b"saltysalt", 1, 16)
        self.assertEqual(key, expected)
        self.assertNotEqual(_derive(b"other"), key)

    def test_decrypt_v10_plain(self):
        key = _derive(b"peanuts")
        blob = encrypt_v10(b"session-value", key)
        self.assertEqual(_decrypt(blob, {b"v10": key}, "example.com"), b"session-value")

    def test_decrypt_v11_with_host_hash_prefix(self):
        key = _derive(b"keyring-secret")
        host = "example.com"
        plaintext = hashlib.sha256(host.encode()).digest() + b"cookie-value"
        blob = encrypt_v10(plaintext, key, prefix=b"v11")
        self.assertEqual(_decrypt(blob, {b"v11": key}, host), b"cookie-value")

    def test_decrypt_wrong_key_and_unknown_prefix(self):
        key = _derive(b"peanuts")
        blob = encrypt_v10(b"value", key)
        self.assertIsNone(_decrypt(blob, {b"v10": _derive(b"wrong")}, "example.com"))
        self.assertIsNone(_decrypt(b"v12" + blob[3:], {b"v10": key}, "example.com"))
        self.assertIsNone(_decrypt(b"v10" + b"\x00" * 16, {b"v10": key}, "example.com"))

    def test_decrypt_ignores_unregistered_prefix(self):
        key = _derive(b"peanuts")
        blob = encrypt_v10(b"value", key)
        self.assertIsNone(_decrypt(b"v09" + blob[3:], {b"v10": key}, "example.com"))


if __name__ == "__main__":
    unittest.main()
