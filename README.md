
# MealPlanGPT

### Cook smarter. Waste less.

**MIS 556 | GenAI for Business | Fall 2026 | Group 11**

Developed by Jonathon Lee, Sadie Kloeppel, and Ted Ketcham.

[Launch the Live Application](https://mealplangpt.streamlit.app/)

---

## Project Overview

MealPlanGPT is an AI-powered kitchen companion designed to help households reduce food waste, make better use of available ingredients, and make more informed meal planning decisions.

The application combines retrieval-augmented generation (RAG), multimodal image recognition, expiration-aware ingredient ranking, nutritional analysis, and conversational AI to deliver personalized recipe recommendations.

Unlike traditional recipe search platforms, MealPlanGPT adapts its recommendations to the user's existing ingredients, expiration dates, available quantities, dietary restrictions, nutritional goals, and cooking preferences.

## Business Problem

Households frequently purchase groceries that go unused because they lack a plan for incorporating available ingredients into meals before they expire. This contributes to unnecessary food waste and wasted grocery spending.

MealPlanGPT addresses this challenge by helping users identify what they already have, prioritize ingredients approaching expiration, and generate practical meals that minimize the need for additional purchases.

## Project Objectives

- Encourage the use of ingredients before they expire.
- Reduce unnecessary grocery purchases.
- Generate personalized and practical recipe recommendations.
- Simplify household inventory management and meal planning.
- Support informed nutritional decisions.
- Demonstrate the practical application of generative AI and RAG to a real-world business problem.

## Application Features

### 1. My Kitchen

My Kitchen serves as the user's digital pantry and ingredient management system.

- **Refrigerator Image Recognition:** Upload a photograph of a refrigerator and use multimodal AI to identify visible food ingredients.
- **Pantry Management:** Manually add, edit, or remove ingredients.
- **Expiration Tracking:** Enter expiration dates to help prioritize ingredients approaching expiration.
- **Quantity Tracking:** Record available ingredient quantities and units of measurement.
- **Expiration Timeline:** Visualize which ingredients should be used first through the "Use It Before You Lose It" section.
- **Pantry Import and Export:** Save and restore pantry information using JSON files.

Users can also load an example pantry to explore the application without entering their own ingredients.

Expiration dates are entered manually rather than inferred from photographs to improve reliability.

### 2. Recipe Generator

The Recipe Generator creates personalized meals based on the user's pantry and preferences.

- Prioritizes ingredients approaching expiration.
- Retrieves relevant recipes from the RecipeNLG dataset.
- Generates new recipes or adaptations of existing recipes.
- Provides ingredient quantities, serving sizes, and cooking instructions.
- Estimates nutritional information using USDA FoodData Central.
- Evaluates recipes against optional nutritional targets.
- Identifies missing ingredients and generates an interactive shopping list.
- Displays retrieved recipes and nutritional sources for transparency.
- Allows users to confirm that a meal was cooked and deduct measured ingredients from their pantry.

The application is not limited to reproducing recipes found in the dataset. The AI can generate new combinations and adaptations based on the retrieved information and user requirements.

### 3. Meal Plan

The Meal Plan feature extends individual recipe generation into multi-day meal planning.

Users can select a starting date, the number of days to plan, and their preferred meal types.

- Generates personalized meals across multiple days.
- Prioritizes ingredients according to their expiration dates.
- Accounts for simulated ingredient consumption from earlier meals.
- Incorporates cooking preferences and nutritional targets.
- Identifies soon-to-expire ingredients incorporated into planned meals.
- Produces a combined shopping list.
- Allows users to download their meal plan.

The application uses a simulated inventory during planning so that the user's actual pantry remains unchanged until cooking is confirmed.

### 4. AI Cooking Assistant

The AI Cooking Assistant provides an interactive conversational interface for personalized cooking assistance.

Users can request:

- Alternative recipes using their existing ingredients.
- Ingredient substitutions.
- Adjustments based on dietary restrictions.
- Cooking advice and preparation suggestions.
- Alternatives to previously prepared meals.
- Recommendations based on saved cookbook recipes when enabled.

The assistant incorporates pantry information, user preferences, retrieved recipe context, and conversation history to provide relevant responses.

### 5. Your Cookbook

Your Cookbook allows users to build and manage a personalized collection of recipes within a digital spiral-bound cookbook.

- Save generated recipes.
- Mark recipes as favorites.
- Search saved recipes by name.
- Rename recipes and add personal notes.
- View or calculate nutritional information for supported recipes.
- Track recipes marked as cooked.
- Export recipes as JSON or readable Markdown files.
- Import previously saved cookbook collections.

Users can optionally allow the AI Cooking Assistant to reference saved recipes when generating future recommendations.

## Datasets

MealPlanGPT incorporates two real-world datasets to support recipe retrieval and nutritional analysis.

### RecipeNLG

RecipeNLG is a large-scale cooking recipe dataset containing approximately 2.23 million recipes.

The application processes up to the first 100,000 records by default to balance recipe variety, computational efficiency, memory consumption, and application responsiveness.

Relevant dataset attributes include:

- Recipe titles
- Ingredients
- Cooking directions
- Named food entities (NER)
- Original recipe links
- Recipe identifiers

The dataset serves as the primary knowledge source for recipe retrieval and generation.

**Sources:**

- [Official RecipeNLG Dataset](https://recipenlg.cs.put.poznan.pl/)
- [RecipeNLG on Kaggle](https://www.kaggle.com/datasets/luigimatteo/recipenlg)
- [RecipeNLG Research Paper](https://aclanthology.org/2020.inlg-1.4/)

### USDA FoodData Central

The application incorporates the USDA FoodData Central SR Legacy dataset (April 2018) as a secondary knowledge source for nutritional information.

This dataset supports ingredient-level estimates for:

- Calories
- Protein
- Carbohydrates
- Fat
- Fiber
- Sugar
- Sodium

Nutritional values are calculated using ingredient weights and serving sizes. Missing or unverifiable nutritional information is identified rather than treated as zero.

**Source:** [USDA FoodData Central](https://fdc.nal.usda.gov/)

## AI Techniques and Methodology

### Multimodal AI

MealPlanGPT uses OpenAI's multimodal AI capabilities to analyze refrigerator photographs and identify visible food ingredients.

Identified ingredients are presented to the user for confirmation before being added to the pantry. This human-in-the-loop approach helps address potential image recognition errors.

### Retrieval-Augmented Generation (RAG)

The application retrieves relevant information from RecipeNLG and USDA FoodData Central before generating personalized recipes.

Rather than relying exclusively on the language model's existing knowledge, MealPlanGPT provides retrieved recipe and nutritional information as additional context.

The application uses an existing pretrained language model and does not require model fine-tuning.

### Expiration-Aware Recipe Ranking

Recipes are ranked according to three primary factors:

1. The urgency of matched ingredients based on their expiration dates.
2. The proportion of available pantry ingredients matched.
3. The number of missing ingredients required by the recipe.

The ranking formula is:

```text
Score = (4 × Expiration Urgency)
      + (2 × Pantry Coverage)
      - (0.2 × Missing Ingredient Count)
```

Expiration urgency increases as an ingredient approaches its entered expiration date. Ingredients with unknown expiration dates receive no urgency bonus.

The five highest-ranked recipe matches are retrieved and supplied to the language model as context.

This approach uses normalized ingredient matching and lexical retrieval rather than vector embeddings.

### Nutritional Analysis

Relevant ingredient-level nutritional records are retrieved from USDA FoodData Central.

Python calculates estimated nutritional totals and per-serving values using ingredient weights and serving sizes.

If a generated recipe does not meet the user's configured nutritional goals, the application may request one AI-generated revision. Unmet or unverifiable goals are identified in the resulting output.

### Sequential Meal Planning

For multi-day meal planning, the application repeats the recipe generation process while advancing the planning date and updating a simulated inventory.

This allows subsequent meals to account for ingredients consumed by earlier planned meals and changing expiration urgency.

## System Architecture

```mermaid
flowchart TD
    A[Manual Pantry Input or Refrigerator Photo] --> B[Ingredient Identification and User Confirmation]
    B --> C[Pantry, Expiration Dates, Quantities and Preferences]
    C --> D[Expiration-Aware Recipe Ranking]
    R[(RecipeNLG)] --> D
    D --> E[Top Five Recipe Matches]
    U[(USDA FoodData Central)] --> F[Nutritional Context]
    C --> F
    E --> G[OpenAI Recipe Generation]
    F --> G
    C --> G
    G --> H[Python Nutritional Calculations]
    H --> I[Review Nutritional Goals]
    I -->|Revision if needed| G
    I --> J[Personalized Recipe]
    J --> K[Shopping List]
    J --> L[Your Cookbook]
    J --> M[AI Cooking Assistant]
    J --> N[Multi-Day Meal Plan]
    N -->|Update Simulated Inventory| C
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and data processing |
| Streamlit | Interactive web application |
| OpenAI API | Image recognition and generative AI |
| GPT-4.1 mini | Default multimodal language model |
| pandas | Data loading and manipulation |
| RecipeNLG | Recipe retrieval knowledge source |
| USDA FoodData Central | Nutritional knowledge source |
| KaggleHub | Recipe dataset acquisition |
| GitHub | Version control and team collaboration |
| Streamlit Community Cloud | Application hosting |

## Project Outcomes

MealPlanGPT evolved from an initial recipe generation prototype into an interactive web application that integrates multiple AI techniques and real-world datasets.

The completed application demonstrates the ability to:

- Identify ingredients from refrigerator photographs.
- Generate personalized, expiration-aware recipes.
- Retrieve relevant recipes and nutritional information.
- Estimate nutritional values and evaluate meal-level targets.
- Generate multi-day meal plans.
- Identify additional ingredients needed for meals.
- Provide conversational cooking assistance.
- Maintain personalized recipe collections.

These capabilities demonstrate how generative AI can be applied to household food management and meal planning.

Although the application is designed to reduce food waste and unnecessary grocery purchases, actual reductions in household food waste or grocery spending have not yet been measured through a longitudinal user study.

## Limitations and Future Improvements

- Image recognition may overlook or misidentify ingredients.
- Recipe retrieval uses a subset of the complete RecipeNLG dataset by default.
- Nutritional estimates depend on ingredient matching, quantities, and serving sizes.
- AI-generated recipes and dietary recommendations require independent verification.
- Expiration dates are planning indicators and do not guarantee food safety.
- Pantry information, conversation history, and cookbook collections are session-based unless supported information is exported.
- Actual household food waste reduction has not been independently measured.

Potential future improvements include persistent user accounts, optimized retrieval across the complete recipe dataset, more advanced nutritional matching, and food waste analytics based on confirmed ingredient consumption.

## Repository Structure

| File or Directory | Description |
|---|---|
| `app.py` | Main Streamlit application and user interface |
| `ai.py` | OpenAI integration, image recognition, and recipe generation |
| `retrieval.py` | RecipeNLG loading, ingredient matching, and recipe ranking |
| `nutrition.py` | Nutritional calculations and goal evaluation |
| `nutrition_catalog.py` | USDA nutrient data retrieval and matching |
| `planner.py` | Sequential multi-day meal planning |
| `inventory.py` | Ingredient quantities and inventory management |
| `structured.py` | Structured recipe output processing |
| `cookbook.py` | Recipe saving, favorites, and cookbook management |
| `smart_kitchen.py` | Expiration tracking and shopping list functionality |
| `styles.py` | Application styling and visual branding |
| `prepare_data.py` | Recipe dataset preprocessing |
| `assets/` | Application artwork and visual assets |
| `data/` | Dataset preparation documentation |
| `tests/` | Automated application component tests |
| `test_planner.py` | Meal planning tests |
| `requirements.txt` | Python dependencies |
| `.streamlit/` | Streamlit configuration |

## Running the Application Locally

The easiest way to explore MealPlanGPT is through the [live Streamlit application](https://mealplangpt.streamlit.app/).

To run the application locally, clone the repository and install the required dependencies:

```bash
git clone https://github.com/jonathonglee/MealPlanGPT.git
cd MealPlanGPT
python -m pip install -r requirements.txt
```

Create a `.streamlit/secrets.toml` file using the provided example and configure your own OpenAI API key.

```toml
OPENAI_API_KEY = "your-api-key"
OPENAI_MODEL = "gpt-4.1-mini"
```

Launch the application:

```bash
python -m streamlit run app.py
```

Additional dataset preparation instructions are available in [data/README.md](data/README.md).

The datasets and API credentials are not included in the repository. Never commit private API credentials or restricted dataset records to GitHub.

## References

- Bień, M., Gilski, M., Maciejewska, M., Taisner, W., Wisniewski, D., & Lawrynowicz, A. (2020). RecipeNLG: A Cooking Recipes Dataset for Semi-Structured Text Generation. [Research Paper](https://aclanthology.org/2020.inlg-1.4/)
- United States Department of Agriculture. FoodData Central. [Dataset](https://fdc.nal.usda.gov/)
- [OpenAI API Documentation](https://platform.openai.com/docs/)
- [Streamlit Documentation](https://docs.streamlit.io/)

---

**MealPlanGPT | Group 11 | MIS 556 | University of Arizona | Fall 2026**

*Cook smarter. Waste less.*
