import subprocess
from pathlib import Path

URL_FILE = "./input/urls.txt"
OUTPUT_DIR = "./output"

def get_clean_urls(filepath):
    path = Path(filepath)
    if not path.is_file():
        print(f"❌ File '{filepath}' not found at {path.resolve()}")
        return []

    # Read binary bytes and decode safely
    raw_bytes = path.read_bytes()
    
    # Try common encodings
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "latin1"):
        try:
            text = raw_bytes.decode(encoding)
            # Normalize carriage returns and split lines
            lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            urls = [line.strip() for line in lines if line.strip().startswith("http")]
            if urls:
                return urls
        except UnicodeDecodeError:
            continue
            
    return []

# Ensure the output directory exists
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

urls = get_clean_urls(URL_FILE)

# Fallback: prompt user if no URLs were found or file doesn't exist/is empty
if not urls:
    print("⚠️ No valid URLs found in the file.")
    user_input = input("🔗 Please enter a URL to process: ").strip()
    if user_input:
        urls = [user_input]

print(f"Found {len(urls)} valid URL(s) to process.")

if urls:
    # Added -P to specify the output path for yt-dlp
    cmd = [
        "yt-dlp", 
        "-P", OUTPUT_DIR, 
        "-x", 
        "--audio-format", "best", 
        "--embed-thumbnail", 
        "--embed-metadata"
    ]
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] Processing {url}...")
        subprocess.run(cmd + [url])
    print(f"\n✨ All tasks completed! Files saved to '{OUTPUT_DIR}'.")
else:
    print("❌ No URLs provided. Exiting.")