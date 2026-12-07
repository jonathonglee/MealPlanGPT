# MealPlanGPT - Group 11 | MIS 556
An expiration-aware recipe planner with fridge photo recognition, RecipeNLG retrieval, LLM generation and conversational alternatives. No fine-tuning.

**Live Application**
https://mealplangpt.streamlit.app/

## Deploy to Streamlit Community Cloud
1. Extract the ZIP. Create a GitHub repository and upload the **contents** of this folder (including `.streamlit/config.toml` and `.gitignore`, preferably via Git or VS Code). Do not upload a real secrets file.
2. Open https://share.streamlit.io/ and create an app from your repository, branch `main`, entrypoint `app.py`.
3. In Advanced settings / Secrets, enter:
   ```toml
   OPENAI_API_KEY = "your-real-key"
   OPENAI_MODEL = "gpt-4.1-mini"
   ```
4. Deploy. On first recipe request, KaggleHub downloads RecipeNLG (the midterm download was about 638 MB). The app caches the first 100,000 rows after filtering. Cloud storage, network and memory limits may prevent the download; test before presenting. No fake recipe fallback is included.
5. If automatic loading fails, prepare a local index as below and arrange permitted hosting of that index or run locally. Do not redistribute RecipeNLG data without checking its terms. A public app using your API key can incur charges; restrict access or use a limited project budget and monitor usage.

## Local setup (Windows PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edit secrets.toml with your own key
.venv\Scripts\python -m streamlit run app.py
```

## Optional data preparation
Download the actual CSV from https://www.kaggle.com/datasets/luigimatteo/recipenlg or https://recipenlg.cs.put.poznan.pl/ (check usage terms). Extract the archive and run `python prepare_data.py path/to/full_dataset.csv`. This writes `data/recipes.json` which the app loads instead of downloading. It is ignored by Git by default. If redistribution is permitted and the file is small enough for GitHub, explicitly add it using `git add -f data/recipes.json` to deploy the preprocessed index. Otherwise use automatic download or local demo.

## Demo
Upload a fridge image, identify and confirm ingredients, manually enter dates (or leave unknown), generate a meal, expand RAG evidence, mark a recipe cooked, then request a different meal. The example pantry button is useful as a backup. Session history is not persistent across browser sessions; users can tell the chatbot what they cooked last week. No guarantee of unique recipes, complete ingredient use, or food safety. Image recognition can miss or misidentify foods; confirm everything. Dates are never inferred from photos. Past-date items are excluded from the pantry; verify generated output independently, especially allergies. Images and chat context are sent to OpenAI when requested.

## Method
The first 100,000 CSV rows are a convenience subset, not a random sample. RecipeNLG NER ingredient strings are matched by normalized phrase overlap. Score = 4 × sum(1/(1+days)) for matched known dates + 2 × pantry coverage − 0.2 × missing ingredient count. Top five records are sent as context to an existing LLM. Unknown dates get no urgency bonus. This is lexical RAG, not vector search or fine-tuning. Generated recipes can be new adaptations. The evidence panel displays retrieval candidates, not proof that every generated claim is supported. Actual waste reduction has not been measured.

## Files
- `app.py`: Streamlit interface and session state
- `retrieval.py`: RecipeNLG loader and ranking
- `ai.py`: image recognition and RAG API calls
- `prepare_data.py`: optional local index builder
- `tests/test_retrieval.py`: offline retrieval tests

Dataset reference: Bień et al. (2020), RecipeNLG: A Cooking Recipes Dataset for Semi-Structured Text Generation, https://aclanthology.org/2020.inlg-1.4/ .

## V4: Your Cookbook
Save generated recipes or assistant responses, favorite them, rename them, add notes, search, and mark them cooked. Export JSON before leaving the session; import merges by recipe content without overwriting existing notes. A Markdown export is also available. Reset session preserves the cookbook, but closing the browser may lose it. The cookbook holds up to 200 entries. Optional AI cookbook context includes up to eight saved recipes (favorites first); it may increase token usage. No recipe image generation is included.

## V5: Smart Kitchen
- Cooking preferences in Settings apply to recipe and chat requests; AI compliance is not guaranteed.
- Expiration tracker groups entered dates by urgency; past-date items remain excluded from generation.
- Shopping list extracts the additional-ingredients section from the latest generated recipe. Review, add, remove, check off and download items; extraction is best effort and does not verify pantry quantities.
- Pantry JSON export/import preserves entered dates and replaces inventory only with confirmation. Cookbook storage is unchanged. Shopping lists and preferences are session-only.
- No additional API service or dependencies. Preferences are sent with generation requests.

## Quantity and Nutrition edition

This edition retains the original four tabs. There is no multi-day meal planner or daily nutrition goal mode.

- Optional quantity and mass unit (g, kg, oz, lb) for each pantry batch; unknown amounts are not guessed. Past-date and empty stock are excluded. Cooking confirmation in Recipe Generator deducts measured stock for the entire recipe. Pantry export supports the previous version.
- The Recipe Generator uses structured AI outputs containing ingredient masses, servings and source IDs. Shopping lists account for measured ingredient shortages. The cooking assistant remains conversational; nutrition calculations are available for structured recipes and saved structured cookbook entries.
- Optional per-serving targets in Settings: maximum calories, carbs, fat and sodium; minimum protein and fiber. For example, a maximum of 800 kcal and at least 30 g protein per serving. These are configurable meal preferences, not daily diet recommendations.
- USDA FoodData Central SR Legacy April 2018 supplies ingredient-level nutrient data. Python calculates totals per serving. The model receives retrieved nutrient context and can revise once if goals are missed or unknown. Nutrient matching and weights are estimates; missing data stays unknown, and unmet goals are flagged.
- RecipeNLG remains the original recipe retrieval source. Prepared local indexes are preferred. See [data setup](data/README.md). Only the original OpenAI API key is required. No USDA API key or additional dependencies.
- Startup artwork and API key diagnostics are retained. Existing Streamlit secrets/configuration need no change. Session storage is not permanent; export pantry and cookbook to preserve them.

### Setup and verification

From the project directory, install requirements, configure your existing OpenAI key as before, and prepare the local data if desired:

```bash
python prepare_data.py full_dataset.csv --limit 20000
python nutrition_catalog.py
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

Or place the unextracted `FoodData_Central_sr_legacy_food_csv_2018-04.zip` in `data/`; the application will read it. The project ZIP does not include either actual dataset. Use Settings → RAG datasets and diagnostics to verify the catalog is loaded. Do not publicly redistribute RecipeNLG or upload API keys. Keep the USDA archive or generated JSON in the deployment repository (the JSON is not ignored by Git; the ZIP is ignored by default).

Test with the example pantry, enable a per-serving calorie or protein goal, generate a recipe, inspect nutrient sources and the shopping list, then confirm cooking and check remaining stock. Live API calls and real dataset integration require deployment testing.
