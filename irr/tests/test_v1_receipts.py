"""Freeze lock on the rubric v1 receipts. Rubric v2 files sit beside them with a -v2 suffix, so none of these change."""

import hashlib
from pathlib import Path

import pytest

IRR = Path(__file__).resolve().parents[1]
# sha256 of each v1 receipt as committed on 3 Dec 2026. A changed byte here means a v1 receipt moved.
V1 = {
    "rules/joseph-rule-set.md": "e9e5cefe69b2f10e08c62dee3b3649557bf3434e675f7915da4d8506482a73e4",
    "sample/packets.json": "a965389be15771cf1d902a7917938ec4bd77f6eef5408f832184d809ae20d0d8",
    "grades/rater-j.json": "608831c2b23a959826d11ea31a6655a39bae626e813901931260ef5de1d02586",
    "grades/rater-a.json": "3b7cd043890e0e6e517e65ffd9552519b6cd36e0da420766cbe60dae347173f7",
    "grades/rater-b.json": "636b50e89a58158fd9c90119dded5719e0cec0bb713da989e812b3b16b56bca9",
    "grades/joseph-spotcheck.md": "edb36a493333b9749c2b2f30ddc88f8de4a995e2c962e69ce5a13fad0749a395",
    "kappa/v1.log": "58ae5512fbc81dafbee84ce82b9c1448d17ce61d986553f9cd8ea9f7d33f2769",
}


@pytest.mark.parametrize("rel", sorted(V1))
def test_v1_receipt_is_byte_identical(rel):
    assert hashlib.sha256((IRR / rel).read_bytes()).hexdigest() == V1[rel], rel
