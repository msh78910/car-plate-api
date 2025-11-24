#!/usr/bin/env python3
"""
API Usage Examples for Persian License Plate Recognition
"""

import requests
import json
from pathlib import Path

# Configuration
API_BASE_URL = "http://localhost:8000"
API_KEY = "change_me"  # Change this to match your PLATE_API_KEY

headers = {
    "x-api-key": API_KEY
}


def check_health():
    """Check if API is running and healthy"""
    print("Checking API health...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        if response.status_code == 200:
            print("✓ API is healthy!")
            print(f"Response: {response.json()}")
            return True
        else:
            print(f"✗ API returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to API. Is it running?")
        print(f"  Make sure the API is accessible at {API_BASE_URL}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def recognize_plate(image_path):
    """
    Recognize license plate from an image
    
    Args:
        image_path: Path to image file
        
    Returns:
        dict: Recognition results
    """
    image_path = Path(image_path)
    
    if not image_path.exists():
        print(f"✗ Image file not found: {image_path}")
        return None
    
    print(f"\nProcessing image: {image_path.name}")
    
    try:
        with open(image_path, 'rb') as f:
            files = {'files': (image_path.name, f)}
            
            response = requests.post(
                f"{API_BASE_URL}/predict",
                headers=headers,
                files=files
            )
        
        if response.status_code == 200:
            results = response.json()
            print(f"✓ Successfully processed")
            print(json.dumps(results, indent=2, ensure_ascii=False))
            return results
        else:
            print(f"✗ API error: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return None


def recognize_multiple_plates(image_paths):
    """
    Recognize license plates from multiple images
    
    Args:
        image_paths: List of paths to image files
        
    Returns:
        dict: Recognition results
    """
    print(f"\nProcessing {len(image_paths)} images...")
    
    files = []
    for image_path in image_paths:
        image_path = Path(image_path)
        if not image_path.exists():
            print(f"  ⚠ Skipping: {image_path} (not found)")
            continue
        
        files.append(('files', (image_path.name, open(image_path, 'rb'))))
    
    if not files:
        print("✗ No valid image files provided")
        return None
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/predict",
            headers=headers,
            files=files
        )
        
        # Close all files
        for _, (_, file_obj) in files:
            file_obj.close()
        
        if response.status_code == 200:
            results = response.json()
            print(f"✓ Successfully processed all images")
            print(json.dumps(results, indent=2, ensure_ascii=False))
            return results
        else:
            print(f"✗ API error: {response.status_code}")
            print(response.text)
            return None
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return None


def main():
    """Main function with examples"""
    
    print("=" * 50)
    print("Persian License Plate API - Client Examples")
    print("=" * 50)
    
    # Check health first
    if not check_health():
        print("\nPlease start the API first:")
        print("  docker-compose up")
        return
    
    # Example 1: Single image
    print("\n" + "=" * 50)
    print("Example 1: Single Image Recognition")
    print("=" * 50)
    
    # Replace with actual image path
    example_image = "./car_photos/949.jpg"  # Update with actual path
    if Path(example_image).exists():
        recognize_plate(example_image)
    else:
        print(f"Example image not found: {example_image}")
        print("Please provide a valid image path")
    
    # Example 2: Multiple images
    print("\n" + "=" * 50)
    print("Example 2: Multiple Images Recognition")
    print("=" * 50)
    
    example_images = [
        "./car_photos/949.jpg",
        "./car_photos/iran99-600x385.jpg"
    ]
    existing_images = [img for img in example_images if Path(img).exists()]
    
    if existing_images:
        recognize_multiple_plates(existing_images)
    else:
        print("No example images found in ./car_photos/")
    
    print("\n" + "=" * 50)
    print("Examples completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
