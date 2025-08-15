import requests
from bs4 import BeautifulSoup
import time
import random
import re

#print(soup.prettify())

def get_article_links(url:str, header, BASE_URL)->set:
    response = requests.get(url, headers=header)
    soup = BeautifulSoup(response.text, 'html.parser')

    article_links = set()
    article_blocks = soup.find_all('article', class_='a-body')
    for article_block in article_blocks:
        if article_block:
            text_box = article_block.find('div', class_='db_textbox')
            if text_box:
                links = text_box.find_all('a',href=True)
                for link in links:
                    if link['href'].startswith('/development'):
                        complete_link = BASE_URL + link['href']
                        article_links.add(complete_link)

    return article_links

def get_title_img_content_for_each_article(link, HEADERS):
    response = requests.get(link,headers=HEADERS)
    if response.status_code == 200:
        article_title = {"title":""}
        article_content = {"content":""}
        article_imgs = {"url":[]}
    
        soup = BeautifulSoup(response.text, 'html.parser')
        article_blocks = soup.find_all('article', class_='a-body')
        if article_blocks:
            for article_block in article_blocks:
                header_tag = article_block.find('header')
                if header_tag:
                    h1_tag = header_tag.find('h1')
                    if h1_tag:
                        title = h1_tag.text
                        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
                        article_title['title'] = safe_title

                text_box = article_block.find('div', class_='db_textbox')
                if text_box:
                    img_block = text_box.find('div', class_= 'devblog-postimg')
                    if img_block:
                        img_links = img_block.find_all('a')
                        for img_link in img_links:
                            article_imgs['url'].append('https:'+img_link['href'])

                    paras = text_box.find_all('p')
                    for para in paras:
                        article_content['content'] = article_content['content'] + ' ' + para.text
                    
                    article_content['content'].strip()
                    article_content['content'].replace('\n', ' ')


    return article_title, article_content, article_imgs

def write_to_txt(url,HEADERS,txt_file_path):
    article_title, article_content, article_imgs = get_title_img_content_for_each_article(url,HEADERS)
    with open(txt_file_path, "a", encoding='utf-8') as file:
        file.write(f"Title - {article_title['title']}")
        file.write('\n\n')
        img_url_string = 'image_url - '
        img_urls_list = list(article_imgs['url'])
        for img_url in img_urls_list:
            img_url_string = img_url_string + img_url + ' > ' 
        file.write(img_url_string)
        file.write('\n\n')
        file.write(f"Context - {article_content['content']}")
        file.write('\n\n')


def clear_txt(file_path):
    with open(file_path, "w", encoding='utf-8') as file:
        file.write('')

if __name__ == "__main__":
    BASE_URL = "https://www.f1technical.net"
    HEADERS = {'User-Agent': 'Mozilla/5.0'}
    txt_file_path = "fine_tuning_data/trial.txt"

    total_pages_to_scrape = 10
    for i in range(total_pages_to_scrape):
        if i == 0:
            DEVELOPMENT_URL = f"{BASE_URL}/development"
        else:
            DEVELOPMENT_URL = f"{BASE_URL}/development/?start={i*10}"
        article_links = get_article_links(DEVELOPMENT_URL,HEADERS,BASE_URL)
        article_links_list = list(article_links)
        for link in article_links_list:
            write_to_txt(link,HEADERS,txt_file_path)
        time.sleep(random.randint(5,20))



