from __future__ import annotations

import argparse
import csv
import os
import re
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import googlemaps

from grid import BoundingBox, estimate_bbox, make_grid_points

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
CONTACT_HINTS = (
    "contact",
    "about",
    "team",
    "equipe",
    "mentions",
    "legal",
)


@dataclass
class BusinessRecord:
    place_id: str
    name: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    address: str = ""
    category: str = ""
    rating: str = ""
    reviews_count: str = ""
    opening_hours: str = ""


class EmailExtractor:
    def __init__(self, timeout: int = 10) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (compatible; GMBScraper/1.0)",
                "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
            }
        )
        self.timeout = timeout

    def _fetch(self, url: str) -> str:
        resp = self.session.get(url, timeout=self.timeout)
        if resp.status_code >= 400:
            return ""
        return resp.text

    def _extract_emails(self, html: str) -> Set[str]:
        emails = set(EMAIL_REGEX.findall(html or ""))
        normalized = {e.strip(" .,;:").lower() for e in emails if "@" in e}
        return {e for e in normalized if not e.endswith((".png", ".jpg", ".jpeg", ".webp"))}

    def extract(self, website: str) -> str:
        if not website:
            return ""

        candidates: List[str] = []
        base = website if website.startswith(("http://", "https://")) else f"https://{website}"
        candidates.append(base)

        for path in ("/contact", "/nous-contacter", "/about", "/a-propos", "/mentions-legales"):
            candidates.append(urljoin(base, path))

        homepage_html = ""
        try:
            homepage_html = self._fetch(base)
        except requests.RequestException:
            homepage_html = ""

        if homepage_html:
            soup = BeautifulSoup(homepage_html, "html.parser")
            for link in soup.select("a[href]"):
                href = link.get("href", "").strip()
                if href.startswith("mailto:"):
                    mail = href.replace("mailto:", "").split("?")[0].lower()
                    if mail:
                        return mail
                abs_href = urljoin(base, href)
                if any(k in abs_href.lower() for k in CONTACT_HINTS):
                    candidates.append(abs_href)

        checked: Set[str] = set()
        for url in candidates:
            if url in checked:
                continue
            checked.add(url)
            try:
                html = self._fetch(url)
            except requests.RequestException:
                continue
            emails = self._extract_emails(html)
            if emails:
                return sorted(emails)[0]

        return ""


class GMBScraper:
    def __init__(self, api_key: str, email_enabled: bool = True) -> None:
        self.client = googlemaps.Client(key=api_key)
        self.email_enabled = email_enabled
        self.email_extractor = EmailExtractor()

    def _nearby_all_pages(self, location: tuple[float, float], radius: int, keyword: str) -> List[dict]:
        all_results: List[dict] = []
        response = self.client.places_nearby(location=location, radius=radius, keyword=keyword)
        all_results.extend(response.get("results", []))

        while "next_page_token" in response:
            time.sleep(2)
            response = self.client.places_nearby(page_token=response["next_page_token"])
            all_results.extend(response.get("results", []))

        return all_results

    def search_exhaustive(
        self,
        keyword: str,
        center_lat: float,
        center_lng: float,
        city_radius_m: int = 10_000,
        point_spacing_m: int = 500,
        search_radius_m: int = 500,
    ) -> Dict[str, BusinessRecord]:
        bbox = estimate_bbox(center_lat, center_lng, city_radius_m)
        points = make_grid_points(bbox, spacing_meters=point_spacing_m)
        found: Dict[str, BusinessRecord] = {}

        for lat, lng in points:
            for item in self._nearby_all_pages((lat, lng), search_radius_m, keyword):
                place_id = item.get("place_id")
                if not place_id or place_id in found:
                    continue
                found[place_id] = BusinessRecord(place_id=place_id)

        return found

    def enrich_details(self, records: Dict[str, BusinessRecord]) -> List[BusinessRecord]:
        enriched: List[BusinessRecord] = []

        for rec in records.values():
            details = self.client.place(
                rec.place_id,
                fields=[
                    "name",
                    "formatted_phone_number",
                    "website",
                    "formatted_address",
                    "rating",
                    "user_ratings_total",
                    "opening_hours",
                    "types",
                ],
            ).get("result", {})

            rec.name = details.get("name", "")
            rec.phone = details.get("formatted_phone_number", "")
            rec.website = details.get("website", "")
            rec.address = details.get("formatted_address", "")
            rec.category = ",".join(details.get("types", [])[:3])
            rec.rating = str(details.get("rating", ""))
            rec.reviews_count = str(details.get("user_ratings_total", ""))
            rec.opening_hours = " | ".join(details.get("opening_hours", {}).get("weekday_text", []))
            rec.email = self.email_extractor.extract(rec.website) if self.email_enabled else ""
            enriched.append(rec)

        return enriched


def export_csv(rows: List[BusinessRecord], output_path: str) -> None:
    fieldnames = [
        "name",
        "email",
        "phone",
        "website",
        "address",
        "category",
        "rating",
        "reviews_count",
        "opening_hours",
        "place_id",
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r.__dict__)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Google Maps prospect scraper")
    p.add_argument("--keyword", required=True, help="Ex: patisserie")
    p.add_argument("--lat", required=True, type=float)
    p.add_argument("--lng", required=True, type=float)
    p.add_argument("--city-radius", type=int, default=10000)
    p.add_argument("--point-spacing", type=int, default=500)
    p.add_argument("--search-radius", type=int, default=500)
    p.add_argument("--out", default="output.csv")
    return p.parse_args()


def main() -> None:
    load_dotenv()
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    if not api_key:
        raise RuntimeError("Set GOOGLE_MAPS_API_KEY in environment or .env")

    args = parse_args()
    scraper = GMBScraper(api_key)
    base_records = scraper.search_exhaustive(
        keyword=args.keyword,
        center_lat=args.lat,
        center_lng=args.lng,
        city_radius_m=args.city_radius,
        point_spacing_m=args.point_spacing,
        search_radius_m=args.search_radius,
    )
    final_rows = scraper.enrich_details(base_records)
    export_csv(final_rows, args.out)
    print(f"Saved {len(final_rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
