import base64
import os
from load_jsonl import load_jsonl
import json
import requests
from PIL import Image

# Path to your .jpg image

dir_path = "downloaded_images"
load_path = "fine_tuning_data/data_f1_technical.jsonl"
save_path = "fine_tuning_data/data_f1_technical_final.jsonl"
# Read and encode the image

json_data = load_jsonl(jsonl_path=load_path)

mime_types = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png"
}

root_dir = 'downloaded_images'

def download_images(json_data):
    for data in json_data:
        messages = data['messages']
        for msg in messages:
            urls = []
            title = ""
            if msg['role'] == "user":
                for content in msg['content']:
                    if content['type'] == 'image_url':
                        url = content['image_url']['url']
                        urls.append(url)
                    if content['type'] == "text" and content['text'].startswith('Title'):
                        _,_,title = content['text'].partition('-')
                        try:
                            os.makedirs(f'downloaded_images/{title.strip()}', exist_ok=True)
                        except NotADirectoryError:
                            print("Directory Name Invalid - you have one of these characters - \ / : * ?  < > |")


            for index,url in enumerate(urls):
                
                response = requests.get(url.strip())

                # Check if download was successful
                if response.status_code == 200:
                    # Save image with .jpg extension

                    with open(f'downloaded_images/{title.strip()}/image_'+str(index)+'.jpg', "wb") as f:
                        f.write(response.content)
                    print("Image downloaded successfully.")
                else:
                    print("Failed to download image:", response.status_code)


def update_url_to_base64(images_dir):
    result = []
    for filename in os.listdir(images_dir):
        ext = filename.split('.')[-1]
        image_path = os.path.join(images_dir, filename)
        with open(image_path, "rb") as image_file:
            encoded_bytes = base64.b64encode(image_file.read())
            base64_str = encoded_bytes.decode("utf-8")

        # Add MIME prefix
        result.append(f"data:{mime_types[ext]};base64,{base64_str}")

    return result


download_images(json_data)

title_dirs = os.listdir(root_dir)
for data in json_data:
    title = ""
    messages = data['messages']
    for msg in messages:
        if msg['role'] == "user":
            for content in msg['content']:
                if content['type'] == 'text' and content['text'].startswith('Title'):
                    title = content['text'].partition('-')[2].strip()

         
    if title in title_dirs:
        title_dir_path = os.path.join(root_dir, title)    
        base64_urls = update_url_to_base64(title_dir_path)
        index  = 0
        for msg in messages:
            if msg['role'] == "user":
                for content in msg['content']:
                    if content['type'] == 'image_url':
                        content['image_url']['url'] = base64_urls[index]
                        index += 1

for data in json_data:            
    with open(save_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(data) + "\n")
        print("Write complete ✅")


