import requests
import os
import hashlib
from urllib.parse import urlparse
from pathlib import Path

def calculate_file_hash(filepath):
    """Calculate MD5 hash of a file to check for duplicates"""
    hash_md5 = hashlib.md5()
    try:
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except IOError:
        return None

def is_safe_to_download(response, max_size_mb=10):
    """
    Check if it's safe to download the file based on:
    - Content-Type (should be an image)
    - Content-Length (should not exceed max_size_mb)
    """
    # Check content type
    content_type = response.headers.get('Content-Type', '').lower()
    if not content_type.startswith('image/'):
        return False, f"Content-Type '{content_type}' is not an image"
    
    # Check content length
    content_length = response.headers.get('Content-Length')
    if content_length:
        size_mb = int(content_length) / (1024 * 1024)
        if size_mb > max_size_mb:
            return False, f"File size {size_mb:.2f}MB exceeds limit of {max_size_mb}MB"
    
    return True, "Safe to download"

def download_image(url, download_dir):
    """Download a single image from URL with safety checks"""
    try:
        # Send HEAD request first to check headers
        head_response = requests.head(url, timeout=10, allow_redirects=True)
        head_response.raise_for_status()
        
        # Check if it's safe to download
        safe, message = is_safe_to_download(head_response)
        if not safe:
            return False, f"Safety check failed: {message}"
        
        # Get the final URL after redirects
        final_url = head_response.url
        
        # Extract filename from URL
        parsed_url = urlparse(final_url)
        filename = os.path.basename(parsed_url.path)
        
        # Generate a filename if not available from URL
        if not filename:
            content_type = head_response.headers.get('Content-Type', '')
            extension = content_type.split('/')[-1] if '/' in content_type else 'jpg'
            filename = f"downloaded_image.{extension}"
        
        filepath = os.path.join(download_dir, filename)
        
        # Check if file already exists with same content
        if os.path.exists(filepath):
            # Send GET request to compare content
            get_response = requests.get(final_url, stream=True, timeout=10)
            get_response.raise_for_status()
            
            # Calculate hash of existing file and new content
            existing_hash = calculate_file_hash(filepath)
            
            temp_hash = hashlib.md5()
            for chunk in get_response.iter_content(chunk_size=4096):
                if chunk:
                    temp_hash.update(chunk)
            
            if existing_hash == temp_hash.hexdigest():
                return True, f"Duplicate image skipped: {filename}"
        
        # Download the image if it's not a duplicate
        response = requests.get(final_url, stream=True, timeout=10)
        response.raise_for_status()
        
        # Save the image
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return True, f"Successfully fetched: {filename}"
        
    except requests.exceptions.RequestException as e:
        return False, f"Connection error: {e}"
    except Exception as e:
        return False, f"An error occurred: {e}"

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web")
    print("In the spirit of Ubuntu: 'I am because we are'\n")
    
    # Create directory if it doesn't exist
    download_dir = "Fetched_Images"
    os.makedirs(download_dir, exist_ok=True)
    
    # Get URLs from user
    urls_input = input("Please enter image URLs (separated by commas): ").strip()
    urls = [url.strip() for url in urls_input.split(',') if url.strip()]
    
    if not urls:
        print("No URLs provided. Exiting.")
        return
    
    print(f"\nAttempting to fetch {len(urls)} image(s)...\n")
    
    success_count = 0
    for i, url in enumerate(urls, 1):
        print(f"Processing URL {i}/{len(urls)}: {url}")
        success, message = download_image(url, download_dir)
        
        if success:
            print(f"✓ {message}")
            success_count += 1
        else:
            print(f"✗ {message}")
    
    print(f"\nProcessed {len(urls)} URL(s). Successfully fetched {success_count} image(s).")
    print("\nConnection strengthened. Community enriched.")

if __name__ == "__main__":
    main()