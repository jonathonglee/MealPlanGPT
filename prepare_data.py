"""Prepare an authorized RecipeNLG CSV locally; no API key required for local CSV."""
import argparse
from pathlib import Path
from retrieval import load_csv, write_recipe_index, recipe_index_path, kaggle_csv

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', nargs='?', type=Path, help='Extracted RecipeNLG CSV')
    p.add_argument('--kaggle', action='store_true', help='Download via KaggleHub after accepting dataset terms')
    p.add_argument('--limit', type=int, default=100000)
    args = p.parse_args()
    if bool(args.csv) == args.kaggle: p.error('Choose either a local CSV or --kaggle.')
    if args.limit <= 0: p.error('--limit must be positive.')
    rows = load_csv(args.csv if args.csv else kaggle_csv(), args.limit)
    dest = recipe_index_path()
    write_recipe_index(rows, dest)
    print(f'Saved {len(rows):,} real RecipeNLG records ({dest.stat().st_size / 1_000_000:.2f} MB) to {dest}')

if __name__ == '__main__': main()
