#!/usr/bin/env python3
"""
TORN Buyer's Price Hub — CSV to JSON converter
================================================
Converts weapon-auctions4.csv and armour-auctions4.csv into the compact
indexed JSON.gz files the userscript loads into IndexedDB.

Usage:
    python3 convert_csv_to_json.py

Place this script in the same directory as your two CSV files.
It will produce:
    weapon-auctions4.json.gz   (~7.9 MB)
    armour-auctions4.json.gz   (~1.7 MB)

Upload both to GitHub Gist (or any public URL) and paste the raw URLs
into the DATA_URLS section at the top of the userscript.

If you receive updated CSV exports later, re-run this script, re-upload
the files, and bump DB_VERSION in the userscript by 1 — all clients will
then automatically re-download on next use.

Output row format (compact array, one per auction):
    [timestamp, price, seller_id, seller_name, buyer_id, buyer_name,
     rarity, quality, damage, accuracy, armor,
     bonus1_id, bonus1_val, bonus2_id, bonus2_val]

The output JSON is a plain object keyed by item_id (string):
    { "399": [[row], [row], ...], "28": [...], ... }
"""

import csv
import gzip
import json
import os
import sys
from collections import defaultdict


def build_index(csv_path, is_armour=False):
    """Parse a CSV export and return {item_id_str: [compact_row, ...]}"""
    idx = defaultdict(list)
    skipped = 0

    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        for lineno, row in enumerate(reader, 1):
            # Weapons have 17-19 cols, armour 16-17 cols (trailing empty col)
            if len(row) < 16:
                skipped += 1
                continue

            try:
                item_id = str(int(row[6]))

                # Shared fields
                ts        = int(row[0])
                price     = int(row[1])
                seller_id = int(row[2])
                seller    = row[3]
                buyer_id  = int(row[4])
                buyer     = row[5]
                rarity    = int(row[9])
                quality   = float(row[10]) if row[10] else 0.0

                # Stat split: armour has armor in col13, weapons have dmg/acc in cols 11/12
                if is_armour:
                    damage   = 0.0
                    accuracy = 0.0
                    armor    = float(row[13]) if row[13] else 0.0
                else:
                    damage   = float(row[11]) if row[11] else 0.0
                    accuracy = float(row[12]) if row[12] else 0.0
                    armor    = 0.0

                # Bonus 1 (both types)
                b1_id  = int(row[14]) if row[14].strip() else 0
                b1_val = float(row[15]) if row[15].strip() else 0.0

                # Bonus 2 (weapons only — cols 16/17; armour never has a second bonus)
                b2_id  = 0
                b2_val = 0.0
                if not is_armour and len(row) > 16 and row[16].strip():
                    b2_id  = int(row[16])
                    b2_val = float(row[17]) if len(row) > 17 and row[17].strip() else 0.0

                idx[item_id].append([
                    ts, price, seller_id, seller, buyer_id, buyer,
                    rarity, quality, damage, accuracy, armor,
                    b1_id, b1_val, b2_id, b2_val,
                ])

            except (ValueError, IndexError) as e:
                skipped += 1
                if skipped <= 5:
                    print(f"  Warning: skipping line {lineno} ({e}): {row[:8]}")

    if skipped > 5:
        print(f"  ... and {skipped - 5} more skipped rows")

    return dict(idx)


def write_gz(data, out_path):
    raw = json.dumps(data, separators=(',', ':')).encode('utf-8')
    with gzip.open(out_path, 'wb', compresslevel=9) as f:
        f.write(raw)
    size_mb = os.path.getsize(out_path) / 1e6
    n_items = len(data)
    n_rows  = sum(len(v) for v in data.values())
    print(f"  → {out_path}  ({size_mb:.2f} MB, {n_items} items, {n_rows:,} rows)")


def main():
    weapon_csv = 'weapon-auctions4.csv'
    armour_csv = 'armour-auctions4.csv'

    missing = [p for p in [weapon_csv, armour_csv] if not os.path.exists(p)]
    if missing:
        print("ERROR: missing input files:")
        for p in missing:
            print(f"  {p}")
        print("\nPlace this script in the same directory as the two CSV files and re-run.")
        sys.exit(1)

    print(f"Building weapon index from {weapon_csv}…")
    weapon_idx = build_index(weapon_csv, is_armour=False)
    write_gz(weapon_idx, 'weapon-auctions4.json.gz')

    print(f"Building armour index from {armour_csv}…")
    armour_idx = build_index(armour_csv, is_armour=True)
    write_gz(armour_idx, 'armour-auctions4.json.gz')

    print("\nDone!")
    print("\nNext steps:")
    print("  1. Upload both .json.gz files to GitHub Gist (gist.github.com)")
    print("     - Click 'Raw' on each file and copy the URL")
    print("  2. In the userscript, replace the DATA_URLS values with those raw URLs")
    print("  3. Install/update the userscript in your browser")
    print("  4. First time you click 'Buy Offer' on any item, the data will")
    print("     download once (~9.5 MB total) and be cached locally.")
    print("     All future lookups are instant.")


if __name__ == '__main__':
    main()
