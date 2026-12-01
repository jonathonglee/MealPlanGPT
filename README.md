# MealPlanGPT - Group 11 | MIS 556
An expiration-aware recipe planner with fridge photo recognition, RecipeNLG retrieval, LLM generation and conversational alternatives. No fine-tuning.

## Deploy to Streamlit Community Cloud
1. Extract the ZIP. Create a GitHub repository and upload the **contents** of this folder (including `.streamlit/config.toml` and `.gitignore`, preferably via Git or VS Code). Do not upload a real secrets file.
2. Open https://share.streamlit.io/ and create an app from your repository, branch `main`, entrypoint `app.py`.
3. In Advanced settings / Secrets, enter:
   ```toml
   OPENAI_API_KEY = "your-real-key"
   OPENAI_MODEL = "gpt-4.1-mini"
   ```
4. Deploy. On first recipe request, KaggleHub downloads RecipeNLG (the midterm download was about 638 MB). The app caches the first 15,000 rows after filtering. Cloud storage, network and memory limits may prevent the download; test before presenting. No fake recipe fallback is included.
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
The first 15,000 CSV rows are a convenience subset, not a random sample. RecipeNLG NER ingredient strings are matched by normalized phrase overlap. Score = 4 × sum(1/(1+days)) for matched known dates + 2 × pantry coverage − 0.2 × missing ingredient count. Top five records are sent as context to an existing LLM. Unknown dates get no urgency bonus. This is lexical RAG, not vector search or fine-tuning. Generated recipes can be new adaptations. The evidence panel displays retrieval candidates, not proof that every generated claim is supported. Actual waste reduction has not been measured.

## Files
- `app.py`: Streamlit interface and session state
- `retrieval.py`: RecipeNLG loader and ranking
- `ai.py`: image recognition and RAG API calls
- `prepare_data.py`: optional local index builder
- `tests/test_retrieval.py`: offline retrieval tests

Dataset reference: Bień et al. (2020), RecipeNLG: A Cooking Recipes Dataset for Semi-Structured Text Generation, https://aclanthology.org/2020.inlg-1.4/ .

## V3: Optional recipe photography
Generate a meal, then click **Generate recipe image** in the Recipe Generator tab. The existing OpenAI key is used; optionally set `OPENAI_IMAGE_MODEL = "gpt-image-1"` in Streamlit secrets. Image generation requires model access and incurs a separate API charge. Images are illustrative, not evidence of recipe accuracy. Up to five images are retained in the current session; resetting the session clears them. Recipe titles, servings, times and ingredient availability are model-generated estimates and should be checked. No photo is generated automatically.
