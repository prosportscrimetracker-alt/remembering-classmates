#!/bin/bash
# ================================================
# Dead Classmate Finder — Update & Deploy Script
# ================================================
# Run this after scraping new obituary data to update the live site.
#
# Usage:
#   ./scripts/update_site.sh
#
# Prerequisites:
#   - Python 3 with requests, beautifulsoup4
#   - Vercel CLI: npm i -g vercel
#   - Git configured and repo cloned

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DB_PATH="$SCRIPT_DIR/dcf.db"

echo "========================================="
echo "Dead Classmate Finder — Update Pipeline"
echo "========================================="

# Step 1: Run scraper for key NJ cities
echo ""
echo "[1/5] Scraping obituaries..."
cd "$SCRIPT_DIR"

# Add more cities here as you expand
CITIES=("Long Branch" "Cranford" "West Long Branch" "Asbury Park" "Red Bank" "Neptune" "Freehold")
for city in "${CITIES[@]}"; do
    echo "  Scraping: $city, NJ"
    python dcf_scraper.py --db "$DB_PATH" --city "$city" --state NJ --source legacy --pages 3 || true
done

# Step 2: Match unmatched records to schools
echo ""
echo "[2/5] Matching records to schools..."
python dcf_scraper.py --db "$DB_PATH" --match

# Step 3: Export to JSON
echo ""
echo "[3/5] Exporting to JSON..."
python dcf_scraper.py --db "$DB_PATH" --export "$PROJECT_DIR/public/dcf_data.json"

# Step 4: Show stats
echo ""
echo "[4/5] Database stats:"
python dcf_scraper.py --db "$DB_PATH" --stats

# Step 5: Deploy to Vercel
echo ""
echo "[5/5] Deploying to Vercel..."
cd "$PROJECT_DIR"
git add -A
git commit -m "Update obituary data $(date +%Y-%m-%d)" || echo "No changes to commit"
git push origin main || echo "Push failed — check your remote"
vercel --prod || echo "Vercel deploy failed — run 'vercel' manually"

echo ""
echo "========================================="
echo "Done! Site updated."
echo "========================================="
