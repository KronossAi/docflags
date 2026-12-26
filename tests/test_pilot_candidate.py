"""Pilot rejects unverified distributions before running any installer."""
from pathlib import Path
import hashlib
import tempfile
import unittest
from unittest.mock import patch
from tools.pilot_candidate import pilot,STABLE_SHA

class PilotVerificationTests(unittest.TestCase):
    def test_digest_version_and_official_stable_identity_are_required(self):
        with tempfile.TemporaryDirectory() as work,patch('tools.pilot_candidate.venv.EnvBuilder') as builder:
            stable=Path(work)/'docflags-1.4.0-py3-none-any.whl';stable.write_bytes(b'not a reviewed wheel')
            actual=hashlib.sha256(stable.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):pilot(stable,STABLE_SHA,'stable')
            with self.assertRaisesRegex(ValueError,'official released wheel digest'):pilot(stable,actual,'stable')
            with self.assertRaisesRegex(ValueError,'wrong wheel version'):pilot(stable,actual,'candidate')
            candidate=Path(work)/'docflags-1.5.0-py3-none-any.whl';candidate.write_bytes(b'no')
            with self.assertRaisesRegex(ValueError,'exact lowercase hex'):pilot(candidate,'bad','candidate')
            with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):pilot(candidate,actual,'candidate')
            builder.assert_not_called()

if __name__=='__main__':unittest.main()
