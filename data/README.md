# Local RAG indexes (Quantity and Nutrition edition)

Both datasets are optional at app startup; recipe retrieval needs RecipeNLG when pantry items are provided. Nutrition stays unknown if USDA is unavailable. These are real data sources, not synthetic demo data. No dataset is bundled in this release.

## RecipeNLG (restricted distribution)
1. Read and accept the original research terms at https://recipenlg.cs.put.poznan.pl/dataset. Ensure the intended use, including sharing with the model provider, is permitted. Do not publish the recipe records or derived record index publicly. Share only with authorized collaborators under the applicable terms.
2. Download and extract the CSV. From the repository root, with requirements installed:
   `python prepare_data.py "path/to/full_dataset.csv" --limit 100000`
   For a smaller index use `--limit 20000` (fewer candidates, different retrieval results). Alternatively, after accepting the terms, `python prepare_data.py --kaggle --limit 100000` uses the existing KaggleHub mirror.
3. The script writes `data/recipes.json`, which is deliberately Git-ignored. The app prefers this file. If absent, the existing Kaggle download remains available by default; the processed index is now saved to disk when possible. A Streamlit Cloud server cache may be lost on a reboot/redeploy; it is not durable storage. To avoid downloads on a hosted deployment, arrange an authorized persistent/private index mount and set `RECIPE_INDEX_PATH` to that file (or use a local demo). Do not upload the index to a public repo. A private repo is not by itself permission to redistribute; confirm rights and access first.

## USDA FoodData Central (public domain)
1. Run `python nutrition_catalog.py` from the repository root (automatic download, no key). If that fails, download the SR Legacy April 2018 **CSV** ZIP from https://fdc.nal.usda.gov/download-datasets/ and run `python nutrition_catalog.py "path/to/FoodData_Central_sr_legacy_food_csv_2018-04.zip"` without extracting it.
2. Commit either the generated `data/nutrition_sr_legacy.json` or place the original CSV ZIP at `data/FoodData_Central_sr_legacy_food_csv_2018-04.zip` in the deployment repository. The raw ZIP is ignored by Git by default (explicitly add that specific USDA archive if desired). The index may be committed to the shared repo; source: USDA FoodData Central SR Legacy, April 2018, public domain. See https://fdc.nal.usda.gov/api-guide/.
3. Reboot the deployed app after merging. Under Settings > RAG datasets and diagnostics, load/check each source. Record counts indicate retrieval data loaded, not nutrition matching accuracy. If individual nutrients show unknown, review the source matches.

## Local-only mode (optional)
Set `MEALPLAN_LOCAL_ONLY = "1"` in Streamlit secrets (top-level) or environment variable to disable both automatic dataset downloads. Use only if both indexes (or the local USDA archive) are available on the running machine. `RECIPE_INDEX_PATH` can point to an approved mounted index and disables fallback for that path. OpenAI requests still require network and the existing `OPENAI_API_KEY`.

Run `python -m unittest discover -s tests -v` for offline tests. No raw dataset or API key is included in this package.
