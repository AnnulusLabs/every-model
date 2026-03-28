"""
every-model core — complete global automobile engineering archive.

Every car ever built. Every schematic. Every propulsion system.
From the carriage to now. One technical repo for building
automobiles in the future.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


@dataclass
class DataSource:
    """A data source for automobile engineering information."""
    name: str
    url: str
    data_type: str  # api, dataset, archive, patent-db, scrape
    coverage: str   # what it contains
    format: str     # json, csv, html, pdf
    access: str     # free, api-key, restricted
    notes: str = ""


# Built-in catalog of known automobile data sources
SOURCES: list[DataSource] = [
    DataSource("NHTSA Complaints", "https://api.nhtsa.gov/complaints",
               "api", "Vehicle complaints, defects, recalls (US)", "json", "free",
               "REST API. No key required. Covers 1995-present."),
    DataSource("NHTSA Recalls", "https://api.nhtsa.gov/recalls",
               "api", "All vehicle recalls (US)", "json", "free"),
    DataSource("NHTSA Vehicle API", "https://vpic.nhtsa.dot.gov/api/",
               "api", "VIN decoding, make/model/year lookup", "json", "free",
               "Decodes any VIN to full vehicle specs."),
    DataSource("EPA Fuel Economy", "https://www.fueleconomy.gov/feg/ws/",
               "api", "MPG ratings for all vehicles sold in US", "json/xml", "free"),
    DataSource("EPA Fuel Economy Data", "https://www.fueleconomy.gov/feg/download.shtml",
               "dataset", "Bulk download of all fuel economy test data", "csv", "free",
               "Annual CSV files back to 1984."),
    DataSource("USPTO Patent Full-Text", "https://developer.uspto.gov/",
               "api", "US patent database — search automotive patents", "json", "api-key",
               "PatentsView API. Covers all granted US patents."),
    DataSource("European Patent Office", "https://www.epo.org/searching-for-patents.html",
               "api", "European automotive patents", "json/xml", "free",
               "Open Patent Services (OPS) API."),
    DataSource("SAE Standards", "https://www.sae.org/standards/",
               "archive", "Society of Automotive Engineers technical standards", "pdf", "restricted",
               "Paid access. Defines J-standards used in all auto manufacturing."),
    DataSource("OpenStreetMap Vehicle Tags", "https://wiki.openstreetmap.org/wiki/Key:vehicle",
               "dataset", "Vehicle-related geographic data", "xml/pbf", "free"),
    DataSource("Wikidata Vehicles", "https://www.wikidata.org/wiki/Q1420",
               "api", "Structured data on every car model", "json", "free",
               "SPARQL endpoint. Query all vehicle entities."),
    DataSource("FHWA Vehicle Travel", "https://www.fhwa.dot.gov/policyinformation/travel_monitoring/tvt.cfm",
               "dataset", "US vehicle miles traveled statistics", "pdf/xls", "free"),
    DataSource("Euro NCAP Safety Ratings", "https://www.euroncap.com/en",
               "scrape", "Crash test ratings for European market vehicles", "html", "free"),
    DataSource("IIHS Safety Ratings", "https://www.iihs.org/ratings",
               "scrape", "US crash test and safety ratings", "html", "free"),
    DataSource("Car Technical Specifications DB", "https://www.automobile-catalog.com/",
               "scrape", "Technical specs for 75,000+ car models worldwide", "html", "free"),
    DataSource("Automotive History Archive", "https://www.thehenryford.org/",
               "archive", "Henry Ford Museum — historical automotive documents", "mixed", "restricted"),
]


class EveryModel:
    """Automobile engineering data catalog and harvester."""

    def __init__(self, db_path: str = "every_model.db"):
        self.db_path = db_path
        self.sources = list(SOURCES)
        self._init_db()

    def _init_db(self):
        conn = self._conn()
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vehicles (
                id TEXT PRIMARY KEY,
                make TEXT, model TEXT, year INTEGER,
                body_type TEXT, engine TEXT, transmission TEXT,
                drivetrain TEXT, fuel_type TEXT, horsepower REAL,
                torque REAL, weight REAL, mpg_city REAL, mpg_highway REAL,
                msrp REAL, country_of_origin TEXT,
                source TEXT, raw_data TEXT,
                indexed_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                name TEXT PRIMARY KEY,
                url TEXT, data_type TEXT, coverage TEXT,
                format TEXT, access TEXT, notes TEXT,
                last_harvested TEXT, record_count INTEGER DEFAULT 0
            )
        """)
        conn.commit()
        # Seed sources
        for s in self.sources:
            conn.execute("""
                INSERT OR IGNORE INTO sources (name, url, data_type, coverage, format, access, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (s.name, s.url, s.data_type, s.coverage, s.format, s.access, s.notes))
        conn.commit()
        conn.close()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def list_sources(self, access_filter: str = "") -> list[dict]:
        conn = self._conn()
        if access_filter:
            rows = conn.execute(
                "SELECT * FROM sources WHERE access = ? ORDER BY name", (access_filter,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sources ORDER BY name").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def search(self, query: str, limit: int = 50) -> list[dict]:
        conn = self._conn()
        rows = conn.execute(
            """SELECT * FROM vehicles
               WHERE make LIKE ? OR model LIKE ? OR engine LIKE ? OR fuel_type LIKE ?
               ORDER BY year DESC LIMIT ?""",
            (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%", limit)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        conn = self._conn()
        total = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        sources = conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        makes = conn.execute(
            "SELECT make, COUNT(*) as cnt FROM vehicles GROUP BY make ORDER BY cnt DESC LIMIT 10"
        ).fetchall()
        conn.close()
        return {
            "total_vehicles": total,
            "total_sources": sources,
            "top_makes": {r[0]: r[1] for r in makes},
        }

    def harvest_nhtsa_models(self, year: int) -> int:
        """Pull vehicle data from NHTSA for a given year."""
        try:
            import requests
        except ImportError:
            print("requests not installed")
            return 0

        url = f"https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForYear/{year}?format=json"
        try:
            resp = requests.get(url, timeout=30)
            if resp.status_code != 200:
                return 0
            data = resp.json()
            results = data.get("Results", [])
            conn = self._conn()
            count = 0
            for item in results:
                vid = f"nhtsa-{year}-{item.get('Make_ID', '')}-{item.get('Model_ID', '')}"
                conn.execute("""
                    INSERT OR IGNORE INTO vehicles
                    (id, make, model, year, source, raw_data, indexed_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (vid, item.get("Make_Name", ""), item.get("Model_Name", ""),
                     year, "NHTSA", json.dumps(item),
                     datetime.now(timezone.utc).isoformat()))
                count += 1
            conn.commit()
            conn.close()
            return count
        except Exception as e:
            print(f"NHTSA harvest error: {e}")
            return 0
