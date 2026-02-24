import requests
import os
import sys

URL = "https://telegram.org/dl/desktop/mac"
OUTPUT_FILE = "Telegram_Desktop.dmg"
MIN_SIZE_MB = 50

def download_file():
    print(f"Starting download from {URL}...")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        # Initiate request with stream=True
        with requests.get(URL, headers=headers, stream=True, timeout=30) as r:
            r.raise_for_status()
            
            # Check for redirect (requests handles it, but good to know final URL)
            print(f"Connected. Downloading from: {r.url}")
            
            total_length = r.headers.get('content-length')
            if total_length:
                print(f"Total file size: {int(total_length) / (1024*1024):.2f} MB")
            else:
                print("Total file size unknown (chunked encoding).")

            downloaded = 0
            last_reported = 0
            report_interval = 10 * 1024 * 1024  # 10 MB

            with open(OUTPUT_FILE, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if downloaded - last_reported >= report_interval:
                            print(f"Progress: {downloaded / (1024*1024):.2f} MB downloaded...")
                            last_reported = downloaded
            
            print(f"Download complete. Final size: {downloaded / (1024*1024):.2f} MB")
            
            # Validation
            if downloaded < MIN_SIZE_MB * 1024 * 1024:
                print(f"ERROR: File size is too small (< {MIN_SIZE_MB} MB). It might be a broken download or an HTML page.")
                sys.exit(1)
            else:
                print(f"SUCCESS: File saved to {os.path.abspath(OUTPUT_FILE)}")
                
    except Exception as e:
        print(f"ERROR: Download failed. {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    download_file()
