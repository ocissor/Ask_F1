import json
import base64
import requests
from PIL import Image
import io
import os

def validate_fireworks_format(file_path):
    """Validate JSONL against Fireworks AI VLM requirements"""
    
    print("🔍 Validating Fireworks AI VLM Format")
    print("=" * 50)
    
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    print(f"📁 Found {len(lines)} examples")
    
    issues = []
    total_size = 0
    
    for i, line in enumerate(lines, 1):
        try:
            data = json.loads(line.strip())
            print(f"\n📝 Example {i}:")
            
            # Check required structure
            if 'messages' not in data:
                issues.append(f"Example {i}: Missing 'messages' key")
                continue
            
            messages = data['messages']
            print(f"  💬 Messages: {len(messages)}")
            
            # Validate each message
            for j, msg in enumerate(messages):
                if 'role' not in msg:
                    issues.append(f"Example {i}, Message {j}: Missing 'role'")
                    continue
                
                if 'content' not in msg:
                    issues.append(f"Example {i}, Message {j}: Missing 'content'")
                    continue
                
                role = msg['role']
                content = msg['content']
                
                print(f"    👤 Role: {role}")
                
                if role == 'user' and isinstance(content, list):
                    # Check user content array
                    has_image = False
                    has_text = False
                    
                    for k, item in enumerate(content):
                        if 'type' not in item:
                            issues.append(f"Example {i}, Message {j}, Item {k}: Missing 'type'")
                            continue
                        
                        item_type = item['type']
                        
                        if item_type == 'image_url':
                            has_image = True
                            if 'image_url' not in item or 'url' not in item['image_url']:
                                issues.append(f"Example {i}: Invalid image_url structure")
                                continue
                            
                            url = item['image_url']['url']
                            
                            # Validate base64 image
                            if not url.startswith('data:image/'):
                                issues.append(f"Example {i}: Image URL should start with 'data:image/'")
                                continue
                            
                            try:
                                # Parse data URI
                                header, base64_data = url.split(',', 1)
                                mime_type = header.split(';')[0].replace('data:', '')
                                
                                # Decode image
                                image_bytes = base64.b64decode(base64_data)
                                img = Image.open(io.BytesIO(image_bytes))
                                
                                # Check image properties
                                file_size = len(image_bytes)
                                total_size += file_size
                                
                                print(f"      🖼️  Image: {img.size}, {mime_type}, {file_size/1024:.1f}KB")
                                
                                # Common Fireworks limits (adjust based on actual limits)
                                if file_size > 10 * 1024 * 1024:  # 10MB
                                    issues.append(f"Example {i}: Image too large ({file_size/1024/1024:.1f}MB)")
                                
                                if img.size[0] > 4096 or img.size[1] > 4096:
                                    issues.append(f"Example {i}: Image dimensions too large {img.size}")
                                
                                # Check for common problematic formats
                                if mime_type not in ['image/jpeg', 'image/png', 'image/webp']:
                                    issues.append(f"Example {i}: Unsupported image format {mime_type}")
                                
                            except Exception as e:
                                issues.append(f"Example {i}: Invalid image data - {e}")
                        
                        elif item_type == 'text':
                            has_text = True
                            if 'text' not in item:
                                issues.append(f"Example {i}: Missing 'text' field in text item")
                                continue
                            
                            text_content = item['text']
                            print(f"      📝 Text: {len(text_content)} chars")
                            
                            # Check for extremely long text
                            if len(text_content) > 8192:  # Common context limit
                                issues.append(f"Example {i}: Text too long ({len(text_content)} chars)")
                    
                    if not has_image:
                        issues.append(f"Example {i}: VLM training requires at least one image per example")
                    
                    if not has_text:
                        issues.append(f"Example {i}: Missing text content in user message")
                
                elif role == 'assistant':
                    if not isinstance(content, str):
                        issues.append(f"Example {i}: Assistant content should be string, got {type(content)}")
                    else:
                        print(f"    🤖 Response: {len(content)} chars")
            
        except json.JSONDecodeError as e:
            issues.append(f"Example {i}: Invalid JSON - {e}")
        except Exception as e:
            issues.append(f"Example {i}: Unexpected error - {e}")
    
    # Summary
    print(f"\n📊 Summary:")
    print(f"  Total examples: {len(lines)}")
    print(f"  Total data size: {total_size/1024/1024:.1f}MB")
    print(f"  Issues found: {len(issues)}")
    
    if issues:
        print(f"\n❌ Issues Found:")
        for issue in issues[:10]:  # Show first 10 issues
            print(f"  • {issue}")
        if len(issues) > 10:
            print(f"  ... and {len(issues) - 10} more issues")
    else:
        print(f"✅ All examples passed validation!")
    
    return len(issues) == 0

