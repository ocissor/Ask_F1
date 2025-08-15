import json

def load_jsonl(jsonl_path:str):

    # Read and load all lines
    data = []
    with open(jsonl_path, 'r', encoding='utf-8') as file:
        for line in file:
                if line.strip():
                    data.append(json.loads(line))

    # Now `data` is a list of dictionaries (one per line)
    print(f"Loaded {len(data)} records")
    return data  # preview first record

if __name__ == '__main__':
    out = load_jsonl('fine_tuning_data\data_final.jsonl')
    print(out[0]['messages'][0]['content'][0]['image_url']['url'])
