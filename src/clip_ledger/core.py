"""SQLite-backed ledger for pay-per-view clipping campaigns.

Clipping platforms pay per 1,000 eligible views, usually only after a clip
crosses a view threshold and passes review. This keeps every clip's state
(draft / posted / submitted / approved / paid / rejected) separate, so you
always know what is actually owed versus what is merely hoped for.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

STATUSES = ("draft", "posted", "submitted", "approved", "paid", "rejected")


@dataclass
class Clip:
    id: int
    campaign: str
    title: str
    url: str
    status: str
    views: int
    cpm: float          # dollars paid per 1,000 eligible views
    threshold: int      # minimum views before payout counts
    max_payout: float   # per-clip cap, 0 = uncapped

    @property
    def eligible_views(self) -> int:
        return self.views if self.views >= self.threshold else 0

    @property
    def views_to_threshold(self) -> int:
        return max(0, self.threshold - self.views)

    @property
    def estimated_earnings(self) -> float:
        amount = self.eligible_views / 1000.0 * self.cpm
        if self.max_payout > 0:
            amount = min(amount, self.max_payout)
        return round(amount, 2)


class Ledger:
    def __init__(self, db_path: str | Path = "clip-ledger.db"):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS clips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'draft',
                views INTEGER NOT NULL DEFAULT 0,
                cpm REAL NOT NULL DEFAULT 0,
                threshold INTEGER NOT NULL DEFAULT 1000,
                max_payout REAL NOT NULL DEFAULT 0
            )"""
        )
        self.conn.commit()

    def add(self, campaign, title, url="", status="draft", views=0,
            cpm=0.0, threshold=1000, max_payout=0.0) -> int:
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        cur = self.conn.execute(
            "INSERT INTO clips (campaign,title,url,status,views,cpm,threshold,max_payout)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (campaign, title, url, status, views, cpm, threshold, max_payout),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update(self, clip_id: int, *, status=None, views=None, url=None) -> None:
        if status is not None and status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        row = self.get(clip_id)
        self.conn.execute(
            "UPDATE clips SET status=?, views=?, url=? WHERE id=?",
            (
                status if status is not None else row.status,
                views if views is not None else row.views,
                url if url is not None else row.url,
                clip_id,
            ),
        )
        self.conn.commit()

    def get(self, clip_id: int) -> Clip:
        row = self.conn.execute("SELECT * FROM clips WHERE id=?", (clip_id,)).fetchone()
        if row is None:
            raise KeyError(f"no clip with id {clip_id}")
        return Clip(**dict(row))

    def list(self, campaign: str | None = None) -> list[Clip]:
        if campaign:
            rows = self.conn.execute(
                "SELECT * FROM clips WHERE campaign=? ORDER BY id", (campaign,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM clips ORDER BY id").fetchall()
        return [Clip(**dict(r)) for r in rows]

    def summary(self) -> dict:
        clips = self.list()
        by_status = {s: 0 for s in STATUSES}
        for clip in clips:
            by_status[clip.status] += 1
        return {
            "clips": len(clips),
            "by_status": by_status,
            "total_views": sum(c.views for c in clips),
            "over_threshold": sum(1 for c in clips if c.views >= c.threshold),
            # Only approved/paid clips count as money you can actually expect.
            "expected_payout": round(
                sum(c.estimated_earnings for c in clips if c.status in ("approved", "paid")), 2
            ),
            "potential_payout": round(
                sum(c.estimated_earnings for c in clips if c.status != "rejected"), 2
            ),
        }
