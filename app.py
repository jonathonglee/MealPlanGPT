import os
import hashlib
from datetime import date,timedelta
import pandas as pd
import streamlit as st
from retrieval import load_recipes,rank,normalize
from ai import scan,generate
from styles import apply_styles, recipe_heading
from smart_kitchen import export_pantry, parse_pantry, shopping_items
from cookbook import entry, parse_book, export_book, context, MAX_RECIPES

st.set_page_config(page_title='MealPlanGPT',page_icon='🍲',layout='wide')
apply_styles()
metrics = st.container()
def setting(name,default=''):
    try: return st.secrets.get(name,os.getenv(name,default))
    except Exception: return os.getenv(name,default)
key=setting('OPENAI_API_KEY'); model=setting('OPENAI_MODEL','gpt-4.1-mini')
for name,value in {'inventory':[], 'messages':[], 'cooked':[], 'last_recipe':'', 'refs':[], 'editor_version':0,'detected':[], 'recipe_count':0,'cookbook':[], 'include_book':True}.items():
    if name not in st.session_state: st.session_state[name]=value
@st.cache_resource(show_spinner=False)
def corpus(): return load_recipes()
with st.sidebar:
    st.header('Settings')
    if not key: st.warning('Configure OPENAI_API_KEY in Streamlit secrets to enable AI features.')
    allergies=st.text_input('Allergies / dietary restrictions',max_chars=500)
    use_all=st.checkbox('Try to use every available ingredient')
    with st.expander('Cooking preferences',expanded=False):
        servings=st.selectbox('Servings',['No preference',1,2,3,4,5,6,8])
        time_limit=st.selectbox('Maximum cooking time',['No preference','15 minutes','30 minutes','45 minutes','60 minutes','90 minutes'])
        cuisine=st.selectbox('Preferred cuisine',['Any','American','Italian','Mexican','Chinese','Japanese','Indian','Mediterranean','Other'])
        skill=st.selectbox('Cooking experience',['Any','Beginner','Intermediate','Advanced'])
        equipment=st.multiselect('Available appliances (empty = unspecified)',['Stovetop','Oven','Air fryer','Slow cooker','Microwave','Pressure cooker','Grill'])
    preferences={'servings':servings,'maximum_total_time':time_limit,'cuisine':cuisine,'skill':skill,'available_appliances':equipment}
    st.caption('Dates are planning signals, not proof of food safety. Check storage and condition independently.')
    if st.button('Reset session'):
        for n in ['inventory','messages','cooked','last_recipe','refs','detected']: st.session_state[n]=[] if n!='last_recipe' else ''
        st.session_state.recipe_count=0; st.session_state.editor_version+=1; st.rerun()
    st.caption('Photos and pantry/chat context are sent to the configured AI provider when you request analysis. Avoid personal information. History and cookbook are session-only unless you export your cookbook. Saved recipes may be sent to the AI when cookbook context is enabled.')
