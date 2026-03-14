"""
Dead Classmate Finder — Obituary Scraper
==========================================
Scrapes obituaries from public sources and attempts to
match deceased individuals to their high schools.

Supported sources:
  1. Legacy.com (largest obituary site)
  2. Tributes.com
  3. State death records (where publicly available)

Usage:
    python dcf_scraper.py --city "Long Branch" --state NJ
    python dcf_scraper.py --state NJ --batch
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import json
import argparse
import random
from datetime import datetime
from dcf_database import DCFDatabase


class ObitScraper:
    """Base scraper with common utilities."""

    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
    }

    # Common high school keywords to find in obituaries
    HS_KEYWORDS = [
        'high school', 'graduated from', 'class of', 'attended',
        'alumnus of', 'alumna of', 'alumni of'
    ]

    def __init__(self, db: DCFDatabase, delay_range=(2, 5)):
        self.db = db
        self.delay_range = delay_range
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def _delay(self):
        """Random delay between requests to be polite."""
        time.sleep(random.uniform(*self.delay_range))

    def _get(self, url, **kwargs):
        """Make a GET request with error handling."""
        try:
            resp = self.session.get(url, timeout=15, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.RequestException as e:
            print(f"  Request error: {e}")
            return None

    def _extract_age(self, text):
        """Extract age at death from obituary text."""
        patterns = [
            r'age[d]?\s+(\d{1,3})',
            r'(\d{1,3})\s*,?\s*(?:of|from)',
            r'(\d{1,3})\s*years?\s*old',
            r'born.*?died.*?(\d{1,3})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                age = int(match.group(1))
                if 15 <= age <= 110:
                    return age
        return None

    def _extract_death_year(self, text):
        """Extract year of death."""
        # Look for dates like "January 5, 2023" or "01/05/2023"
        patterns = [
            r'(?:died|passed|death).*?(\d{4})',
            r'(\d{1,2})[/-](\d{1,2})[/-](20\d{2})',
            r'(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+(20\d{2}|19\d{2})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                year = int(match.group(len(match.groups())))
                if 1980 <= year <= 2026:
                    return year
        return None

    def _extract_death_date(self, text):
        """Extract full death date if available."""
        months = {
            'january': '01', 'february': '02', 'march': '03', 'april': '04',
            'may': '05', 'june': '06', 'july': '07', 'august': '08',
            'september': '09', 'october': '10', 'november': '11', 'december': '12'
        }
        pattern = r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),?\s+((?:19|20)\d{2})'
        match = re.search(pattern, text.lower())
        if match:
            month = months[match.group(1)]
            day = match.group(2).zfill(2)
            year = match.group(3)
            return f"{year}-{month}-{day}"
        return None

    def _extract_high_school(self, text):
        """Try to extract high school name from obituary text."""
        patterns = [
            # "graduated from Lincoln High School"
            r'graduated?\s+(?:from\s+)?([A-Z][A-Za-z\s\'\-\.]+?)\s*(?:High School|H\.?S\.?)',
            # "graduate of Shore Regional High School"
            r'graduate\s+of\s+([A-Z][A-Za-z\s\'\-\.]+?)\s*(?:High School|H\.?S\.?)',
            # "attended / alumnus of"
            r'(?:attended|alumnus of|alumna of|alumni of)\s+([A-Z][A-Za-z\s\'\-\.]+?)\s*(?:High School|H\.?S\.?)',
            # "Class of 1985 at/from Lincoln High School"
            r'[Cc]lass\s+of\s+[\'"]?\d{2,4}[\'"]?\s+(?:at|from|of)\s+([A-Z][A-Za-z\s\'\-\.]+?)\s*(?:High School|H\.?S\.?)',
            # "Lincoln High School, Class of 1985" or "Lincoln High School class of"
            r'([A-Z][A-Za-z\s\'\-\.]+?)\s*High School\s*[,.]?\s*[Cc]lass\s+of',
            # Generic: find "XXXX High School" anywhere in text
            r'([A-Z][A-Za-z\s\'\-]+?)\s+High School',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                for g in groups:
                    if g and not g.isdigit() and len(g.strip()) > 2:
                        name = g.strip()
                        # Clean up leading words that aren't part of school name
                        noise = ['from', 'at', 'the', 'a', 'and', 'in', 'to']
                        words = name.split()
                        while words and words[0].lower() in noise:
                            words.pop(0)
                        name = ' '.join(words)
                        if len(name) > 2:
                            return name + " High School"
        return None

    def _extract_grad_year(self, text):
        """Try to extract graduating year from text."""
        patterns = [
            r'[Cc]lass\s+of\s+[\'"]?(\d{4})',
            r'[Cc]lass\s+of\s+[\'"]?(\d{2})\b',
            r'(\d{4})\s+graduate\s+of',
            r'graduated?\s+(?:from\s+)?.*?(?:in\s+)?(\d{4})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                year = int(match.group(1))
                if year < 100:
                    year += 1900 if year > 30 else 2000
                if 1950 <= year <= 2025:
                    return year
        return None

    def _extract_cause(self, text):
        """Try to extract cause of death from text."""
        t = text.lower()

        # Direct mentions
        cause_patterns = [
            (r'(?:died of|cause of death|after (?:a |battling )?(?:long |brave |courageous )?(?:battle with |fight with )?)([\w\s]+?)(?:\.|,|;|$)', None),
        ]

        # Keyword-based detection
        cause_map = [
            (['cancer', 'carcinoma', 'lymphoma', 'leukemia', 'melanoma', 'tumor'], 'Cancer'),
            (['heart attack', 'cardiac arrest', 'heart failure', 'heart disease'], 'Heart attack'),
            (['stroke', 'cerebrovascular'], 'Stroke'),
            (['covid', 'coronavirus'], 'COVID-19'),
            (['overdose', 'opioid', 'fentanyl', 'heroin'], 'Overdose'),
            (['car accident', 'auto accident', 'vehicle accident', 'car crash', 'traffic'], 'Car accident'),
            (['motorcycle accident', 'motorcycle crash'], 'Motorcycle accident'),
            (['drowning', 'drowned'], 'Drowning'),
            (['suicide', 'took his own', 'took her own', 'self-inflicted'], 'Suicide'),
            (['alzheimer', "alzheimer's"], "Alzheimer's disease"),
            (['als', 'amyotrophic'], 'ALS'),
            (['diabetes', 'diabetic'], 'Diabetes complications'),
            (['pneumonia'], 'Pneumonia'),
            (['cirrhosis', 'liver failure', 'liver disease'], 'Cirrhosis'),
            (['kidney', 'renal'], 'Kidney failure'),
        ]

        for keywords, cause in cause_map:
            for kw in keywords:
                if kw in t:
                    # Try to be more specific for cancer
                    if cause == 'Cancer':
                        cancer_types = {
                            'breast cancer': 'Breast cancer', 'lung cancer': 'Lung cancer',
                            'pancreatic cancer': 'Pancreatic cancer', 'colon cancer': 'Colon cancer',
                            'brain cancer': 'Brain cancer', 'ovarian cancer': 'Ovarian cancer',
                            'prostate cancer': 'Prostate cancer', 'liver cancer': 'Liver cancer',
                            'stomach cancer': 'Stomach cancer', 'cervical cancer': 'Cervical cancer',
                            'kidney cancer': 'Kidney cancer',
                        }
                        for ct_kw, ct_name in cancer_types.items():
                            if ct_kw in t:
                                return ct_name
                    return cause

        return None

    def _estimate_grad_year(self, death_year, age):
        """Estimate graduating year from death year and age."""
        if death_year and age:
            birth_year = death_year - age
            return birth_year + 18
        return None

    def _parse_name(self, full_name):
        """Split a full name into first, last, and maiden."""
        # Handle "née" or parenthetical maiden names
        maiden = None
        name_clean = full_name

        maiden_match = re.search(r'\((?:née|nee|born)\s+([^)]+)\)', full_name, re.I)
        if maiden_match:
            maiden = maiden_match.group(1).strip()
            name_clean = re.sub(r'\([^)]+\)', '', full_name).strip()

        parts = name_clean.split()
        if len(parts) >= 2:
            first = parts[0]
            last = parts[-1]
        elif len(parts) == 1:
            first = parts[0]
            last = ""
        else:
            first = ""
            last = ""

        return first, last, maiden


class LegacyScraper(ObitScraper):
    """Scraper for Legacy.com obituaries."""

    BASE_URL = "https://www.legacy.com"

    def search_by_location(self, city, state_abbr, max_pages=5):
        """Search Legacy.com obituaries by city and state."""
        print(f"\n{'='*60}")
        print(f"Scraping Legacy.com: {city}, {state_abbr}")
        print(f"{'='*60}")

        total_added = 0

        for page in range(1, max_pages + 1):
            print(f"\n  Page {page}...")
            url = f"{self.BASE_URL}/us/obituaries/{state_abbr.lower()}/{city.lower().replace(' ', '-')}/browse"
            params = {'page': page}

            resp = self._get(url, params=params)
            if not resp:
                break

            soup = BeautifulSoup(resp.text, 'html.parser')
            obit_links = soup.select('a[href*="/obituary/"]')

            if not obit_links:
                print("  No more obituaries found.")
                break

            for link in obit_links:
                obit_url = link.get('href', '')
                if not obit_url.startswith('http'):
                    obit_url = self.BASE_URL + obit_url

                result = self._scrape_obituary(obit_url, city, state_abbr)
                if result:
                    total_added += 1

                self._delay()

            # Log the scrape
            self.db.conn.execute("""
                INSERT INTO scrape_log (source, query, url, records_found, records_added)
                VALUES (?, ?, ?, ?, ?)
            """, ('legacy.com', f"{city}, {state_abbr}", url, len(obit_links), total_added))
            self.db.conn.commit()

        print(f"\n  Total records added: {total_added}")
        return total_added

    def _scrape_obituary(self, url, city, state_abbr):
        """Scrape a single obituary page."""
        resp = self._get(url)
        if not resp:
            return None

        soup = BeautifulSoup(resp.text, 'html.parser')

        # Get the obituary text
        obit_el = soup.select_one('.obituary-text, .obit-text, article, .entry-content')
        if not obit_el:
            return None

        obit_text = obit_el.get_text(separator=' ', strip=True)

        # Get the name
        name_el = soup.select_one('h1, .obit-name, .person-name')
        if not name_el:
            return None

        full_name = name_el.get_text(strip=True)
        first, last, maiden = self._parse_name(full_name)

        if not first or not last:
            return None

        # Extract info
        age = self._extract_age(obit_text)
        death_year = self._extract_death_year(obit_text)
        death_date = self._extract_death_date(obit_text)
        high_school = self._extract_high_school(obit_text)
        grad_year = self._extract_grad_year(obit_text)
        cause = self._extract_cause(obit_text)

        # Estimate grad year if we couldn't find it directly
        if not grad_year:
            grad_year = self._estimate_grad_year(death_year, age)

        # Only add if we have minimum info
        if not death_year:
            return None

        # Try to match to a school in our DB
        school_id = None
        confidence = 0.0

        if high_school:
            schools = self.db.find_school(name=high_school, state_abbr=state_abbr)
            if schools:
                school_id = schools[0]['id']
                confidence = 0.9
        elif city and state_abbr:
            # Try to match by city — find high schools in that city
            schools = self.db.find_school(city=city, state_abbr=state_abbr)
            if len(schools) == 1:
                school_id = schools[0]['id']
                confidence = 0.5  # Only one school in town, decent guess
            elif len(schools) > 1:
                confidence = 0.2  # Multiple schools, low confidence

        rec_id = self.db.add_deceased(
            first, last,
            maiden_name=maiden,
            school_id=school_id,
            school_name_raw=high_school,
            city_raw=city,
            state_raw=state_abbr,
            grad_year=grad_year,
            death_year=death_year,
            death_date=death_date,
            age_at_death=age,
            cause_of_death=cause,
            obituary_url=url,
            obituary_source='legacy.com',
            obituary_text=obit_text[:2000],  # Truncate long texts
            data_source='scraper',
            confidence_score=confidence
        )

        if rec_id:
            print(f"    + {full_name} (d.{death_year}, age {age}, {cause or 'unknown cause'})")
            return rec_id
        return None


class FindAGraveScraper(ObitScraper):
    """Scraper for FindAGrave.com."""

    BASE_URL = "https://www.findagrave.com"

    def search_by_location(self, city, state_abbr, birth_year_min=1962, birth_year_max=2007):
        """Search FindAGrave for people born in a range (graduating 1980-2025)."""
        print(f"\n{'='*60}")
        print(f"Scraping FindAGrave: {city}, {state_abbr}")
        print(f"  Birth year range: {birth_year_min}-{birth_year_max}")
        print(f"{'='*60}")

        total_added = 0

        # FindAGrave search URL
        url = f"{self.BASE_URL}/cgi-bin/fg.cgi"
        params = {
            'action': 'GetResults',
            'GSfn': '',
            'GSln': '',
            'GSbyrel': 'in',
            'GSby': birth_year_min,
            'GSdyrel': 'in',
            'GSdy': '',
            'GScntry': 4,  # USA
            'GSst': self._state_to_fag_code(state_abbr),
            'GSgrid': '',
            'df': 'all',
            'GSob': 'n',
        }

        resp = self._get(url, params=params)
        if not resp:
            return 0

        soup = BeautifulSoup(resp.text, 'html.parser')
        memorial_links = soup.select('a[href*="/memorial/"]')

        print(f"  Found {len(memorial_links)} memorials")

        for link in memorial_links[:50]:  # Limit to 50 per search
            mem_url = link.get('href', '')
            if not mem_url.startswith('http'):
                mem_url = self.BASE_URL + mem_url

            result = self._scrape_memorial(mem_url, city, state_abbr)
            if result:
                total_added += 1

            self._delay()

        print(f"\n  Total records added: {total_added}")
        return total_added

    def _scrape_memorial(self, url, city, state_abbr):
        """Scrape a single FindAGrave memorial page."""
        resp = self._get(url)
        if not resp:
            return None

        soup = BeautifulSoup(resp.text, 'html.parser')

        name_el = soup.select_one('#bio-name, h1')
        if not name_el:
            return None

        full_name = name_el.get_text(strip=True)
        first, last, maiden = self._parse_name(full_name)

        # Get birth/death dates
        bio_text = soup.get_text(separator=' ', strip=True)
        death_year = self._extract_death_year(bio_text)
        age = self._extract_age(bio_text)

        if not death_year:
            return None

        grad_year = self._estimate_grad_year(death_year, age)

        # Only interested in people who would have graduated 1980-2025
        if grad_year and (grad_year < 1980 or grad_year > 2025):
            return None

        rec_id = self.db.add_deceased(
            first, last,
            maiden_name=maiden,
            city_raw=city,
            state_raw=state_abbr,
            grad_year=grad_year,
            death_year=death_year,
            age_at_death=age,
            obituary_url=url,
            obituary_source='findagrave.com',
            data_source='scraper',
            confidence_score=0.1  # Low confidence — no school info
        )

        if rec_id:
            print(f"    + {full_name} (d.{death_year}, age {age})")
        return rec_id

    def _state_to_fag_code(self, state_abbr):
        """Convert state abbreviation to FindAGrave state code."""
        codes = {
            'AL':1,'AK':2,'AZ':3,'AR':4,'CA':5,'CO':6,'CT':7,'DE':8,'FL':9,'GA':10,
            'HI':11,'ID':12,'IL':13,'IN':14,'IA':15,'KS':16,'KY':17,'LA':18,'ME':19,
            'MD':20,'MA':21,'MI':22,'MN':23,'MS':24,'MO':25,'MT':26,'NE':27,'NV':28,
            'NH':29,'NJ':30,'NM':31,'NY':32,'NC':33,'ND':34,'OH':35,'OK':36,'OR':37,
            'PA':38,'RI':39,'SC':40,'SD':41,'TN':42,'TX':43,'UT':44,'VT':45,'VA':46,
            'WA':47,'WV':48,'WI':49,'WY':50,'DC':51
        }
        return codes.get(state_abbr.upper(), 30)


class SchoolMatcher:
    """
    Matches deceased records to high schools using:
    1. Direct mention of school in obituary
    2. City/town matching (if only one HS in that town)
    3. Age-based grad year estimation
    """

    def __init__(self, db: DCFDatabase):
        self.db = db

    def match_unmatched(self):
        """Try to match records that don't have a school_id."""
        unmatched = self.db.conn.execute(
            "SELECT * FROM deceased WHERE school_id IS NULL"
        ).fetchall()

        print(f"\nMatching {len(unmatched)} unmatched records...")
        matched = 0

        for rec in unmatched:
            school_id, confidence = self._try_match(rec)
            if school_id:
                self.db.conn.execute(
                    "UPDATE deceased SET school_id=?, confidence_score=? WHERE id=?",
                    (school_id, confidence, rec['id'])
                )
                matched += 1

        self.db.conn.commit()
        print(f"Matched {matched} of {len(unmatched)} records")
        return matched

    def _try_match(self, rec):
        """Try to match a single record to a school."""
        # Method 1: School name in obituary text
        if rec['obituary_text']:
            school_name = self._find_school_in_text(rec['obituary_text'])
            if school_name:
                schools = self.db.find_school(
                    name=school_name,
                    state_abbr=rec['state_raw']
                )
                if schools:
                    return schools[0]['id'], 0.85

        # Method 2: City match — if there's only one HS in the city
        if rec['city_raw'] and rec['state_raw']:
            schools = self.db.find_school(
                city=rec['city_raw'],
                state_abbr=rec['state_raw']
            )
            # Filter to only "High School" entries
            hs_schools = [s for s in schools if 'high school' in s['name'].lower()]
            if len(hs_schools) == 1:
                return hs_schools[0]['id'], 0.6
            elif len(hs_schools) == 0 and len(schools) == 1:
                return schools[0]['id'], 0.4

        return None, 0.0

    def _find_school_in_text(self, text):
        """Find school name mentioned in obituary text."""
        patterns = [
            r'graduated?\s+(?:from\s+)?([A-Z][A-Za-z\s\'.]+?)\s*(?:High School)',
            r'(?:attended)\s+([A-Z][A-Za-z\s\'.]+?)\s*(?:High School)',
            r'([A-Z][A-Za-z\s\'.]+?)\s*High School\s*[,.]?\s*[Cc]lass\s+of',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip()
                if len(name) > 2:
                    return name + " High School"
        return None


# ══════════════════════════════════════
# MAIN — CLI ENTRY POINT
# ══════════════════════════════════════

def load_nj_schools(db):
    """Pre-load NJ schools we're testing with."""
    nj_schools = [
        ("Long Branch High School", "Long Branch", "NJ"),
        ("Cranford High School", "Cranford", "NJ"),
        ("Shore Regional High School", "West Long Branch", "NJ"),
        ("Asbury Park High School", "Asbury Park", "NJ"),
        ("Red Bank Regional High School", "Little Silver", "NJ"),
        ("Rumson-Fair Haven Regional High School", "Rumson", "NJ"),
        ("Monmouth Regional High School", "Tinton Falls", "NJ"),
        ("Neptune High School", "Neptune", "NJ"),
        ("Ocean Township High School", "Oakhurst", "NJ"),
        ("Middletown High School South", "Middletown", "NJ"),
        ("Middletown High School North", "Middletown", "NJ"),
        ("Freehold Borough High School", "Freehold", "NJ"),
        ("Freehold Township High School", "Freehold", "NJ"),
        ("Manalapan High School", "Manalapan", "NJ"),
        ("Howell High School", "Howell", "NJ"),
        ("Wall High School", "Wall Township", "NJ"),
        ("Manasquan High School", "Manasquan", "NJ"),
        ("Matawan Regional High School", "Aberdeen", "NJ"),
        ("Keyport High School", "Keyport", "NJ"),
        ("Holmdel High School", "Holmdel", "NJ"),
        ("Colts Neck High School", "Colts Neck", "NJ"),
        ("Marlboro High School", "Marlboro", "NJ"),
        ("Henry Hudson Regional High School", "Highlands", "NJ"),
        ("Keansburg High School", "Keansburg", "NJ"),
        ("Union High School", "Union", "NJ"),
        ("Westfield High School", "Westfield", "NJ"),
        ("Scotch Plains-Fanwood High School", "Scotch Plains", "NJ"),
        ("Elizabeth High School", "Elizabeth", "NJ"),
        ("Linden High School", "Linden", "NJ"),
        ("Rahway High School", "Rahway", "NJ"),
        ("Roselle Park High School", "Roselle Park", "NJ"),
    ]

    print(f"Loading {len(nj_schools)} NJ schools...")
    for name, city, state in nj_schools:
        db.add_school(name, city, state)
    print("Done.\n")


def main():
    parser = argparse.ArgumentParser(description="Dead Classmate Finder — Obituary Scraper")
    parser.add_argument('--city', type=str, help='City to search')
    parser.add_argument('--state', type=str, help='State abbreviation (e.g. NJ)')
    parser.add_argument('--source', type=str, default='legacy', choices=['legacy', 'findagrave', 'all'],
                        help='Which source to scrape')
    parser.add_argument('--pages', type=int, default=3, help='Max pages to scrape per search')
    parser.add_argument('--db', type=str, default='dcf.db', help='Database path')
    parser.add_argument('--init', action='store_true', help='Initialize database and load schools')
    parser.add_argument('--match', action='store_true', help='Run school matcher on unmatched records')
    parser.add_argument('--export', type=str, help='Export to JSON file')
    parser.add_argument('--stats', action='store_true', help='Show database statistics')
    parser.add_argument('--demo', action='store_true', help='Load demo data for testing')

    args = parser.parse_args()

    db = DCFDatabase(args.db)

    if args.init:
        db.create_tables()
        load_nj_schools(db)

    if args.demo:
        load_demo_data(db)

    if args.city and args.state:
        if args.source in ('legacy', 'all'):
            scraper = LegacyScraper(db)
            scraper.search_by_location(args.city, args.state, max_pages=args.pages)

        if args.source in ('findagrave', 'all'):
            scraper = FindAGraveScraper(db)
            scraper.search_by_location(args.city, args.state)

    if args.match:
        matcher = SchoolMatcher(db)
        matcher.match_unmatched()

    if args.export:
        db.export_json(args.export)

    if args.stats:
        stats = db.get_stats()
        print(f"\n{'='*40}")
        print(f"DATABASE STATISTICS")
        print(f"{'='*40}")
        print(f"Total deceased records: {stats['total_deceased']}")
        print(f"Total schools:         {stats['total_schools']}")
        print(f"Schools with records:  {stats['total_schools_with_records']}")
        print(f"States covered:        {stats['states_covered']}")
        if stats['year_range'][0]:
            print(f"Year range:            {stats['year_range'][0]} - {stats['year_range'][1]}")

    db.close()


def load_demo_data(db):
    """Load demo data matching the website prototype."""
    db.create_tables()
    load_nj_schools(db)

    # Get school IDs
    lb = db.find_school(name="Long Branch High School", state_abbr="NJ")
    cr = db.find_school(name="Cranford High School", state_abbr="NJ")
    sr = db.find_school(name="Shore Regional High School", state_abbr="NJ")

    lb_id = lb[0]['id'] if lb else None
    cr_id = cr[0]['id'] if cr else None
    sr_id = sr[0]['id'] if sr else None

    demo_records = [
        # Long Branch HS
        ("Anthony", "Morello", lb_id, 1980, 2015, 53, "Heart attack", "Owned a pizza shop on Broadway."),
        ("Diane", "Russo", lb_id, 1980, 2019, 57, "Ovarian cancer", "Hairdresser for 30 years."),
        ("Robert", "Cascone", lb_id, 1981, 2020, 57, "COVID-19", "Plumber. Union man."),
        ("Theresa", "Munoz", lb_id, 1981, 2018, 55, "Breast cancer", "Monmouth Medical Center."),
        ("Vincent", "DeLuca", lb_id, 1982, 2021, 57, "Liver cancer", "Bartender at The Brighton Bar."),
        ("Joseph", "Napolitano", lb_id, 1985, 2020, 53, "COVID-19", "Ran a deli on Westwood Ave."),
        ("Marie", "Donnelly", lb_id, 1985, 2021, 54, "Brain aneurysm", "Nurse at Jersey Shore Medical."),
        ("Darnell", "Washington", lb_id, 1985, 2014, 47, "Gun violence", "Youth basketball coach."),
        ("Raymond", "Cruz", lb_id, 1988, 2019, 49, "Opioid overdose", "Carpenter. Was in recovery."),
        ("Jason", "Ramos", lb_id, 1995, 2020, 43, "Opioid overdose", "Talented guitar player."),
        ("Justin", "Torres", lb_id, 2000, 2023, 41, "Fentanyl overdose", "Promising artist."),
        ("Kayla", "Bennett", lb_id, 2010, 2023, 31, "Suicide", "If you need help, call 988."),

        # Cranford HS
        ("Thomas", "Kowalczyk", cr_id, 1980, 2016, 54, "Colon cancer", "Worked for PSE&G 30 years."),
        ("Gary", "Wozniak", cr_id, 1981, 2019, 56, "Heart attack", "Football coach at CHS."),
        ("James", "Foley", cr_id, 1985, 2021, 54, "Heart attack", "NJ Transit conductor."),
        ("Catherine", "Daly", cr_id, 1985, 2020, 53, "COVID-19", "Nurse at Overlook Hospital."),
        ("Keith", "Donovan", cr_id, 1988, 2022, 52, "ALS", "Software engineer."),
        ("Michael", "Sabo", cr_id, 1995, 2020, 43, "Suicide", "Iraq veteran. Call 988 for help."),
        ("Samantha", "Rizzo", cr_id, 2008, 2024, 34, "Suicide", "Struggled with depression."),

        # Shore Regional HS
        ("Ronald", "Tice", sr_id, 1980, 2014, 52, "Heart attack", "Long Branch boardwalk."),
        ("Deborah", "Corrigan", sr_id, 1980, 2020, 58, "COVID-19", "Secretary at Shore Regional."),
        ("Susan", "Applegate", sr_id, 1985, 2023, 56, "Pancreatic cancer", "Bank manager."),
        ("Thomas", "McAllister", sr_id, 1985, 2016, 49, "Motorcycle accident", "Rode bikes every weekend."),
        ("Kevin", "Dowd", sr_id, 1988, 2019, 49, "Opioid overdose", "Injury led to pills led to heroin."),
        ("Derek", "Scanlon", sr_id, 1995, 2021, 44, "Fentanyl overdose", "Was clean 2 years before relapsing."),
        ("Tyler", "Brennan", sr_id, 2010, 2023, 31, "Fentanyl overdose", "Thought it was a Percocet."),
    ]

    print(f"\nLoading {len(demo_records)} demo records...")
    for first, last, school_id, grad, death, age, cause, notes in demo_records:
        db.add_deceased(
            first, last,
            school_id=school_id,
            grad_year=grad,
            death_year=death,
            age_at_death=age,
            cause_of_death=cause,
            notes=notes,
            data_source='demo',
            confidence_score=1.0
        )
    db.conn.commit()
    print("Demo data loaded.\n")


if __name__ == "__main__":
    main()
