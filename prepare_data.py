import argparse,json
from pathlib import Path
from retrieval import load_csv
p=argparse.ArgumentParser(); p.add_argument('csv'); p.add_argument('--limit',type=int,default=100000); args=p.parse_args()
rows=load_csv(args.csv,args.limit); out=Path(__file__).parent/'data'/'recipes.json'; out.parent.mkdir(exist_ok=True); out.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8'); print(f'Saved {len(rows)} real RecipeNLG records to {out}')
