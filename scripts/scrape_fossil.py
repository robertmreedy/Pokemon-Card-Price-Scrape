#!/usr/bin/env python3
"""Extract the price-history chart series that PriceCharting embeds in item
pages (Fossil holos: Japanese, 1st Edition, Unlimited) and write one tidy CSV.

    pip install requests
    python scrape_fossil.py --dump     # print series keys per card, for debugging
    python scrape_fossil.py            # -> src/data/fossil_prices.csv
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

import requests

CARDS = {
    "Japanese Aerodactyl": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/aerodactyl-142",
    "English Aerodactyl 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/aerodactyl-1st-edition-1",
    "English Aerodactyl Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/aerodactyl-1",
    "Japanese Articuno": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/articuno-144",
    "English Articuno 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/articuno-1st-edition-2",
    "English Articuno Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/articuno-2",
    "Japanese Ditto": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/ditto-132",
    "English Ditto 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/ditto-1st-edition-3",
    "English Ditto Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/ditto-3",
    "Japanese Dragonite": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/dragonite-149",
    "English Dragonite 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/dragonite-1st-edition-4",
    "English Dragonite Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/dragonite-4",
    "Japanese Gengar": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/gengar-94",
    "English Gengar 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/gengar-1st-edition-5",
    "English Gengar Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/gengar-5",
    "Japanese Haunter": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/haunter-93",
    "English Haunter 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/haunter-1st-edition-6",
    "English Haunter Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/haunter-6",
    "Japanese Hitmonlee": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/hitmonlee-106",
    "English Hitmonlee 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/hitmonlee-1st-edition-7",
    "English Hitmonlee Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/hitmonlee-7",
    "Japanese Hypno": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/hypno-97",
    "English Hypno 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/hypno-1st-edition-8",
    "English Hypno Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/hypno-8",
    "Japanese Kabutops": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/kabutops-141",
    "English Kabutops 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/kabutops-1st-edition-9",
    "English Kabutops Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/kabutops-9",
    "Japanese Lapras": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/lapras-131",
    "English Lapras 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/lapras-1st-edition-10",
    "English Lapras Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/lapras-10",
    "Japanese Magneton": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/magneton-82",
    "English Magneton 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/magneton-1st-edition-11",
    "English Magneton Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/magneton-11",
    "Japanese Moltres": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/moltres-146",
    "English Moltres 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/moltres-1st-edition-12",
    "English Moltres Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/moltres-12",
    "Japanese Muk": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/muk-89",
    "English Muk 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/muk-1st-edition-13",
    "English Muk Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/muk-13",
    "Japanese Raichu": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/raichu-26",
    "English Raichu 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/raichu-1st-edition-14",
    "English Raichu Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/raichu-14",
    "Japanese Zapdos": "https://www.pricecharting.com/game/pokemon-japanese-mystery-of-the-fossils/zapdos-145",
    "English Zapdos 1st Edition": "https://www.pricecharting.com/game/pokemon-fossil/zapdos-1st-edition-15",
    "English Zapdos Unlimited": "https://www.pricecharting.com/game/pokemon-fossil/zapdos-15"
}

# Chart series key -> grade label.
SERIES = {
    "used": "Ungraded",
    "cib": "Grade 7",
    "new": "Grade 8",
    "graded": "Grade 9",
    "manualonly": "PSA 10",
}

# Same columns as the Jungle file, so the two CSVs can be merged directly.
FIELDS = ["date", "version", "grade", "set", "card", "edition", "price"]

SET_BY_SLUG = {
    "pokemon-base-set": "Base",
    "pokemon-japanese-expansion-pack": "Base",
    "pokemon-jungle": "Jungle",
    "pokemon-japanese-jungle": "Jungle",
    "pokemon-fossil": "Fossil",
    "pokemon-japanese-mystery-of-the-fossils": "Fossil",   # Japanese Fossil's slug is not "japanese-fossil"
}
EDITIONS = ("1st Edition", "Unlimited", "No Symbol", "Shadowless")


def parse_label(label):
    """'English Snorlax 1st Edition' -> ('Snorlax', '1st Edition'); 'Japanese Snorlax' -> ('Snorlax', 'Japanese')."""
    if label.startswith("Japanese "):
        return label[len("Japanese "):], "Japanese"
    name = label[len("English "):] if label.startswith("English ") else label
    for e in EDITIONS:
        if name.endswith(" " + e):
            return name[: -len(e) - 1], e
    print(f"warning: can't parse edition from label: {label}", file=sys.stderr)
    return name, ""


def set_of(url):
    slug = url.split("/game/")[1].split("/")[0]
    # Unknown slugs fall back to a readable name, e.g. pokemon-fossil -> "Fossil".
    return SET_BY_SLUG.get(slug, slug.replace("pokemon-", "").replace("japanese-", "").replace("-", " ").title())


def extract_chart_data(html):
    m = re.search(r"chart_data\s*=\s*", html)
    if not m:
        raise ValueError("chart_data not found in page source")
    start = html.index("{", m.end())
    obj, _ = json.JSONDecoder().raw_decode(html[start:])
    return obj


def fetch_chart(url):
    resp = requests.get(url, timeout=30, headers={
        "User-Agent": "Mozilla/5.0 (personal price-history project)"})
    resp.raise_for_status()
    return extract_chart_data(resp.text)


def to_rows(version, url, data, divisor):
    card, edition = parse_label(version)
    set_name = set_of(url)
    rows = []
    for key, label in SERIES.items():
        for ts, value in data.get(key, []):
            if not value:  # 0 / null = no sales that month
                continue
            day = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).date().isoformat()
            rows.append({"date": day, "version": version, "grade": label,
                         "set": set_name, "card": card, "edition": edition,
                         "price": round(value / divisor, 2)})
    return rows


def load_existing(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if "version" in r]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="src/data/fossil_prices.csv")
    ap.add_argument("--divisor", type=float, default=100.0,
                    help="values are assumed to be cents; use 1 if dollars")
    ap.add_argument("--dump", action="store_true")
    args = ap.parse_args()

    existing = load_existing(args.out)
    fresh, failed = [], []

    for i, (version, url) in enumerate(CARDS.items()):
        if i:
            time.sleep(2)  # be polite between requests
        try:
            data = fetch_chart(url)
        except (requests.RequestException, ValueError, json.JSONDecodeError) as e:
            print(f"warning: {version}: {e}", file=sys.stderr)
            failed.append(version)
            continue
        if args.dump:
            print(f"== {version}")
            for k, v in data.items():
                print(" ", k, len(v), v[:2])
            continue
        rows = to_rows(version, url, data, args.divisor)
        if not rows:
            print(f"warning: {version}: no data points parsed", file=sys.stderr)
            failed.append(version)
            continue
        fresh += rows
        print(f"{version}: {len(rows)} points")

    if args.dump:
        return

    # A failed card keeps its previously saved rows instead of vanishing.
    kept = [r for r in existing if r["version"] in failed]
    for r in kept:  # rows saved before the set/card/edition columns existed
        if not r.get("set") and r["version"] in CARDS:
            r["card"], r["edition"] = parse_label(r["version"])
            r["set"] = set_of(CARDS[r["version"]])
    rows = fresh + kept
    if not fresh:
        sys.exit("error: nothing scraped from any card")

    rows.sort(key=lambda r: (r["version"], r["grade"], r["date"]))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {args.out}")


if __name__ == "__main__":
    main()
