#!/usr/bin/env python3
"""Extract the price-history chart series that PriceCharting embeds in item
pages (Team Rocket holos: Japanese, 1st Edition, Unlimited) and write one tidy CSV.

    pip install requests
    python scrape_team_rocket.py --dump     # print series keys per card, for debugging
    python scrape_team_rocket.py            # -> src/data/team_rocket_prices.csv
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
    "Japanese Dark Alakazam": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-alakazam-65",
    "English Dark Alakazam 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-alakazam-1st-edition-1",
    "English Dark Alakazam Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-alakazam-1",
    "Japanese Dark Arbok": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-arbok-24",
    "English Dark Arbok 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-arbok-1st-edition-2",
    "English Dark Arbok Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-arbok-2",
    "Japanese Dark Blastoise": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-blastoise-9",
    "English Dark Blastoise 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-blastoise-1st-edition-3",
    "English Dark Blastoise Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-blastoise-3",
    "Japanese Dark Charizard": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-charizard-6",
    "English Dark Charizard 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-charizard-1st-edition-4",
    "English Dark Charizard Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-charizard-4",
    "Japanese Dark Dragonite": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-dragonite-149",
    "English Dark Dragonite 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-dragonite-1st-edition-5",
    "English Dark Dragonite Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-dragonite-holo-5",
    "Japanese Dark Dugtrio": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-dugtrio-51",
    "English Dark Dugtrio 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-dugtrio-1st-edition-6",
    "English Dark Dugtrio Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-dugtrio-6",
    "Japanese Dark Golbat": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-golbat-42",
    "English Dark Golbat 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-golbat-1st-edition-7",
    "English Dark Golbat Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-golbat-7",
    "Japanese Dark Gyarados": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-gyarados-130",
    "English Dark Gyarados 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-gyarados-1st-edition-8",
    "English Dark Gyarados Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-gyarados-8",
    "Japanese Dark Hypno": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-hypno-97",
    "English Dark Hypno 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-hypno-1st-edition-9",
    "English Dark Hypno Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-hypno-9",
    "Japanese Dark Machamp": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-machamp-68",
    "English Dark Machamp 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-machamp-1st-edition-10",
    "English Dark Machamp Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-machamp-10",
    "Japanese Dark Magneton": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-magneton-82",
    "English Dark Magneton 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-magneton-1st-edition-11",
    "English Dark Magneton Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-magneton-11",
    "Japanese Dark Slowbro": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-slowbro-80",
    "English Dark Slowbro 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-slowbro-1st-edition-12",
    "English Dark Slowbro Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-slowbro-12",
    "Japanese Dark Vileplume": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-vileplume-45",
    "English Dark Vileplume 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-vileplume-1st-edition-13",
    "English Dark Vileplume Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-vileplume-13",
    "Japanese Dark Weezing": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/dark-weezing-110",
    "English Dark Weezing 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-weezing-1st-edition-14",
    "English Dark Weezing Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/dark-weezing-14",
    "Japanese Here Comes Team Rocket": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/here-comes-team-rocket",
    "English Here Comes Team Rocket 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/here-comes-team-rocket-1st-edition-15",
    "English Here Comes Team Rocket Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/here-comes-team-rocket-15",
    "Japanese Rocket's Sneak Attack": "https://www.pricecharting.com/game/pokemon-japanese-rocket-gang/rocket%27s-sneak-attack",
    "English Rocket's Sneak Attack 1st Edition": "https://www.pricecharting.com/game/pokemon-team-rocket/rocket%27s-sneak-attack-1st-edition-16",
    "English Rocket's Sneak Attack Unlimited": "https://www.pricecharting.com/game/pokemon-team-rocket/rocket%27s-sneak-attack-16"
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
    "pokemon-team-rocket": "Team Rocket",
    "pokemon-japanese-rocket-gang": "Team Rocket",         # Japanese Team Rocket is "Rocket Gang"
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
    ap.add_argument("--out", default="src/data/team_rocket_prices.csv")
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