def fix_common_issues(input_file, output_file):
    """Fix common issues in JSONL file"""
    
    print("🔧 Fixing common issues...")
    
    fixed_data = []
    
    with open(input_file, 'r') as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines, 1):
        try:
            data = json.loads(line.strip())
            
            # Fix each message
            for msg in data['messages']:
                if msg['role'] == 'user' and isinstance(msg['content'], list):
                    for item in msg['content']:
                        if item['type'] == 'image_url':
                            url = item['image_url']['url']
                            
                            if url.startswith('data:image/'):
                                try:
                                    header, base64_data = url.split(',', 1)
                                    image_bytes = base64.b64decode(base64_data)
                                    img = Image.open(io.BytesIO(image_bytes))
                                    
                                    # Resize if too large
                                    max_size = (2048, 2048)  # Adjust based on Fireworks limits
                                    if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                                        print(f"  📐 Resizing image {i}: {img.size} -> ", end="")
                                        img.thumbnail(max_size, Image.Resampling.LANCZOS)
                                        print(f"{img.size}")
                                        
                                        # Re-encode
                                        buffer = io.BytesIO()
                                        format_name = header.split('/')[1].split(';')[0].upper()
                                        if format_name == 'JPG':
                                            format_name = 'JPEG'
                                        
                                        img.save(buffer, format=format_name, quality=85, optimize=True)
                                        new_base64 = base64.b64encode(buffer.getvalue()).decode()
                                        
                                        # Update URL
                                        item['image_url']['url'] = f"data:image/{format_name.lower()};base64,{new_base64}"
                                
                                except Exception as e:
                                    print(f"  ❌ Could not fix image {i}: {e}")
            
            fixed_data.append(data)
            
        except Exception as e:
            print(f"  ❌ Could not process example {i}: {e}")
    
    # Save fixed data
    with open(output_file, 'w') as f:
        for item in fixed_data:
            f.write(json.dumps(item) + '\n')
    
    print(f"✅ Fixed data saved to {output_file}")
    return output_file

def test_fireworks_api(api_key, jsonl_file, model_name="accounts/fireworks/models/llava-v15-13b-fireworks"):
    """Test if the data works with Fireworks API"""
    
    print("🚀 Testing with Fireworks API...")
    
    # Load first example
    with open(jsonl_file, 'r') as f:
        first_example = json.loads(f.readline().strip())
    
    url = "https://api.fireworks.ai/inference/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model_name,
        "messages": first_example["messages"][:1],  # Just user message
        "max_tokens": 100
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ API test successful!")
            result = response.json()
            print(f"Response: {result['choices'][0]['message']['content'][:100]}...")
            return True
        else:
            print(f"❌ API test failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ API test error: {e}")
        return False

def create_minimal_test_file():
    """Create a minimal test file for debugging"""
    
    # Create a simple test case
    test_data = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "What color is this square?"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
                        }
                    }
                ]
            },
            {
                "role": "assistant",
                "content": "This is a red square."
            }
        ]
    }
    
    with open("test_minimal.jsonl", "w") as f:
        f.write(json.dumps(test_data) + "\n")
    
    print("✅ Created test_minimal.jsonl")
    return "test_minimal.jsonl"

if __name__ == "__main__":
    # Usage example
    file_path = "fine_tuning_data/data_final.jsonl"  # Replace with your file
    
    print("Fireworks AI VLM Debug Tool")
    print("=" * 40)
    
    # 1. Validate format
    is_valid = validate_fireworks_format(file_path)
    
    if not is_valid:
        print("\n🔧 Attempting to fix issues...")
        fixed_file = fix_common_issues(file_path, "fixed_" + file_path)
        print(f"✅ Check the fixed file: {fixed_file}")
    
    # 2. Create minimal test
    test_file = create_minimal_test_file()
    
    # 3. Test API (uncomment and add your API key)
    # api_key = "your_fireworks_api_key"
    # test_fireworks_api(api_key, test_file)
    
    print("\n💡 Next steps:")
    print("1. Run this script on your JSONL file")
    print("2. Fix any issues found")
    print("3. Test with the minimal example first")
    print("4. Check Fireworks AI documentation for latest limits")
    print("5. Contact Fireworks support if issues persist")