kitchen, recipes, assistant, book_tab = st.tabs(['My Kitchen','Recipe Generator','AI Cooking Assistant','Your Cookbook'])
with kitchen:
    st.subheader('1 · Scan your fridge (optional)')
    photo=st.file_uploader('Upload a JPG, PNG or WEBP',type=['jpg','jpeg','png','webp'])
    if photo:
        st.image(photo,width=320)
        if st.button('Identify ingredients',disabled=not key):
            try:
                with st.spinner('Analyzing visible food…'): st.session_state.detected=scan(key,model,photo.getvalue())
            except Exception as e: st.error(f'Image analysis failed ({type(e).__name__}). Try a clearer image or enter ingredients manually.')
    if st.session_state.detected:
        st.write('Review detected items before adding:')
        selected=st.multiselect('Detected ingredients',st.session_state.detected,default=st.session_state.detected)
        if st.button('Add confirmed ingredients'):
            existing={normalize(r['Ingredient']) for r in st.session_state.inventory}
            st.session_state.inventory += [{'Ingredient':x,'Expiration':None} for x in selected if normalize(x) not in existing]
            st.session_state.detected=[]; st.session_state.editor_version+=1; st.rerun()
    st.subheader('2 · Confirm your pantry')
    if st.button('Load example pantry'):
        st.session_state.inventory=[{'Ingredient':n,'Expiration':date.today()+timedelta(days=d)} for n,d in [('chicken',1),('spinach',2),('rice',180),('onion',8),('cheddar cheese',10)]]
        st.session_state.editor_version+=1; st.rerun()
    df=pd.DataFrame(st.session_state.inventory,columns=['Ingredient','Expiration'])
    df['Expiration']=pd.to_datetime(df['Expiration']).dt.date
    edited=st.data_editor(df,num_rows='dynamic',hide_index=True,key=f'pantry_{st.session_state.editor_version}',column_config={'Ingredient':st.column_config.TextColumn(required=True),'Expiration':st.column_config.DateColumn('Expiration date',format='YYYY-MM-DD')},use_container_width=True)
    pantry={}; expired=[]; inventory=[]
    for _,r in edited.iterrows():
        if pd.isna(r['Ingredient']) or not str(r['Ingredient']).strip(): continue
        n=str(r['Ingredient']).strip(); d=None if pd.isna(r['Expiration']) else pd.Timestamp(r['Expiration']).date(); inventory.append({'Ingredient':n,'Expiration':d})
        days=None if d is None else (d-date.today()).days
        if days is not None and days<0: expired.append(n)
        else: pantry[n]=days
    st.session_state.inventory=inventory
    if expired: st.warning('Past-date items excluded: '+', '.join(expired))
    if any(d is None for d in pantry.values()): st.info('Unknown dates are allowed but receive no expiration urgency bonus.')
    st.subheader('Use It Before You Lose It')
    st.caption('Planning dates only; not a food safety assessment.')
    groups=[('Past date',[(n,-1) for n in expired],'red'),('Use soon (0–2 days)',[(n,d) for n,d in pantry.items() if d is not None and d<=2],'red'),('Coming up (3–7 days)',[(n,d) for n,d in pantry.items() if d is not None and 3<=d<=7],'orange'),('Later (8+ days)',[(n,d) for n,d in pantry.items() if d is not None and d>=8],'green'),('Unknown date',[(n,d) for n,d in pantry.items() if d is None],'gray')]
    cols=st.columns(3)
    cols[0].metric('Use soon',len(groups[1][1])); cols[1].metric('Past date',len(expired)); cols[2].metric('Unknown dates',len(groups[4][1]))
    for title,items,color in groups:
        if items:
            with st.container(border=True):
                st.markdown(f'**:{color}[{title}]**')
                for n,d in sorted(items,key=lambda x:x[1] if x[1] is not None else 0):
                    left,right=st.columns([3,2]); left.text(n); right.write('Past date' if d==-1 else 'Unknown' if d is None else 'Today' if d==0 else f'{d} days left')
    with st.expander('Keep your pantry'):
        st.caption('Export your inventory before leaving. Import replaces the current pantry only after confirmation.')
        st.download_button('Download pantry (JSON)',export_pantry(inventory),'mealplangpt-pantry.json','application/json')
        pantry_file=st.file_uploader('Import pantry JSON',type=['json'],key='pantry_import')
        replace=st.checkbox('Replace my current pantry with imported items')
        if st.button('Import pantry',disabled=pantry_file is None or not replace):
            try:
                st.session_state.inventory=parse_pantry(pantry_file.getvalue()); st.session_state.editor_version+=1; st.rerun()
            except (ValueError,TypeError,UnicodeError) as e: st.error(str(e))
    st.info('When your pantry is ready, open the Recipe Generator tab.')

def save_controls(text, prefix):
    item=entry(text)
    book=st.session_state.cookbook
    existing=next((r for r in book if r['id']==item['id']),None)
    a,b=st.columns(2)
    if a.button('Saved to cookbook' if existing else 'Save to Your Cookbook',key=prefix+'_save',disabled=existing is not None or len(book)>=MAX_RECIPES):
        book.append(item); st.rerun()
    if b.button('♥ Remove favorite' if existing and existing['favorite'] else '♡ Add to favorites',key=prefix+'_fav',disabled=existing is None and len(book)>=MAX_RECIPES):
        if existing: existing['favorite']=not existing['favorite']
        else: item['favorite']=True; book.append(item)
        st.rerun()

