import os
from datetime import date,timedelta
import pandas as pd
import streamlit as st
from retrieval import load_recipes,rank,normalize
from ai import scan,generate

st.set_page_config(page_title='MealPlanGPT',page_icon='🥬',layout='wide')
st.title('🥬 MealPlanGPT')
st.caption('Cook smarter. Waste less. | RecipeNLG + expiration-aware RAG')
def setting(name,default=''):
    try: return st.secrets.get(name,os.getenv(name,default))
    except Exception: return os.getenv(name,default)
key=setting('OPENAI_API_KEY'); model=setting('OPENAI_MODEL','gpt-4.1-mini')
for name,value in {'inventory':[], 'messages':[], 'cooked':[], 'last_recipe':'', 'refs':[], 'editor_version':0,'detected':[]}.items():
    if name not in st.session_state: st.session_state[name]=value
@st.cache_resource(show_spinner=False)
def corpus(): return load_recipes()
with st.sidebar:
    st.header('Settings')
    if not key: st.warning('Configure OPENAI_API_KEY in Streamlit secrets to enable AI features.')
    allergies=st.text_input('Allergies / dietary restrictions',max_chars=500)
    use_all=st.checkbox('Try to use every available ingredient')
    st.caption('Dates are planning signals, not proof of food safety. Check storage and condition independently.')
    if st.button('Reset session'):
        for n in ['inventory','messages','cooked','last_recipe','refs','detected']: st.session_state[n]=[] if n!='last_recipe' else ''
        st.session_state.editor_version+=1; st.rerun()
    st.caption('Photos and pantry/chat context are sent to the configured AI provider when you request analysis. Avoid personal information. History is session-only.')
left,right=st.columns([1,1])
with left:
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
    st.subheader('3 · Generate a meal')
    make=st.button('Generate recipe',type='primary',disabled=not key or not pantry)
    st.caption('First retrieval may download the full Kaggle archive (~638 MB); only 15,000 rows are read. Prepare a local index for faster deployment.')

def answer(request, is_recipe=False):
    try:
        with st.spinner('Retrieving recipes and generating a response…'):
            rows=corpus(); refs=rank(rows,pantry,k=5)
            history=st.session_state.messages+ [{'role':'user','content':'Previously marked cooked: '+x} for x in st.session_state.cooked[-5:]]
            result=generate(key,model,pantry,refs,history,request,allergies,use_all)
        st.session_state.refs=refs; st.session_state.messages.extend([{'role':'user','content':request},{'role':'assistant','content':result}])
        if is_recipe: st.session_state.last_recipe=result
        return True
    except Exception as e:
        st.error(f'Request failed ({type(e).__name__}). Check API access, dataset availability and README setup. No fabricated dataset fallback is used.'); return False
with right:
    st.subheader('4 · Your AI cooking assistant')
    if make: answer('Generate one practical meal using my current pantry and prioritize soon-to-expire ingredients.',True)
    if st.session_state.last_recipe:
        with st.expander('Latest generated recipe',expanded=True): st.markdown(st.session_state.last_recipe)
        if st.button('Mark latest recipe as cooked'):
            if st.session_state.last_recipe not in st.session_state.cooked: st.session_state.cooked.append(st.session_state.last_recipe)
            st.success('Saved to this session’s cooked history.')
    if st.session_state.refs:
        with st.expander('RAG evidence · retrieved RecipeNLG recipes'):
            for x in st.session_state.refs:
                st.write(f"**{x['recipe']['title']}** · ID {x['recipe']['id']} · score {x['score']:.2f}")
                st.caption('Matched: '+', '.join(x['matched'])+' | Missing: '+', '.join(x['missing']))
    if st.button('Suggest a different recipe',disabled=not key or not pantry): answer('Suggest a substantially different recipe using the current pantry; avoid previous and cooked recipes.',True)
    for msg in st.session_state.messages:
        with st.chat_message(msg['role']): st.markdown(msg['content'])
    with st.form('chat',clear_on_submit=True):
        prompt=st.text_input('Ask for alternatives, substitutions or cooking advice',max_chars=1500)
        send=st.form_submit_button('Send',disabled=not key or not pantry)
    if send and prompt.strip():
        if answer(prompt,True): st.rerun()
    with st.expander(f'Cooked history ({len(st.session_state.cooked)})'):
        for r in st.session_state.cooked: st.markdown(r); st.divider()
