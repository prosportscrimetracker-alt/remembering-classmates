"""
Dead Classmate Finder — Database Layer
=======================================
SQLite database for storing deceased classmate records,
high school data, and obituary sources.

Usage:
    from dcf_database import DCFDatabase
    db = DCFDatabase("dcf.db")
    db.create_tables()
"""

import sqlite3
import json
from datetime import datetime


class DCFDatabase:
    def __init__(self, db_path="dcf.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")

    def create_tables(self):
        """Create all tables for the DCF database."""
        self.conn.executescript("""
            -- High schools (sourced from NCES)
            CREATE TABLE IF NOT EXISTS schools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nces_id TEXT UNIQUE,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                state TEXT NOT NULL,
                state_abbr TEXT NOT NULL,
                zip_code TEXT,
                county TEXT,
                latitude REAL,
                longitude REAL,
                school_type TEXT,  -- public, private, charter
                created_at TEXT DEFAULT (datetime('now'))
            );

            -- Deceased individuals
            CREATE TABLE IF NOT EXISTS deceased (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                maiden_name TEXT,
                full_name TEXT NOT NULL,
                school_id INTEGER REFERENCES schools(id),
                school_name_raw TEXT,      -- original school name from obituary
                city_raw TEXT,             -- original city from obituary
                state_raw TEXT,            -- original state from obituary
                grad_year INTEGER,
                grad_year_estimated INTEGER DEFAULT 0,  -- 1 if we guessed it
                birth_year INTEGER,
                death_year INTEGER,
                death_date TEXT,           -- full date if available (YYYY-MM-DD)
                age_at_death INTEGER,
                cause_of_death TEXT,
                cause_category TEXT,       -- cancer, heart, accident, etc.
                obituary_url TEXT,
                obituary_source TEXT,      -- legacy.com, newspapers.com, etc.
                obituary_text TEXT,        -- full text if scraped
                notes TEXT,
                data_source TEXT,          -- scraper, user_submitted, manual
                confidence_score REAL DEFAULT 0.0,  -- how sure are we about school match
                verified INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            );

            -- User submissions (unverified, pending review)
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                maiden_name TEXT,
                school_name TEXT,
                city TEXT,
                state TEXT,
                grad_year INTEGER,
                death_year INTEGER,
                age_at_death INTEGER,
                cause_of_death TEXT,
                obituary_url TEXT,
                notes TEXT,
                submitter_email TEXT,
                status TEXT DEFAULT 'pending',  -- pending, approved, rejected
                created_at TEXT DEFAULT (datetime('now'))
            );

            -- Scrape tracking (so we don't re-scrape)
            CREATE TABLE IF NOT EXISTS scrape_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,       -- legacy.com, findagrave, etc.
                query TEXT,                 -- what we searched for
                url TEXT,
                records_found INTEGER DEFAULT 0,
                records_added INTEGER DEFAULT 0,
                status TEXT DEFAULT 'completed',
                error_message TEXT,
                scraped_at TEXT DEFAULT (datetime('now'))
            );

            -- Indexes for fast lookups
            CREATE INDEX IF NOT EXISTS idx_deceased_school ON deceased(school_id);
            CREATE INDEX IF NOT EXISTS idx_deceased_grad_year ON deceased(grad_year);
            CREATE INDEX IF NOT EXISTS idx_deceased_state ON deceased(state_raw);
            CREATE INDEX IF NOT EXISTS idx_deceased_name ON deceased(last_name, first_name);
            CREATE INDEX IF NOT EXISTS idx_schools_state ON schools(state_abbr);
            CREATE INDEX IF NOT EXISTS idx_schools_city ON schools(city, state_abbr);
            CREATE INDEX IF NOT EXISTS idx_schools_name ON schools(name);
        """)
        self.conn.commit()
        print(f"Database created at {self.db_path}")

    # ── SCHOOL OPERATIONS ──

    def add_school(self, name, city, state_abbr, nces_id=None, **kwargs):
        """Add a high school to the database."""
        state_names = {
            'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California',
            'CO':'Colorado','CT':'Connecticut','DE':'Delaware','FL':'Florida','GA':'Georgia',
            'HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa',
            'KS':'Kansas','KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland',
            'MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi',
            'MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire',
            'NJ':'New Jersey','NM':'New Mexico','NY':'New York','NC':'North Carolina',
            'ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania',
            'RI':'Rhode Island','SC':'South Carolina','SD':'South Dakota','TN':'Tennessee',
            'TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington',
            'WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming','DC':'District of Columbia'
        }
        state = state_names.get(state_abbr.upper(), state_abbr)

        try:
            self.conn.execute("""
                INSERT OR IGNORE INTO schools (nces_id, name, city, state, state_abbr, zip_code, county, latitude, longitude, school_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                nces_id, name, city, state, state_abbr.upper(),
                kwargs.get('zip_code'), kwargs.get('county'),
                kwargs.get('latitude'), kwargs.get('longitude'),
                kwargs.get('school_type', 'public')
            ))
            self.conn.commit()
            return self.conn.execute("SELECT id FROM schools WHERE name=? AND city=? AND state_abbr=?",
                                    (name, city, state_abbr.upper())).fetchone()['id']
        except Exception as e:
            print(f"Error adding school: {e}")
            return None

    def find_school(self, name=None, city=None, state_abbr=None):
        """Find schools matching criteria."""
        query = "SELECT * FROM schools WHERE 1=1"
        params = []
        if name:
            query += " AND LOWER(name) LIKE ?"
            params.append(f"%{name.lower()}%")
        if city:
            query += " AND LOWER(city) LIKE ?"
            params.append(f"%{city.lower()}%")
        if state_abbr:
            query += " AND state_abbr = ?"
            params.append(state_abbr.upper())
        return self.conn.execute(query, params).fetchall()

    # ── DECEASED OPERATIONS ──

    def add_deceased(self, first_name, last_name, **kwargs):
        """Add a deceased person record."""
        full_name = f"{first_name} {last_name}"

        # Auto-categorize cause of death
        cause = kwargs.get('cause_of_death', '')
        cause_cat = self._categorize_cause(cause)

        # Estimate grad year if not provided
        grad_year = kwargs.get('grad_year')
        grad_year_estimated = 0
        if not grad_year and kwargs.get('birth_year'):
            grad_year = kwargs['birth_year'] + 18
            grad_year_estimated = 1
        elif not grad_year and kwargs.get('age_at_death') and kwargs.get('death_year'):
            birth_year_est = kwargs['death_year'] - kwargs['age_at_death']
            grad_year = birth_year_est + 18
            grad_year_estimated = 1

        try:
            self.conn.execute("""
                INSERT INTO deceased (
                    first_name, last_name, maiden_name, full_name,
                    school_id, school_name_raw, city_raw, state_raw,
                    grad_year, grad_year_estimated, birth_year,
                    death_year, death_date, age_at_death,
                    cause_of_death, cause_category,
                    obituary_url, obituary_source, obituary_text,
                    notes, data_source, confidence_score
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                first_name, last_name, kwargs.get('maiden_name'), full_name,
                kwargs.get('school_id'), kwargs.get('school_name_raw'),
                kwargs.get('city_raw'), kwargs.get('state_raw'),
                grad_year, grad_year_estimated, kwargs.get('birth_year'),
                kwargs.get('death_year'), kwargs.get('death_date'),
                kwargs.get('age_at_death'),
                cause, cause_cat,
                kwargs.get('obituary_url'), kwargs.get('obituary_source'),
                kwargs.get('obituary_text'),
                kwargs.get('notes'), kwargs.get('data_source', 'scraper'),
                kwargs.get('confidence_score', 0.0)
            ))
            self.conn.commit()
            return self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        except Exception as e:
            print(f"Error adding deceased: {e}")
            return None

    def search_deceased(self, school_id=None, school_name=None, grad_year=None,
                        state=None, city=None, cause_category=None, limit=500):
        """Search deceased records with various filters."""
        query = "SELECT d.*, s.name as school_name, s.city as school_city, s.state_abbr FROM deceased d LEFT JOIN schools s ON d.school_id = s.id WHERE 1=1"
        params = []

        if school_id:
            query += " AND d.school_id = ?"
            params.append(school_id)
        if school_name:
            query += " AND (LOWER(s.name) LIKE ? OR LOWER(d.school_name_raw) LIKE ?)"
            params.extend([f"%{school_name.lower()}%"] * 2)
        if grad_year:
            query += " AND d.grad_year = ?"
            params.append(grad_year)
        if state:
            query += " AND (s.state_abbr = ? OR d.state_raw LIKE ?)"
            params.extend([state.upper(), f"%{state}%"])
        if city:
            query += " AND (LOWER(s.city) LIKE ? OR LOWER(d.city_raw) LIKE ?)"
            params.extend([f"%{city.lower()}%"] * 2)
        if cause_category:
            query += " AND d.cause_category = ?"
            params.append(cause_category)

        query += " ORDER BY d.last_name, d.first_name LIMIT ?"
        params.append(limit)

        return self.conn.execute(query, params).fetchall()

    def get_school_stats(self, school_id):
        """Get death statistics for a school."""
        stats = {}

        # Total deceased
        row = self.conn.execute("SELECT COUNT(*) as total FROM deceased WHERE school_id=?", (school_id,)).fetchone()
        stats['total'] = row['total']

        # By grad year
        rows = self.conn.execute(
            "SELECT grad_year, COUNT(*) as count FROM deceased WHERE school_id=? GROUP BY grad_year ORDER BY grad_year",
            (school_id,)
        ).fetchall()
        stats['by_year'] = {r['grad_year']: r['count'] for r in rows}

        # By cause
        rows = self.conn.execute(
            "SELECT cause_category, COUNT(*) as count FROM deceased WHERE school_id=? GROUP BY cause_category ORDER BY count DESC",
            (school_id,)
        ).fetchall()
        stats['by_cause'] = {r['cause_category']: r['count'] for r in rows}

        return stats

    # ── EXPORT ──

    def export_json(self, output_path="dcf_data.json"):
        """Export entire database to JSON for the website frontend."""
        records = self.conn.execute("""
            SELECT d.*, s.name as school_name, s.city as school_city, s.state_abbr
            FROM deceased d
            LEFT JOIN schools s ON d.school_id = s.id
            ORDER BY s.name, d.grad_year, d.last_name
        """).fetchall()

        data = []
        for r in records:
            data.append({
                'name': r['full_name'],
                'maiden': r['maiden_name'] or '',
                'school': r['school_name'] or r['school_name_raw'] or '',
                'town': f"{r['school_city'] or r['city_raw'] or ''}, {r['state_abbr'] or r['state_raw'] or ''}",
                'gradYear': r['grad_year'],
                'deathYear': r['death_year'],
                'age': r['age_at_death'],
                'cause': r['cause_of_death'] or '',
                'obituary': r['obituary_url'] or '',
                'notes': r['notes'] or '',
                'estimated': bool(r['grad_year_estimated']),
                'confidence': r['confidence_score']
            })

        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"Exported {len(data)} records to {output_path}")
        return data

    def get_stats(self):
        """Get overall database statistics."""
        stats = {}
        stats['total_deceased'] = self.conn.execute("SELECT COUNT(*) FROM deceased").fetchone()[0]
        stats['total_schools'] = self.conn.execute("SELECT COUNT(*) FROM schools").fetchone()[0]
        stats['total_schools_with_records'] = self.conn.execute(
            "SELECT COUNT(DISTINCT school_id) FROM deceased WHERE school_id IS NOT NULL"
        ).fetchone()[0]
        stats['states_covered'] = self.conn.execute(
            "SELECT COUNT(DISTINCT state_abbr) FROM schools"
        ).fetchone()[0]
        stats['year_range'] = self.conn.execute(
            "SELECT MIN(grad_year), MAX(grad_year) FROM deceased"
        ).fetchone()
        return stats

    # ── INTERNAL ──

    def _categorize_cause(self, cause):
        """Auto-categorize cause of death."""
        if not cause:
            return 'unknown'
        c = cause.lower()
        if any(w in c for w in ['cancer', 'leukemia', 'melanoma', 'tumor', 'lymphoma', 'carcinoma']):
            return 'cancer'
        if any(w in c for w in ['heart', 'cardiac', 'aneurysm', 'embolism', 'cardiovascular']):
            return 'heart'
        if any(w in c for w in ['accident', 'crash', 'drowning', 'motorcycle', 'fall']):
            return 'accident'
        if any(w in c for w in ['covid', 'coronavirus']):
            return 'covid'
        if any(w in c for w in ['overdose', 'opioid', 'fentanyl', 'heroin', 'drug']):
            return 'overdose'
        if any(w in c for w in ['shot', 'gun', 'violence', 'homicide', 'murder', 'stabbing', 'domestic']):
            return 'violence'
        if any(w in c for w in ['suicide', 'self-inflicted', 'took own']):
            return 'suicide'
        if any(w in c for w in ['stroke', 'als', 'alzheimer', 'parkinson', 'diabetes', 'kidney',
                                 'liver', 'cirrhosis', 'lupus', 'copd', 'pneumonia']):
            return 'disease'
        return 'other'

    def close(self):
        self.conn.close()


# ── QUICK TEST ──
if __name__ == "__main__":
    db = DCFDatabase("dcf.db")
    db.create_tables()

    # Add test schools
    lb_id = db.add_school("Long Branch High School", "Long Branch", "NJ")
    cr_id = db.add_school("Cranford High School", "Cranford", "NJ")
    sr_id = db.add_school("Shore Regional High School", "West Long Branch", "NJ")

    print(f"\nSchools added: Long Branch ({lb_id}), Cranford ({cr_id}), Shore Regional ({sr_id})")

    # Add a test record
    rec_id = db.add_deceased(
        "Anthony", "Morello",
        school_id=lb_id,
        grad_year=1980,
        death_year=2015,
        age_at_death=53,
        cause_of_death="Heart attack",
        obituary_url="https://legacy.com/obituaries/anthony-morello",
        notes="Owned a pizza shop on Broadway.",
        data_source="manual"
    )
    print(f"Test record added: ID {rec_id}")

    # Search
    results = db.search_deceased(school_id=lb_id)
    print(f"Search results for Long Branch: {len(results)} records")

    stats = db.get_stats()
    print(f"\nDatabase stats: {json.dumps(stats, indent=2)}")

    db.close()
    print("\nDatabase test complete!")
