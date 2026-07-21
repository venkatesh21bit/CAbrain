import os
import cv2
import json
import shutil
from pathlib import Path
from sahi.slicing import slice_coco

def preprocess_image(image_path, output_path):
    """Applies adaptive thresholding to an image and saves it."""
    # Read as grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"Warning: Could not read {image_path}")
        return False
    
    # Apply adaptive thresholding to normalize line thickness and remove background noise
    # Block size of 15, constant of 5
    binary_img = cv2.adaptiveThreshold(
        img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5
    )
    
    # Save the processed image
    cv2.imwrite(output_path, binary_img)
    return True

def preprocess_dataset(data_dir, split_name):
    """
    Preprocesses a COCO dataset split (e.g. 'train' or 'valid') by 
    binarizing images and then using SAHI to slice them into 640x640 patches.
    """
    split_dir = os.path.join(data_dir, split_name)
    annotation_file = os.path.join(split_dir, "_annotations.coco.json")
    
    if not os.path.exists(annotation_file):
        print(f"Annotation file not found: {annotation_file}")
        return
        
    preprocessed_dir = os.path.join(data_dir, f"{split_name}_preprocessed")
    sliced_dir = os.path.join(data_dir, f"{split_name}_sliced")
    
    os.makedirs(preprocessed_dir, exist_ok=True)
    os.makedirs(sliced_dir, exist_ok=True)
    
    print(f"Preprocessing images for {split_name} split...")
    # Read the COCO JSON to get the image names
    with open(annotation_file, 'r') as f:
        coco_data = json.load(f)
        
    for image_info in coco_data['images']:
        file_name = image_info['file_name']
        src_path = os.path.join(split_dir, file_name)
        dst_path = os.path.join(preprocessed_dir, file_name)
        
        if os.path.exists(src_path):
            preprocess_image(src_path, dst_path)
        else:
            print(f"Warning: Missing image {src_path}")
            
    # Copy annotation file to the preprocessed dir
    preprocessed_annotation_file = os.path.join(preprocessed_dir, "_annotations.coco.json")
    shutil.copy2(annotation_file, preprocessed_annotation_file)
    
    print(f"Slicing images for {split_name} split using SAHI...")
    # Use SAHI to slice the preprocessed dataset
    slice_coco(
        coco_annotation_file_path=preprocessed_annotation_file,
        image_dir=preprocessed_dir,
        output_coco_annotation_file_name=f"{split_name}_sliced_640",
        ignore_negative_samples=False,
        output_dir=sliced_dir,
        slice_height=640,
        slice_width=640,
        overlap_height_ratio=0.15,
        overlap_width_ratio=0.15,
        min_area_ratio=0.1
    )
    
    print(f"Completed processing for {split_name} split.")
    print(f"Sliced dataset available at: {sliced_dir}")

if __name__ == "__main__":
    dataset_base_dir = r"c:\Users\91902\Documents\Other_Projects\vj_brain\data\P-id Diagram.coco"
    
    # Process train, valid, test splits if they exist
    for split in ["train", "valid", "test"]:
        if os.path.exists(os.path.join(dataset_base_dir, split)):
            preprocess_dataset(dataset_base_dir, split)
