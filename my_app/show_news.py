import streamlit as st
from scrape_motorsport_f1 import fetch_articles
'''
    Add a summarize button for every news 
'''
def show_page():
    st.title("All F1 News")
    st.markdown("Motorsport, Autosport and all other media channels")

    for article in fetch_articles():
        try:
            col1, col2 = st.columns([1,3])
            with col1:
                thumbnail_url = article['thumbnail_url']
                if not thumbnail_url.startswith("https:"):
                    thumbnail_url = "https:" + thumbnail_url
                st.image(article["thumbnail_url"])

            with col2:
                st.markdown(f"[{article['title']}]({article['article_link']})", unsafe_allow_html=True)

            st.markdown('--------------------------------------------------------------------------------')
        except:
            st.write(f"Error with article: {article}")
            continue