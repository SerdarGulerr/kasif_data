#!/usr/bin/env python3
"""
EPDK'nin kamuya acik akaryakit ortalama fiyat verisinden
fuel_prices.json dosyasini otomatik gunceller.
Hata veya beklenmeyen format durumunda mevcut fuel_prices.json korunur.
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

JSON_PATH = "fuel_prices.json"
EPDK_URL = "https://www.epdk.gov.tr/Detay/Icerik/3-0-104/akaryakit-fiyatlari"


def load_existing() -> dict:
    if os.path.exists(JSON_PATH):
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source": "EPDK Ortalama",
        "default": {"benzin": 45.50, "motorin": 46.80, "lpg": 26.20},
        "provinces": {},
    }


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "KasifApp-FuelUpdater/1.0 (+https://kasif.serdarguler.org)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def parse_price(text: str, keywords: list[str]) -> float | None:
    for kw in keywords:
        pattern = rf"{kw}[^0-9]{{0,80}}(\d{{2,3}}[.,]\d{{1,2}})"
        m = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            val = float(m.group(1).replace(",", "."))
            if 10.0 <= val <= 250.0:
                return round(val, 2)
    return None


def main() -> None:
    data = load_existing()
    default_prices = data.setdefault("default", {})

    try:
        html = fetch_html(EPDK_URL)
        plain = re.sub(r"<[^>]+>", " ", html)
        plain = re.sub(r"\s+", " ", plain)

        benzin = parse_price(plain, [r"Kurşunsuz\s*Benzin", r"Benzin\s*95", r"Benzin"])
        motorin = parse_price(plain, [r"Motorin", r"Dizel"])
        lpg = parse_price(plain, [r"Otogaz", r"LPG"])

        changed = False
        if benzin is not None:
            default_prices["benzin"] = benzin
            changed = True
        if motorin is not None:
            default_prices["motorin"] = motorin
            changed = True
        if lpg is not None:
            default_prices["lpg"] = lpg
            changed = True

        if changed:
            data["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            data["source"] = "EPDK Ortalama"
            with open(JSON_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print("Guncellendi:", default_prices)
        else:
            print("EPDK sayfasindan yeni fiyat ayiklanamadi; mevcut fuel_prices.json korundu.")
    except Exception as exc:
        print(f"EPDK erisim hatasi ({exc}); mevcut fuel_prices.json korundu.")


if __name__ == "__main__":
    main()
