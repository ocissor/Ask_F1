from bs4 import BeautifulSoup
import requests
import streamlit as st
import re 

@st.cache_data(ttl = 600)
def scrape_racingnews365():

    url = "https://racingnews365.com/f1-news"
    header = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
        }
    response = requests.get(url, headers=header)
    soup = BeautifulSoup(response.text, "html.parser")


    all_articles = []

    articles = soup.find_all('a', class_ = "card" ,href = True)

    for article in articles:

        article_info = {
            "title": None,
            "image_url":None,
            "article_link":None
        }


        article_info['article_link'] = article['href']

        card_content = article.find("div", class_="card__content-wrapper")
        if card_content:
            card_title = card_content.find("span", class_="card__title")
            if card_title:
                title = card_title.find("span").text
                if title:
                    article_info['title'] = title

        image_wrapper = article.find("div", class_ = "card__image-wrapper")
        if image_wrapper:
            if image_wrapper.find("picture") and image_wrapper.find("picture").find("img"):
                image_url = image_wrapper.find("picture").find("img")['src']
                article_info['image_url'] = image_url

        all_articles.append(article_info)

    return all_articles

