import pytest

from clip_ledger.core import Ledger


@pytest.fixture()
def ledger(tmp_path):
    return Ledger(tmp_path / "test.db")


def test_below_threshold_earns_nothing(ledger):
    clip_id = ledger.add("GALA", "clip 1", status="submitted", views=134, cpm=5.0)
    clip = ledger.get(clip_id)
    assert clip.estimated_earnings == 0.0
    assert clip.views_to_threshold == 866


def test_above_threshold_earns_cpm(ledger):
    clip_id = ledger.add("LTK", "clip 2", status="approved", views=2500, cpm=4.0)
    assert ledger.get(clip_id).estimated_earnings == 10.0


def test_max_payout_cap(ledger):
    clip_id = ledger.add("X", "viral", status="approved", views=1_000_000,
                         cpm=5.0, max_payout=250.0)
    assert ledger.get(clip_id).estimated_earnings == 250.0


def test_summary_separates_expected_from_potential(ledger):
    ledger.add("A", "approved one", status="approved", views=2000, cpm=5.0)
    ledger.add("A", "still in review", status="submitted", views=2000, cpm=5.0)
    ledger.add("A", "rejected one", status="rejected", views=9000, cpm=5.0)
    summary = ledger.summary()
    assert summary["expected_payout"] == 10.0
    assert summary["potential_payout"] == 20.0
    assert summary["over_threshold"] == 3


def test_update_status_and_views(ledger):
    clip_id = ledger.add("A", "clip", status="draft")
    ledger.update(clip_id, status="posted", views=42)
    clip = ledger.get(clip_id)
    assert clip.status == "posted" and clip.views == 42


def test_bad_status_rejected(ledger):
    with pytest.raises(ValueError):
        ledger.add("A", "clip", status="rich")
