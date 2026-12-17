"""Every made-up sample trade gets the verdict we expect."""

import pytest

from tradeguard.demo import SAMPLES, run_sample


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["name"] for s in SAMPLES])
def test_sample_gets_its_expected_verdict(sample, tmp_path):
    assert run_sample(sample, tmp_path)["verdict"] == sample["expected_verdict"]


def test_samples_cover_every_verdict():
    assert {s["expected_verdict"] for s in SAMPLES} == {"OK", "Warning", "Breaks a rule"}
