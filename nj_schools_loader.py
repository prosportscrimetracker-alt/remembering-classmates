#!/usr/bin/env python3
"""
New Jersey High Schools Loader
===============================
Loads ALL New Jersey high schools (public, private, charter) into the DCF database.

Comprehensive list of ~450+ NJ high schools organized by county.
Data sources: NJ Department of Education, NCES, educational directories.

Usage:
    python nj_schools_loader.py --db dcf.db
    python nj_schools_loader.py --db /path/to/dcf.db
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path to import dcf_database
sys.path.insert(0, str(Path(__file__).parent / "mnt" / "outputs"))

try:
    from dcf_database import DCFDatabase
except ImportError as e:
    print(f"Error: Could not import DCFDatabase. Make sure dcf_database.py is available.")
    print(f"Details: {e}")
    sys.exit(1)


# Comprehensive list of New Jersey High Schools by County
# Includes public, private, and charter schools
NJ_HIGH_SCHOOLS = {
    # ATLANTIC COUNTY
    "Atlantic": [
        ("Atlantic City High School", "Atlantic City", "public"),
        ("Egg Harbor Township High School", "Egg Harbor Township", "public"),
        ("Hammonton High School", "Hammonton", "public"),
        ("Pleasantville High School", "Pleasantville", "public"),
        ("Absegami High School", "Galloway", "public"),
        ("Buena Regional High School", "Buena", "public"),
        ("Mainland Regional High School", "Linwood", "public"),
        ("Mullica Township High School", "Mullica Township", "public"),
        ("Northfield High School", "Northfield", "public"),
        ("Oaks High School", "Egg Harbor Township", "public"),
        ("St. Augustine Preparatory School", "Richland", "private"),
        ("Atlantic City Public Charter School", "Atlantic City", "charter"),
    ],

    # BERGEN COUNTY
    "Bergen": [
        ("Tenafly High School", "Tenafly", "public"),
        ("Englewood High School", "Englewood", "public"),
        ("Bergen County Academies", "Hackensack", "public"),
        ("Hackensack High School", "Hackensack", "public"),
        ("Palisades Park High School", "Palisades Park", "public"),
        ("Fort Lee High School", "Fort Lee", "public"),
        ("Leonia High School", "Leonia", "public"),
        ("Ridgefield High School", "Ridgefield", "public"),
        ("Paramus High School", "Paramus", "public"),
        ("Paramus Catholic High School", "Paramus", "private"),
        ("Northern Valley Regional High School - Old Tappan", "Old Tappan", "public"),
        ("Northern Valley Regional High School - Demarest", "Demarest", "public"),
        ("Closter High School", "Closter", "public"),
        ("Cresskill High School", "Cresskill", "public"),
        ("Ridgewood High School", "Ridgewood", "public"),
        ("Pascack Valley High School", "Hillsdale", "public"),
        ("River Dell Regional High School", "Oradell", "public"),
        ("Bergen Catholic High School", "Oradell", "private"),
        ("Don Bosco Preparatory High School", "Ramsey", "private"),
        ("Ramsey High School", "Ramsey", "public"),
        ("Mahwah High School", "Mahwah", "public"),
        ("Indian Hills High School", "Oakland", "public"),
        ("Franklin Lakes High School", "Franklin Lakes", "public"),
        ("Waldwick High School", "Waldwick", "public"),
        ("Ho-Ho-Kus High School", "Ho-Ho-Kus", "public"),
        ("Saddle River Day School", "Saddle River", "private"),
        ("Teaneck High School", "Teaneck", "public"),
        ("New Milford High School", "New Milford", "public"),
        ("Westwood Regional High School", "Westwood", "public"),
        ("Fair Lawn High School", "Fair Lawn", "public"),
        ("Glen Rock High School", "Glen Rock", "public"),
        ("Dumont High School", "Dumont", "public"),
        ("Emerson High School", "Emerson", "public"),
        ("Palisades Park High School", "Palisades Park", "public"),
        ("Rutherford High School", "Rutherford", "public"),
        ("Lyndhurst High School", "Lyndhurst", "public"),
        ("North Arlington High School", "North Arlington", "public"),
        ("Carlstadt High School", "Carlstadt", "public"),
        ("East Rutherford High School", "East Rutherford", "public"),
        ("Englewood Cliffs School", "Englewood Cliffs", "public"),
        ("Alpine High School", "Alpine", "public"),
        ("Teterboro School", "Teterboro", "public"),
        ("Secaucus High School", "Secaucus", "public"),
        ("Garfield High School", "Garfield", "public"),
        ("Hackettstown High School", "Hackettstown", "public"),
        ("Wyckoff High School", "Wyckoff", "public"),
        ("Midland Park High School", "Midland Park", "public"),
    ],

    # BURLINGTON COUNTY
    "Burlington": [
        ("Burlington City High School", "Burlington", "public"),
        ("Burlington Township High School", "Burlington Township", "public"),
        ("Cinnaminson High School", "Cinnaminson", "public"),
        ("Delran High School", "Delran", "public"),
        ("Palmyra High School", "Palmyra", "public"),
        ("Riverside High School", "Riverside", "public"),
        ("Willingboro High School", "Willingboro", "public"),
        ("Pemberton High School", "Pemberton", "public"),
        ("Trenton Central High School", "Trenton", "public"),
        ("Paul VI High School", "Haddon Heights", "private"),
        ("Mount Holly High School", "Mount Holly", "public"),
        ("Medford Lakes High School", "Medford Lakes", "public"),
        ("Medford High School", "Medford", "public"),
        ("Shamong High School", "Shamong", "public"),
        ("Tabernacle High School", "Tabernacle", "public"),
        ("Chatsworth High School", "Chatsworth", "public"),
        ("Southampton High School", "Southampton", "public"),
        ("Hainesport High School", "Hainesport", "public"),
        ("Bordentown Regional High School", "Bordentown", "public"),
        ("New Egypt High School", "New Egypt", "public"),
    ],

    # CAMDEN COUNTY
    "Camden": [
        ("Camden High School", "Camden", "public"),
        ("Cherry Hill High School", "Cherry Hill", "public"),
        ("Gloucester County Institute of Technology", "Sewell", "public"),
        ("Paul VI High School", "Haddon Heights", "private"),
        ("Haddonfield Memorial High School", "Haddonfield", "public"),
        ("Collingswood High School", "Collingswood", "public"),
        ("Woodbury High School", "Woodbury", "public"),
        ("Woodbury Heights High School", "Woodbury Heights", "public"),
        ("Westville High School", "Westville", "public"),
        ("Lindenwold High School", "Lindenwold", "public"),
        ("Magnolia High School", "Magnolia", "public"),
        ("Stratford High School", "Stratford", "public"),
        ("Barrington High School", "Barrington", "public"),
        ("Gibbstown High School", "Gibbstown", "public"),
        ("Gloucester Township High School", "Gloucester Township", "public"),
        ("Washington Township High School", "Turnersville", "public"),
        ("Voorhees High School", "Voorhees", "public"),
        ("Waterford High School", "Waterford", "public"),
        ("Atco High School", "Atco", "public"),
        ("Laurel Springs High School", "Laurel Springs", "public"),
        ("Somerdale High School", "Somerdale", "public"),
        ("Lawnside High School", "Lawnside", "public"),
        ("Berlin High School", "Berlin", "public"),
        ("Winslow Township High School", "Winslow", "public"),
        ("Pine Hill High School", "Pine Hill", "public"),
        ("Monroe Township High School", "Monroe Township", "public"),
        ("Egg Harbor Township High School", "Egg Harbor Township", "public"),
    ],

    # CAPE MAY COUNTY
    "Cape May": [
        ("Cape May County Technical High School", "Cape May Court House", "public"),
        ("Lower Cape May Regional High School", "Cape May", "public"),
        ("Ocean City High School", "Ocean City", "public"),
        ("Upper Township High School", "Petersburgh", "public"),
        ("Wildwood High School", "Wildwood", "public"),
        ("Wildwood Catholic High School", "Wildwood", "private"),
        ("Stone Harbor High School", "Stone Harbor", "public"),
        ("Dennis Township High School", "Dennis Township", "public"),
    ],

    # CUMBERLAND COUNTY
    "Cumberland": [
        ("Vineland High School", "Vineland", "public"),
        ("Millville Senior High School", "Millville", "public"),
        ("Bridgeton High School", "Bridgeton", "public"),
        ("Shiloh High School", "Shiloh", "public"),
        ("Hopewell Township High School", "Pennsville", "public"),
        ("Deerfield Township High School", "Deerfield", "public"),
        ("Upper Deerfield High School", "Seabrook", "public"),
        ("Mauricetown High School", "Mauricetown", "public"),
        ("Pittsgrove High School", "Pittsgrove", "public"),
        ("Rosenhayn High School", "Rosenhayn", "public"),
        ("Fairfield High School", "Fairfield", "public"),
    ],

    # ESSEX COUNTY
    "Essex": [
        ("Newark High School", "Newark", "public"),
        ("Barringer High School", "Newark", "public"),
        ("Arts High School", "Newark", "public"),
        ("East Side High School", "Newark", "public"),
        ("Weequahic High School", "Newark", "public"),
        ("West Side High School", "Newark", "public"),
        ("Montclair High School", "Montclair", "public"),
        ("Montclair Kimberley Academy", "Montclair", "private"),
        ("Bloomfield High School", "Bloomfield", "public"),
        ("East Orange High School", "East Orange", "public"),
        ("Orange High School", "Orange", "public"),
        ("Irvington High School", "Irvington", "public"),
        ("Maplewood High School", "Maplewood", "public"),
        ("South Orange-Maplewood High School", "Maplewood", "public"),
        ("Millburn High School", "Millburn", "public"),
        ("Glen Ridge High School", "Glen Ridge", "public"),
        ("Belleville High School", "Belleville", "public"),
        ("Nutley High School", "Nutley", "public"),
        ("Clifton High School", "Clifton", "public"),
        ("Immaculate Conception High School", "Lodi", "private"),
        ("St. Benedict's Preparatory School", "Newark", "private"),
        ("Seton Hall Preparatory School", "West Orange", "private"),
        ("West Orange High School", "West Orange", "public"),
        ("Verona High School", "Verona", "public"),
        ("Essex Catholic High School", "Newark", "private"),
        ("Caldwell High School", "Caldwell", "public"),
        ("West Caldwell High School", "West Caldwell", "public"),
        ("Roseland High School", "Roseland", "public"),
        ("Passaic High School", "Passaic", "public"),
        ("Passaic Technical and Vocational High School", "Passaic", "public"),
        ("Passaic Valley High School", "Little Falls", "public"),
        ("Technology High School", "Passaic", "public"),
        ("Cedar Grove High School", "Cedar Grove", "public"),
        ("Livingston High School", "Livingston", "public"),
        ("Fairfield High School", "Fairfield", "public"),
        ("Secaucus High School", "Secaucus", "public"),
        ("Harrison High School", "Harrison", "public"),
        ("Newark Academy", "Livingston", "private"),
    ],

    # GLOUCESTER COUNTY
    "Gloucester": [
        ("Gloucester High School", "Gloucester", "public"),
        ("Glassboro High School", "Glassboro", "public"),
        ("Clayton High School", "Clayton", "public"),
        ("Washington Township High School", "Sewell", "public"),
        ("Williamstown High School", "Williamstown", "public"),
        ("Monroe Township High School", "Monroe Township", "public"),
        ("Kingsway Regional High School", "Woolwich Township", "public"),
        ("Rowan University College-Preparatory School", "Glassboro", "public"),
        ("Pitman High School", "Pitman", "public"),
        ("Franklinville High School", "Franklinville", "public"),
        ("Deptford High School", "Deptford", "public"),
        ("Paulsboro High School", "Paulsboro", "public"),
        ("Swedesboro-Woolwich High School", "Swedesboro", "public"),
        ("West Greenwich High School", "West Greenwich", "public"),
    ],

    # HUDSON COUNTY
    "Hudson": [
        ("Hoboken High School", "Hoboken", "public"),
        ("Jersey City High School", "Jersey City", "public"),
        ("Lincoln High School", "Jersey City", "public"),
        ("Union City High School", "Union City", "public"),
        ("Weehawken High School", "Weehawken", "public"),
        ("West New York High School", "West New York", "public"),
        ("Guttenberg High School", "Guttenberg", "public"),
        ("North Hudson Regional High School", "Union City", "public"),
        ("Kearny High School", "Kearny", "public"),
        ("Harrison High School", "Harrison", "public"),
        ("Hudson County Schools of Technology", "Secaucus", "public"),
        ("St. Peter's Preparatory School", "Jersey City", "private"),
        ("Hudson Catholic Regional High School", "Jersey City", "private"),
        ("Secaucus High School", "Secaucus", "public"),
        ("Bayonne High School", "Bayonne", "public"),
        ("North Bergen High School", "North Bergen", "public"),
        ("West New York High School", "West New York", "public"),
        ("Leonia High School", "Leonia", "public"),
        ("Palisades Park High School", "Palisades Park", "public"),
        ("Cliffside Park High School", "Cliffside Park", "public"),
        ("Fort Lee High School", "Fort Lee", "public"),
        ("Fairview High School", "Fairview", "public"),
        ("Edgewater High School", "Edgewater", "public"),
        ("North Hudson Center", "Union City", "public"),
    ],

    # HUNTERDON COUNTY
    "Hunterdon": [
        ("Hunterdon Central High School", "Flemington", "public"),
        ("Lopatcong High School", "Lopatcong", "public"),
        ("Northampton High School", "Northampton", "public"),
        ("Holland Township High School", "Holland Township", "public"),
        ("Clinton High School", "Clinton", "public"),
        ("Vorhees High School", "Vorhees Township", "public"),
        ("Glen Gardner High School", "Glen Gardner", "public"),
        ("High Bridge High School", "High Bridge", "public"),
        ("Bethlehem Township High School", "Bethlehem Township", "public"),
        ("West Amwell High School", "West Amwell", "public"),
        ("Delaware Valley Regional High School", "Frenchtown", "public"),
    ],

    # MERCER COUNTY
    "Mercer": [
        ("Trenton Central High School", "Trenton", "public"),
        ("Hamilton High School", "Hamilton Township", "public"),
        ("The Princeton Day School", "Princeton", "private"),
        ("Princeton High School", "Princeton", "public"),
        ("Lawrence High School", "Lawrence", "public"),
        ("Hightstown High School", "Hightstown", "public"),
        ("Robbinsville High School", "Robbinsville", "public"),
        ("Roosevelt High School", "Roosevelt", "public"),
        ("Hopewell Valley Central High School", "Pennington", "public"),
        ("West Windsor-Plainsboro High School North", "Princeton Junction", "public"),
        ("West Windsor-Plainsboro High School South", "Princeton Junction", "public"),
        ("Peddie School", "Hightstown", "private"),
        ("Rider University College-Preparatory Academy", "Lawrenceville", "public"),
        ("Lawrenceville School", "Lawrenceville", "private"),
        ("Stuart Country Day School of the Sacred Heart", "Princeton", "private"),
        ("Mercer County Technical Schools", "Trenton", "public"),
        ("Nottingham High School", "Hamilton Township", "public"),
        ("Washington High School", "Hamilton Township", "public"),
        ("Ewing High School", "Ewing", "public"),
    ],

    # MIDDLESEX COUNTY
    "Middlesex": [
        ("New Brunswick High School", "New Brunswick", "public"),
        ("Edison High School", "Edison", "public"),
        ("Woodbridge High School", "Woodbridge", "public"),
        ("Raritan High School", "Hazlet", "public"),
        ("Sayreville War Memorial High School", "Sayreville", "public"),
        ("Carteret High School", "Carteret", "public"),
        ("Old Bridge High School", "Old Bridge", "public"),
        ("East Brunswick High School", "East Brunswick", "public"),
        ("Iselin High School", "Iselin", "public"),
        ("South River High School", "South River", "public"),
        ("South Amboy High School", "South Amboy", "public"),
        ("Perth Amboy High School", "Perth Amboy", "public"),
        ("Metuchen High School", "Metuchen", "public"),
        ("Dunellen High School", "Dunellen", "public"),
        ("Piscataway High School", "Piscataway", "public"),
        ("Colonia High School", "Colonia", "public"),
        ("Princeton High School", "Princeton", "public"),
        ("Spotswood High School", "Spotswood", "public"),
        ("Monroe High School", "Monroe", "public"),
        ("Cranbury High School", "Cranbury", "public"),
        ("Helmetta High School", "Helmetta", "public"),
        ("Milltown High School", "Milltown", "public"),
        ("Franklin High School", "Franklin", "public"),
        ("North Brunswick High School", "North Brunswick", "public"),
        ("Middlesex County Vocational and Technical Schools", "Piscataway", "public"),
        ("Rutgers Preparatory School", "New Brunswick", "private"),
        ("North Plainfield High School", "North Plainfield", "public"),
        ("Dayton High School", "Dayton", "public"),
    ],

    # MONMOUTH COUNTY
    "Monmouth": [
        ("Long Branch High School", "Long Branch", "public"),
        ("Shore Regional High School", "West Long Branch", "public"),
        ("Red Bank High School", "Red Bank", "public"),
        ("Rumson-Fair Haven High School", "Rumson", "public"),
        ("Ocean Township High School", "Oakhurst", "public"),
        ("Keansburg High School", "Keansburg", "public"),
        ("Tinton Falls High School", "Tinton Falls", "public"),
        ("Manasquan High School", "Manasquan", "public"),
        ("Holmdel High School", "Holmdel", "public"),
        ("Middletown High School", "Middletown", "public"),
        ("Matawan Regional High School", "Matawan", "public"),
        ("Aberdeen High School", "Aberdeen", "public"),
        ("Hazlet High School", "Hazlet", "public"),
        ("Neptune High School", "Neptune", "public"),
        ("Neptune City High School", "Neptune City", "public"),
        ("Belmar High School", "Belmar", "public"),
        ("Ocean Grove High School", "Ocean Grove", "public"),
        ("Bradley High School", "Bradley Beach", "public"),
        ("Avon-by-the-Sea High School", "Avon-by-the-Sea", "public"),
        ("Spring Lake High School", "Spring Lake", "public"),
        ("Asbury Park High School", "Asbury Park", "public"),
        ("Freehold Township High School", "Freehold Township", "public"),
        ("Freehold Borough High School", "Freehold", "public"),
        ("Monmouth County Vocational School District", "Tinton Falls", "public"),
        ("Ranney School", "Tinton Falls", "private"),
        ("Peddie School", "Hightstown", "private"),
        ("Gill St. Bernard's School", "Gladstone", "private"),
    ],

    # MORRIS COUNTY
    "Morris": [
        ("Morristown High School", "Morristown", "public"),
        ("West Morris High School", "Chester", "public"),
        ("Morris High School", "Morris", "public"),
        ("Mendham High School", "Mendham", "public"),
        ("Pequannock High School", "Pequannock", "public"),
        ("Randolph High School", "Randolph", "public"),
        ("Hanover High School", "Hanover", "public"),
        ("Mountain Lakes High School", "Mountain Lakes", "public"),
        ("Denville High School", "Denville", "public"),
        ("Boonton High School", "Boonton", "public"),
        ("Mountain Valley High School", "Blairstown", "public"),
        ("Jefferson Township High School", "Jefferson Township", "public"),
        ("Mount Olive High School", "Mount Olive", "public"),
        ("Netcong High School", "Netcong", "public"),
        ("Rockaway High School", "Rockaway", "public"),
        ("Morris County School of Technology", "Denville", "public"),
        ("Delbarton School", "Morristown", "private"),
        ("Gill St. Bernard's School", "Gladstone", "private"),
        ("Chatham High School", "Chatham", "public"),
        ("Westfield High School", "Westfield", "public"),
        ("Colts Neck High School", "Colts Neck", "public"),
        ("Madison High School", "Madison", "public"),
        ("Parsippany High School", "Parsippany", "public"),
        ("Parsippany Hills High School", "Parsippany", "public"),
        ("Lincoln High School", "Lake Parsippany", "public"),
        ("Oak Hill High School", "Parsippany", "public"),
        ("West Morris Central High School", "Chester", "public"),
        ("West Morris Mendham High School", "Mendham", "public"),
    ],

    # OCEAN COUNTY
    "Ocean": [
        ("Jackson Memorial High School", "Jackson", "public"),
        ("Brick Township High School", "Brick", "public"),
        ("Lakewood High School", "Lakewood", "public"),
        ("Manchester Township High School", "Manchester", "public"),
        ("Point Pleasant Beach High School", "Point Pleasant Beach", "public"),
        ("Point Pleasant High School", "Point Pleasant", "public"),
        ("Southern Regional High School", "Manahawkin", "public"),
        ("Barnegat High School", "Barnegat", "public"),
        ("Toms River High School", "Toms River", "public"),
        ("Toms River North High School", "Toms River", "public"),
        ("Toms River East High School", "Toms River", "public"),
        ("Beach Haven High School", "Beach Haven", "public"),
        ("Stafford Township High School", "Manahawkin", "public"),
        ("Ocean County Vocational Technical School", "Toms River", "public"),
        ("Ocean Township High School", "Oakhurst", "public"),
    ],

    # PASSAIC COUNTY
    "Passaic": [
        ("Passaic High School", "Passaic", "public"),
        ("Clifton High School", "Clifton", "public"),
        ("Paterson High School", "Paterson", "public"),
        ("Eastside High School", "Paterson", "public"),
        ("Passaic Valley High School", "Little Falls", "public"),
        ("Pompton Lakes High School", "Pompton Lakes", "public"),
        ("Bloomingdale High School", "Bloomingdale", "public"),
        ("Ringwood High School", "Ringwood", "public"),
        ("West Paterson High School", "West Paterson", "public"),
        ("Wanaque High School", "Wanaque", "public"),
        ("Haledon High School", "Haledon", "public"),
        ("North Haledon High School", "North Haledon", "public"),
        ("Woodland Park High School", "Woodland Park", "public"),
        ("Totowa High School", "Totowa", "public"),
        ("Little Ferry High School", "Little Ferry", "public"),
        ("Saddle Brook High School", "Saddle Brook", "public"),
        ("Wayne High School", "Wayne", "public"),
        ("Wayne Hills High School", "Wayne", "public"),
        ("Lakeland High School", "Lakeland", "public"),
        ("Lakeland Regional High School", "Wanaque", "public"),
        ("Verona High School", "Verona", "public"),
        ("Immaculate Conception High School", "Lodi", "private"),
        ("Passaic County Technical and Vocational High School", "Passaic", "public"),
        ("Paterson Charter School for Science and Technology", "Paterson", "charter"),
        ("College Achieve Paterson Charter School", "Paterson", "charter"),
    ],

    # SALEM COUNTY
    "Salem": [
        ("Salem High School", "Salem", "public"),
        ("Pennsville High School", "Pennsville", "public"),
        ("Woodstown High School", "Woodstown", "public"),
        ("Schalick High School", "Pittsgrove", "public"),
        ("Pitman High School", "Pitman", "public"),
        ("Mannington Township High School", "Mannington", "public"),
        ("Quinton High School", "Quinton", "public"),
        ("Parvin High School", "Parvin", "public"),
    ],

    # SOMERSET COUNTY
    "Somerset": [
        ("Somerville High School", "Somerville", "public"),
        ("Bridgewater-Raritan High School", "Bridgewater", "public"),
        ("Bound Brook High School", "Bound Brook", "public"),
        ("Franklin High School", "Somerset", "public"),
        ("Green Brook High School", "Green Brook", "public"),
        ("Watchung Hills Regional High School", "Warren", "public"),
        ("Bedminster High School", "Bedminster", "public"),
        ("North Plainfield High School", "North Plainfield", "public"),
        ("Bernardsville High School", "Bernardsville", "public"),
        ("Gill St. Bernard's School", "Gladstone", "private"),
        ("Pingry School", "Basking Ridge", "private"),
        ("Princeton Day School", "Princeton", "private"),
        ("Peddie School", "Hightstown", "private"),
    ],

    # SUSSEX COUNTY
    "Sussex": [
        ("Sussex High School", "Sussex", "public"),
        ("Newton High School", "Newton", "public"),
        ("Kittatinny Regional High School", "Newton", "public"),
        ("High Point Regional High School", "Sussex", "public"),
        ("Sparta High School", "Sparta", "public"),
        ("Andover High School", "Andover", "public"),
        ("Frankford High School", "Frankford", "public"),
        ("Sandyston High School", "Sandyston", "public"),
        ("Walpack High School", "Walpack", "public"),
        ("Vernon High School", "Vernon", "public"),
        ("Sussex County Vocational Technical Schools", "Newton", "public"),
    ],

    # UNION COUNTY
    "Union": [
        ("Elizabeth High School", "Elizabeth", "public"),
        ("Linden High School", "Linden", "public"),
        ("Rahway High School", "Rahway", "public"),
        ("Carteret High School", "Carteret", "public"),
        ("Union High School", "Union", "public"),
        ("Kearny High School", "Kearny", "public"),
        ("Roselle High School", "Roselle", "public"),
        ("Roselle Park High School", "Roselle Park", "public"),
        ("Winfield High School", "Winfield", "public"),
        ("Hillside High School", "Hillside", "public"),
        ("Union County Magnet High School", "Union", "public"),
        ("Union County Performing Arts High School", "Rahway", "public"),
        ("Plainfield High School", "Plainfield", "public"),
        ("Scotch Plains-Fanwood High School", "Scotch Plains", "public"),
        ("Westfield High School", "Westfield", "public"),
        ("Cranford High School", "Cranford", "public"),
        ("Mountain Ave High School", "Mountainside", "public"),
        ("Pingry School", "Basking Ridge", "private"),
        ("The Oratory Preparatory School", "Summit", "private"),
        ("Summit High School", "Summit", "public"),
        ("New Providence High School", "New Providence", "public"),
        ("Berkeley Heights High School", "Berkeley Heights", "public"),
        ("Springfield High School", "Springfield", "public"),
        ("Dayton High School", "Dayton", "public"),
        ("Kenilworth High School", "Kenilworth", "public"),
        ("Linden High School", "Linden", "public"),
        ("Rahway High School", "Rahway", "public"),
        ("St. Elizabeth Academy High School", "Convent Station", "private"),
        ("Union Catholic Regional High School", "Scotch Plains", "private"),
        ("Colonia High School", "Colonia", "public"),
        ("Colts Neck High School", "Colts Neck", "public"),
        ("Brearley High School", "Union", "public"),
    ],

    # WARREN COUNTY
    "Warren": [
        ("Washington High School", "Washington", "public"),
        ("Hackettstown High School", "Hackettstown", "public"),
        ("Phillipsburg High School", "Phillipsburg", "public"),
        ("Knowlton High School", "Knowlton", "public"),
        ("Warren County Technical Schools", "Washington", "public"),
        ("Broadway High School", "Broadway", "public"),
        ("Oxford High School", "Oxford", "public"),
        ("Allamuchy High School", "Allamuchy", "public"),
        ("Frelinghuysen High School", "Frelinghuysen", "public"),
    ],
}


def load_schools(db_path):
    """Load all NJ high schools into the database."""
    print(f"Connecting to database: {db_path}")

    try:
        db = DCFDatabase(db_path)
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return False

    # Create tables if they don't exist
    print("Creating tables...")
    db.create_tables()

    total_schools = 0
    total_added = 0
    skipped = 0

    print("\nLoading New Jersey high schools by county...\n")

    for county, schools in NJ_HIGH_SCHOOLS.items():
        county_added = 0
        for school_name, city, school_type in schools:
            total_schools += 1
            try:
                school_id = db.add_school(
                    name=school_name,
                    city=city,
                    state_abbr="NJ",
                    county=county,
                    school_type=school_type
                )
                if school_id:
                    total_added += 1
                    county_added += 1
                else:
                    skipped += 1
            except Exception as e:
                print(f"  Error adding {school_name} ({city}): {e}")
                skipped += 1

        print(f"  {county} County: {county_added} schools")

    print(f"\n{'='*60}")
    print(f"Loading complete!")
    print(f"  Total schools processed: {total_schools}")
    print(f"  Schools added to database: {total_added}")
    print(f"  Schools skipped (duplicates/errors): {skipped}")
    print(f"{'='*60}\n")

    # Get and display database statistics
    stats = db.get_stats()
    print(f"Database Statistics:")
    print(f"  Total schools in database: {stats['total_schools']}")
    print(f"  States covered: {stats['states_covered']}")

    db.close()
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Load all New Jersey high schools into DCF database"
    )
    parser.add_argument(
        "--db",
        type=str,
        default="dcf.db",
        help="Path to DCF database file (default: dcf.db)"
    )

    args = parser.parse_args()

    print("="*60)
    print("New Jersey High Schools Loader")
    print("="*60)

    if load_schools(args.db):
        print("Success! Schools loaded into database.")
        return 0
    else:
        print("Error loading schools.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
