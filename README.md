# clip-ledger

A tiny, honest ledger for pay-per-view **clipping campaigns** (Content
Rewards, Whop and friends).

Clipping money is easy to over-count: a posted clip is not an approved clip,
views under the threshold pay nothing, and a per-clip cap silently eats a
viral hit. `clip-ledger` keeps every clip's real state separate and tells you
what you can actually expect versus what is merely potential.

## Install

```bash
pip install clip-ledger
# or from source
git clone https://github.com/deutsch1dali-jpg/clip-ledger
cd clip-ledger && pip install .
```

Python 3.10+, no dependencies (SQLite is built in).

## Usage

```bash
# record a clip: campaign, title, rate $5 per 1,000 views, 1,000-view threshold
clip-ledger add GALA "morning routine clip" --status submitted --views 134 --cpm 5

# update it as views and review status change
clip-ledger update 1 --views 1250 --status approved

clip-ledger list
# #1 [approved] GALA — morning routine clip: 1,250 views, est. $6.25

clip-ledger summary
```

```json
{
  "clips": 1,
  "by_status": {"draft": 0, "posted": 0, "submitted": 0,
                "approved": 1, "paid": 0, "rejected": 0},
  "total_views": 1250,
  "over_threshold": 1,
  "expected_payout": 6.25,
  "potential_payout": 6.25
}
```

## The rules it enforces

- **States stay separate**: `draft → posted → submitted → approved → paid`,
  or `rejected`. Only approved/paid clips count as *expected* payout.
- **Threshold first**: views below the campaign threshold (usually 1,000)
  earn exactly $0, and `list` shows how many more views each clip needs.
- **Caps apply**: `--max-payout` models the per-clip ceiling most campaigns
  hide in the brief.

## Python API

```python
from clip_ledger.core import Ledger

ledger = Ledger("my-clips.db")
ledger.add("LTK", "gift guide", status="submitted", views=134, cpm=4.0)
print(ledger.summary())
```

## License

MIT
