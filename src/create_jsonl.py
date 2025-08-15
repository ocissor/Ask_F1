import json
import os

def read_txt(txt_file_path):

    with open(txt_file_path, "r", encoding='utf-8') as file:
        lines = file.read().splitlines()
        data_title = []
        data_image_url = []
        data_context = []
        for line in lines:
            if not line.strip():
                continue
            key,_,value = line.partition('-')
            if key.startswith("Title"):
                data_title.append({"title":value}) 
            elif key.startswith('image_url'):
                data_image_url.append({"url":value})
            elif key.startswith('Context'):
                data_context.append({"context":value})
   
    return data_title, data_image_url, data_context


def generate_json_data(data_title, data_image_url, data_context, json_data = []):
    for i in range(len(data_title)):
        data = {}
        data['messages'] = []
        title = data_title[i]['title']
        urls = data_image_url[i]['url'].split('>')
        assistant_content = data_context[i]['context']
        assistant_dict = {"role":"assistant", "content":assistant_content}
        user_dict = {"role":"user", "content":[]}
        Found_valid_URL = False
        for url in urls:
            if url.strip() != "":
                user_dict['content'].append({"type":"image_url", "image_url":{"url":f"{url.strip()}"}})
                Found_valid_URL = True
        
        if Found_valid_URL:
            user_dict['content'].append({"type":"text","text":f"Title is - {title}"})
            user_dict['content'].append({"type":"text","text":"These are photos related to formula 1 cars, explain me the aerodynamics behind it"})

            data['messages'].append(user_dict)
            data['messages'].append(assistant_dict)

            json_data.append(data)
    
    return json_data


def create_jsonl_file(json_vals):
    for val in json_vals:
        with open("fine_tuning_data/data_f1_technical.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(val) + "\n")
            print("Write complete ✅")


def main():

    txt_file_path = "fine_tuning_data/trial.txt"
    json_data = []

    title, url, context = read_txt(txt_file_path=txt_file_path)
    json_vals = generate_json_data(title,url,context,json_data=json_data)
    create_jsonl_file(json_vals)

main()