def answer(request, is_recipe=False):
    try:
        with st.spinner('Retrieving recipes and generating a response…'):
            rows=corpus(); refs=rank(rows,pantry,k=5)
            history=st.session_state.messages+ [{'role':'user','content':'Previously marked cooked: '+x} for x in st.session_state.cooked[-5:]]
            result=generate(key,model,pantry,refs,history,request,allergies,use_all,context(st.session_state.cookbook) if st.session_state.get("include_book",False) else [],preferences=preferences)
        st.session_state.refs=refs; st.session_state.messages.extend([{'role':'user','content':request},{'role':'assistant','content':result}])
        if is_recipe: 
            st.session_state.last_recipe=result
            st.session_state.recipe_count+=1
        return True
    except Exception as e:
        st.error(f'Request failed ({type(e).__name__}). Check API access, dataset availability and README setup. No fabricated dataset fallback is used.'); return False
# Process actions before rendering shared output so all tabs reflect the latest state.
with recipes:
    st.subheader('3 · Generate a meal')
    make=st.button('Generate recipe',type='primary',disabled=not key or not pantry)
    if make: answer('Generate one practical meal using my current pantry and prioritize soon-to-expire ingredients.',True)
    if st.button('Suggest a different recipe',disabled=not key or not pantry):
        answer('Suggest a substantially different recipe using the current pantry; avoid previous and cooked recipes.',True)
    st.caption('First retrieval may download the full Kaggle archive (~638 MB); up to 100,000 rows are read.')
    recipe_slot=st.container()
with assistant:
    st.subheader('4 · Ask your AI chef')
    st.caption('Ask for alternatives, substitutions or cooking advice. Your current pantry and recent conversation are included.')
    st.checkbox('Include saved cookbook recipes in AI context',key='include_book')
    chat_slot=st.container()
    with st.form('chat',clear_on_submit=True):
        prompt=st.text_input('Ask your cooking assistant',max_chars=1500)
        send=st.form_submit_button('Send',disabled=not key or not pantry)
    if send and prompt.strip():
        if answer(prompt,False): st.session_state.recipe_count+=1; st.rerun()
with recipe_slot:
    if st.session_state.last_recipe:
        with st.container(border=True):
            recipe_heading()
            st.markdown(st.session_state.last_recipe)
        save_controls(st.session_state.last_recipe,'latest')
        with st.container(border=True):
            st.subheader('Your Shopping List')
            st.caption('Buy only what you need. Review the AI-suggested items and assumed staples before shopping.')
            rid=hashlib.sha256(st.session_state.last_recipe.encode()).hexdigest()[:20]
            list_key='shopping_'+rid
            if list_key not in st.session_state:
                st.session_state[list_key]=shopping_items(st.session_state.last_recipe)
            items=st.session_state[list_key]
            with st.form('shopping_add_'+rid,clear_on_submit=True):
                custom=st.text_input('Add an item',max_chars=250)
                if st.form_submit_button('Add to list') and custom.strip() and custom.strip() not in items and len(items)<100:
                    items.append(custom.strip()); st.rerun()
            remaining=[]; completed=0
            for i,item in enumerate(items):
                a,b=st.columns([5,1]); token=hashlib.sha256(item.encode()).hexdigest()[:20]
                if a.checkbox(item,key='shop_check_'+rid+token): completed+=1
                else: remaining.append(item)
                if b.button('Remove',key='shop_remove_'+rid+token): items.pop(i); st.rerun()
            if items:
                st.progress(completed/len(items),text=f'{completed} of {len(items)} items checked')
            else: st.info('No items extracted. Review the recipe and add anything you need manually.')
            st.download_button('Download remaining shopping list','\n'.join(remaining),'mealplangpt-shopping-list.txt','text/plain',key='shop_download_'+rid)

        if st.button('Mark latest recipe as cooked'):
            if st.session_state.last_recipe not in st.session_state.cooked: st.session_state.cooked.append(st.session_state.last_recipe)
            st.success('Saved to this session’s cooked history.')
    else:
        st.info('Add ingredients in My Kitchen, then generate your first meal here.')
    if st.session_state.refs:
        with st.expander('RAG evidence · retrieved RecipeNLG recipes'):
            for x in st.session_state.refs:
                st.write(f"**{x['recipe']['title']}** · ID {x['recipe']['id']} · score {x['score']:.2f}")
                st.caption('Matched: '+', '.join(x['matched'])+' | Missing: '+', '.join(x['missing']))
    with st.expander(f'Cooked history ({len(st.session_state.cooked)})'):
        for r in st.session_state.cooked: st.markdown(r); st.divider()
