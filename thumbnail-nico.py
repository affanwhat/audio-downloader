import json
import requests
from bs4 import BeautifulSoup

def download_niconico_live_thumbnail(program_id):
    url = f"https://live.nicovideo.jp/watch/{program_id}"
    headers = {"User-Agent": "Mozilla/5.0"}
    
    print(f"Fetching details for live program: {program_id}...")
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        print(f"Failed to access page. Status code: {response.status_code}")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    embedded_data = soup.find("script", id="embedded-data")
    
    if not embedded_data:
        print("Could not find embedded data on the live page.")
        return

    try:
        props_str = embedded_data.get("data-props")
        if not props_str:
            print("Could not find data-props attribute.")
            return
            
        json_data = json.loads(props_str)
        
        # Navigate the JSON structure based on your data snippet
        thumbnail_dict = (
            json_data.get("program", {})
            .get("thumbnail", {})
        )
        
        # Look for a high-res option first, or fall back to large/small
        thumbnail_url = None
        if "huge" in thumbnail_dict and isinstance(thumbnail_dict["huge"], dict):
            # Prefer 1280x720 or 640x360 if available
            huge = thumbnail_dict["huge"]
            thumbnail_url = huge.get("s1280x720") or huge.get("s640x360") or huge.get("s1920x1080")
            
        if not thumbnail_url:
            thumbnail_url = thumbnail_dict.get("large") or thumbnail_dict.get("small")
            
        if not thumbnail_url:
            print("Thumbnail URL not found in the live stream data.")
            return
            
        print(f"Found thumbnail URL: {thumbnail_url}")
        
        img_response = requests.get(thumbnail_url, headers=headers)
        if img_response.status_code == 200:
            filename = f"./output/{program_id}.jpg"
            with open(filename, "wb") as f:
                f.write(img_response.content)
            print(f"Success! Thumbnail saved as '{filename}'")
        else:
            print("Failed to download the image file.")
            
    except Exception as e:
        print(f"An error occurred while parsing the data: {e}")

# Example usage:
download_niconico_live_thumbnail("lv351132329")