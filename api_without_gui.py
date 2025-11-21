# batch_license_plate_processor.py

import os
import csv
import statistics
import warnings
from pathlib import Path
import torch
import cv2
from PIL import Image, ImageOps
import numpy as np

# Import necessary modules from the original project
import ai.img_model as imgModel
from configParams import Parameters
from helper.text_decorators import convert_english_to_persian, clean_license_plate_text
from ultralytics import YOLO
from model_loader import load_encrypted_torchscript

warnings.filterwarnings("ignore", category=UserWarning)

class BatchLicensePlateProcessor:
    def __init__(self):
        """Initialize the batch processor with models and parameters."""
        self.params = Parameters()
        self.device = self.get_device()
        
        # Load models
        print("Loading models...")
        self.modelPlate = torch.hub.load('yolov5', 'custom', 
                                       self.params.modelPlate_path, 
                                       source='local', force_reload=True)

        key = '\x84*\x92T\x1b\xc4\xa6\x95\x86G\xedK\x17S\xf0\xb3\xe1\x0f\xbfh5\x01\x8d\x8b.\xd7N\x11\xc3\x9d2\xdc'

        try:
            # model = load_encrypted_torchscript(self.params.modelCharX_path, key) # "model/CharsYolo.enc"
            # self.modelCharX = torch.hub.load('yolov5', 'custom', self.params.modelCharX_5_path, source='local', force_reload=True)
            self.modelCharX = YOLO(self.params.modelCharX_11_path)
        except Exception as e:
            print("Access denied.")
            return
    
        # Move models to device if needed
        # self.modelPlate = self.modelPlate.to(self.device)
        # self.modelCharX = self.modelCharX.to(self.device)
        
        print(f"Models loaded successfully on device: {self.device}")
    
    def get_device(self):
        """Determine the device to run PyTorch models on."""
        if torch.cuda.is_available():
            return torch.device("cuda")
        elif torch.backends.mps.is_available():
            return torch.device("mps")
        else:
            return torch.device("cpu")
    
    def load_and_preprocess_image(self, img: Image.Image, is_cropped_plate=False):
        """
        Load and preprocess image similar to the original webcam processing.
        
        Args:
            image_path: Path to the image file
            is_cropped_plate: Whether this is already a cropped plate image
            
        Returns:
            Preprocessed image np.array
        """

        try:
            np_image = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            if np_image is None:
                print(f"Warning: Could not convert PIL image")
                return None
            
            if not is_cropped_plate:
                # For full car images, resize to match webcam processing
                np_image = cv2.resize(np_image, (960, 540))
            
            # Apply the same preprocessing as in the original code
            # Convert to PIL for autocontrast
            # image_rgb = cv2.cvtColor(np_image, cv2.COLOR_BGR2RGB)
            # pil_image = Image.fromarray(image_rgb)
            pil_image = Image.fromarray(np_image)
            
            # Apply autocontrast (same as original)
            enhanced_image = ImageOps.autocontrast(pil_image, cutoff=1)
            
            # Convert back to numpy array
            processed_image = np.array(enhanced_image)
            
            return processed_image
            
        except Exception as e:
            print(f"Error processing image: {e}")
            return None
    
    def detect_plates_in_image(self, image):
        """
        Detect license plates in a full car image.
        
        Args:
            image: Preprocessed image array
            
        Returns:
            List of detected plates with their coordinates and confidence
        """
        try:
            results = self.modelPlate(image).pandas().xyxy[0]
            detected_plates = []
            
            for _, plate in results.iterrows():
                plate_conf = int(plate['confidence'] * 100)
                if plate_conf >= 90:  # Same threshold as original
                    plate_data = {
                        'confidence': plate_conf,
                        'xmin': int(plate['xmin']),
                        'ymin': int(plate['ymin']),
                        'xmax': int(plate['xmax']),
                        'ymax': int(plate['ymax'])
                    }
                    detected_plates.append(plate_data)
            
            return detected_plates
            
        except Exception as e:
            print(f"Error detecting plates: {e}")
            return []
    
    def crop_plate_from_image(self, image, plate_coords):
        """
        Crop the license plate from the full image.
        
        Args:
            image: Full image array
            plate_coords: Dictionary with plate coordinates
            
        Returns:
            Cropped plate image
        """
        try:
            cropped = image[plate_coords['ymin']:plate_coords['ymax'], 
                          plate_coords['xmin']:plate_coords['xmax']]
            return cropped
        except Exception as e:
            print(f"Error cropping plate: {e}")
            return None
    
    def detect_characters_in_plate_5(self, plate_image):
        """
        Detect and recognize characters in a license plate image.
        
        Args:
            plate_image: Cropped license plate image
            
        Returns:
            Tuple of (plate_text, character_confidence_average)
        """
        try:
            chars, confidences = [], []
            results = self.modelCharX(plate_image)
            detections = results.pred[0]
            
            # Sort detections by x coordinate (left to right)
            detections = sorted(detections, key=lambda x: x[0])
            
            for det in detections:
                conf = det[4]
                if conf > 0.5:  # Same threshold as original
                    cls = det[5].item()
                    char = self.params.char_id_dict_5.get(str(int(cls)), '')
                    if char:  # Only add valid characters
                        chars.append(char)
                        confidences.append(conf.item())
            
            plate_text = ''.join(chars)
            char_conf_avg = round(statistics.mean(confidences) * 100) if confidences else 0
            
            return plate_text, char_conf_avg
            
        except Exception as e:
            print(f"Error detecting characters: {e}")
            return "", 0
    
    def detect_characters_in_plate_11(self, croppedPlate):
        chars, confidences, = [], []

        results = self.modelCharX(croppedPlate)
        boxes = results[0].boxes
        # Sort by x1 coordinate
        sorted_boxes = sorted(boxes, key=lambda b: b.xyxy[0][0])

        for b in sorted_boxes:
            conf = float(b.conf[0])
            if conf > 0.5:
                cls = int(b.cls[0])
                char = self.params.char_id_dict_11.get(str(cls), '')
                chars.append(char)
                confidences.append(conf)

        plate_text = ''.join(chars)
        char_conf_avg = round(statistics.mean(confidences) * 100) if confidences else 0

        return plate_text, char_conf_avg

    def process_full_car_images(self, image_file:Image.Image):
        """
        Process car images to detect and read license plates.
    
        Args:
            image_file: a PIL RGB image file
        """
        
        if not image_file:
            print(f"No image file found")
            return
        
        results = []
        # Load and preprocess image
        processed_image = self.load_and_preprocess_image(image_file, is_cropped_plate=False)
        if processed_image is None:
            raise Exception('ERROR_LOADING_PROCESSED_IMAGE')
        
        # Detect plates
        detected_plates = self.detect_plates_in_image(processed_image)
        
        if not detected_plates:
            raise Exception('NO_PLATE_DETECTED')
        
        # Process each detected plate (usually just one)
        for j, plate_coords in enumerate(detected_plates):
            # Crop the plate
            cropped_plate = self.crop_plate_from_image(processed_image, plate_coords)
            if cropped_plate is None:
                continue
            
            # Recognize characters
            # plate_text, char_conf = self.detect_characters_in_plate_5(cropped_plate)
            plate_text, char_conf = self.detect_characters_in_plate_11(cropped_plate)

            # Clean and validate plate text
            if len(plate_text) >= 6:  # Minimum expected length
                clean_text = clean_license_plate_text(plate_text)
                persian_text = convert_english_to_persian(clean_text, display=True)
                status = 'success'
            else:
                clean_text = plate_text
                persian_text = plate_text
                status = 'low_confidence'
            
            # filename = image_file.name if j == 0 else f"{image_file.stem}_plate_{j+1}{image_file.suffix}"
            
            results.append({
                'plate_text': persian_text,
                'plate_text_english': clean_text,
                'confidence': char_conf,
                'plate_confidence': plate_coords['confidence'],
                'status': status
            })
        
        return results

def main():
    """Main function to demonstrate usage."""
    processor = BatchLicensePlateProcessor()
    
    # Example usage
    print("Batch License Plate Recognition Processor")
    print("=" * 50)
    
    # Process full car images
    # results = processor.process_full_car_images(image_file)
    
    print("import this class and use it in your own script")


if __name__ == "__main__":
    main()