with chat_slot:
    for i,msg in enumerate(st.session_state.messages):
        with st.chat_message(msg['role']):
            st.markdown(msg['content'])
            if msg['role']=='assistant': save_controls(msg['content'],f'chat_{i}')
with book_tab:
    with st.container(key='personal_cookbook',border=True):
        st.markdown('<div class="cookbook-heading"><h1>Your Cookbook</h1><p>Good food. Great memories.</p></div>',unsafe_allow_html=True)
        book=st.session_state.cookbook
        a,b=st.columns(2)
        a.metric('Saved recipes',len(book)); b.metric('Favorites',sum(r['favorite'] for r in book))
        search=st.text_input('Search your cookbook',placeholder='Search by recipe name…')
        favorites=st.radio('Show recipes',['All recipes','♥ Favorites'],horizontal=True)
        visible=[r for r in book if search.casefold() in r['title'].casefold() and (favorites=='All recipes' or r['favorite'])]
        if not visible: st.info('No matching recipes. Save a recipe from the generator or assistant to start your cookbook.')
        for r in visible:
            rid=r['id']
            with st.container(border=True):
                a,b=st.columns([5,1]); a.subheader(r['title'])
                if b.button('♥' if r['favorite'] else '♡',key='heart_'+rid,help='Toggle favorite'):
                    r['favorite']=not r['favorite']; st.rerun()
                st.caption('Saved '+r['saved'])
                with st.expander('View recipe and notes'):
                    st.markdown(r['recipe'])
                    with st.form('edit_'+rid):
                        title=st.text_input('Recipe name',value=r['title'],max_chars=150)
                        notes=st.text_area('Personal cooking notes',value=r['notes'],max_chars=4000)
                        if st.form_submit_button('Save changes'):
                            r['title']=title.strip() or r['title']; r['notes']=notes; st.rerun()
                    if st.button('Mark as cooked',key='cooked_'+rid):
                        if r['recipe'] not in st.session_state.cooked: st.session_state.cooked.append(r['recipe'])
                        st.success('Added to cooked history.')
                    confirm=st.checkbox('Confirm removal',key='confirm_'+rid)
                    if st.button('Remove recipe',key='remove_'+rid,disabled=not confirm):
                        book.remove(r); st.rerun()
        st.divider()
        st.subheader('Keep your cookbook')
        st.caption('Export before closing the app. Import merges recipes without replacing existing entries. Reset session keeps your cookbook.')
        st.download_button('Download cookbook (JSON)',export_book(book),'mealplangpt-cookbook.json','application/json')
        readable='\n\n---\n\n'.join('# '+r['title']+'\n\n'+r['recipe']+'\n\nNotes: '+r['notes'] for r in book)
        st.download_button('Download readable cookbook',readable,'mealplangpt-cookbook.md','text/markdown')
        uploaded=st.file_uploader('Import a cookbook JSON file',type=['json'],key='book_import')
        if st.button('Import cookbook',disabled=uploaded is None):
            try:
                incoming=parse_book(uploaded.getvalue()); known={r['id'] for r in book}
                additions=[r for r in incoming if r['id'] not in known]
                if len(book)+len(additions)>MAX_RECIPES: raise ValueError('Cookbook limit is 200 recipes.')
                book.extend(additions); st.rerun()
            except (ValueError,TypeError,UnicodeError) as e: st.error(str(e))
        st.caption('Made with love, not waste.')
with metrics:
    m1,m2,m3=st.columns(3)
    m1.metric('Available ingredients',len(pantry))
    m2.metric('Expiring soon (0–2 days)',sum(d is not None and 0<=d<=2 for d in pantry.values()))
    m3.metric('AI meal / chat responses',st.session_state.recipe_count)
st.markdown('<div class="meal-footer">MealPlanGPT · MIS 556 · Group 11 · Powered by RecipeNLG and AI</div>',unsafe_allow_html=True)
