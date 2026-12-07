import base64
from pathlib import Path
import streamlit as st

def asset(name):
    """Load optional artwork; missing or unreadable artwork must not stop the app."""
    root = Path(__file__).resolve().parent
    stem = Path(name).stem
    for folder in (root / "assets", root):
        for filename in dict.fromkeys((name, stem + ".webp", stem + ".png")):
            path = folder / filename
            try:
                data = path.read_bytes()
            except OSError:
                continue
            if not data:
                continue
            mime = "image/png" if path.suffix.lower() == ".png" else "image/webp"
            return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
    return ""


def artwork(name, alt="", css_class="", fallback=""):
    uri = asset(name)
    if uri:
        return f'<img class="{css_class}" src="{uri}" alt="{alt}">'
    return f'<span class="{css_class}" aria-hidden="true" style="font-size:2.5rem">{fallback}</span>' if fallback else ""

def apply_styles():
    st.markdown("""<style>
    @import url('https://fonts.googleapis.com/css2?family=Averia+Serif+Libre:wght@400;700&family=Baloo+2:wght@400;500;600;700&display=swap');
    .stApp, .stMarkdown, .stButton button, .stTabs button, label {font-family:'Baloo 2',system-ui,sans-serif;}
    h1,h2,h3 {font-family:'Averia Serif Libre',Georgia,serif !important; color:#A51E24 !important;}
    .block-container {max-width:1200px;padding-top:2.5rem;padding-bottom:3rem;}
    .meal-hero {background:#CB2127;color:#FFF5E8;border-radius:24px;padding:24px 30px;display:flex;align-items:center;gap:24px;margin-bottom:18px;}
    .meal-hero h1 {color:#FFF5E8 !important;font-size:clamp(2rem,5vw,3.5rem);margin:0;padding:0;}
    .meal-hero p {margin:4px 0;font-size:1.1rem;}
    .meal-hero img {width:100px;max-width:20%;object-fit:contain;}
    .meal-hero .decor {margin-left:auto;width:75px;}
    [data-testid="stMetric"] {background:#FAD8BF;border:1px solid #E9BFA4;border-radius:16px;padding:12px 18px;}
    [data-testid="stVerticalBlockBorderWrapper"] {border-color:#E5C9B4;border-radius:16px;}
    .stButton button,.stFormSubmitButton button {border-radius:12px;font-weight:600;}
    .stTabs [data-baseweb="tab-list"] {gap:16px;}
    .stTabs [data-baseweb="tab"] {font-size:1.05rem;font-weight:600;}
    [data-testid="stChatMessage"] {background:#FFFCF7;border:1px solid #EBD8C7;border-radius:16px;}
    .recipe-heading {display:flex;align-items:center;gap:12px;}
    .recipe-heading img {width:54px;}
    .st-key-personal_cookbook {position:relative;background:#FFFCF2;border:1px solid #D8B59A;border-radius:14px;padding:24px 24px 24px 54px;box-shadow:4px 5px 0 #D39B77;}
    .st-key-personal_cookbook::before {content:"";position:absolute;left:0;top:20px;bottom:20px;width:35px;pointer-events:none;background:radial-gradient(ellipse at 70% 50%,transparent 38%,#55463C 42%,#55463C 54%,#B4A89C 58%,transparent 64%) 0 0/35px 34px repeat-y;}
    .cookbook-heading {border-bottom:2px solid #D8B59A;margin-bottom:12px;}
    .cookbook-heading p {color:#765448;font-style:italic;}
    .meal-footer {text-align:center;color:#765448;font-size:.9rem;margin-top:28px;}
    @media(max-width:600px){.meal-hero{padding:16px;gap:12px}.meal-hero .decor{display:none}.stTabs [data-baseweb="tab-list"]{gap:4px}}
    </style>""",unsafe_allow_html=True)
    st.markdown(f'<div class="meal-hero">{artwork("cooking_pot.webp", "Illustrated cooking pot", fallback="🍲")}<div><h1>MealPlanGPT</h1><p>Cook smarter. Waste less.</p><small>Your AI-powered kitchen companion · Group 11</small></div>{artwork("food_illustrations.webp", css_class="decor")}</div>',unsafe_allow_html=True)

def recipe_heading():
    st.markdown(f'<div class="recipe-heading">{artwork("chef_hat.webp", fallback="👨‍🍳")}<h2>Your recipe</h2></div>',unsafe_allow_html=True)
