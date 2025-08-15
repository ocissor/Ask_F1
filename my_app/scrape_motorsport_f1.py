from bs4 import BeautifulSoup
import requests
import streamlit as st
import re 

@st.cache_data(ttl = 600)
def get_motorsport_f1_articles():
    url = "https://www.motorsport.com/f1/news"

    header = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
    }

    response = requests.get(url, headers=header)
    soup = BeautifulSoup(response.text, "html.parser")

    # Find all article containers
    all_article_info = []
    articles = soup.find_all("a", class_="ms-item", href=True)
    for article in articles:

        article_link = article.get("href")
        if article_link:
            article_link = "https://www.motorsport.com" + article_link
        
        title_container = article.find_all("div", class_ = "ms-item__title")
        if title_container:
            for title in title_container:
                title_text = title.get_text(strip=True)

        thumbnail_container = article.find_all("div", class_ = "ms-item__thumb")
        
        for thumbnail in thumbnail_container:
            thumbnail_img = thumbnail.find("img")
            if thumbnail_img:
                thumbnail_src = thumbnail_img.get("src")
                thumbnail_src = new_url = re.sub(r"(s)(\d+)", r"\g<1>1100", thumbnail_src, flags=re.IGNORECASE)
        article_info = {"title": title_text, "thumbnail_url": thumbnail_src,"article_link":article_link}
        
        all_article_info.append(article_info)
        
        
    
    return all_article_info


def fetch_articles():
    all_articles = get_motorsport_f1_articles()
    for article in all_articles:
        yield article

if __name__ == "__main__":
    fetch_articles()


            
    

