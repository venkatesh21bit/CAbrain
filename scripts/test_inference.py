import os
import argparse
import torch
import torchvision
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from sahi import AutoDetectionModel
from sahi.predict import get_sliced_prediction
from sahi.utils.cv import read_image
from sahi.utils.file import download_from_url
from sahi.prediction import ObjectPrediction

def get_model(num_classes):
    model = torchvision.models.detection.fasterrcnn_resnet50_fpn_v2(weights=None)
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model

def main():
    parser = argparse.ArgumentParser(description="Test Inference for P&ID Parser using SAHI")
    parser.add_argument("--image", required=True, help="Path to the large input P&ID image")
    parser.add_argument("--weights", required=True, help="Path to trained model weights (.pth)")
    parser.add_argument("--output_dir", default="output", help="Directory to save the prediction result")
    args = parser.parse_args()
    
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    
    num_classes = 34
    
    # Initialize the PyTorch model and load weights
    model = get_model(num_classes)
    model.load_state_dict(torch.load(args.weights, map_location=device))
    model.to(device)
    model.eval()
    
    print("Model loaded successfully.")
    
    # Wrap model with SAHI
    # Note: TorchVisionDetectionModel is built-in in SAHI, but sometimes requires specific config
    # We define category mapping
    category_mapping = {str(i): f"class_{i}" for i in range(1, num_classes)}
    
    detection_model = AutoDetectionModel.from_pretrained(
        model_type='torchvision',
        model=model,
        confidence_threshold=0.3,
        image_size=640,
        device=device,
        category_mapping=category_mapping
    )
    
    print(f"Running sliced inference on {args.image}...")
    
    # Perform sliced inference
    result = get_sliced_prediction(
        args.image,
        detection_model,
        slice_height=640,
        slice_width=640,
        overlap_height_ratio=0.15,
        overlap_width_ratio=0.15,
        postprocess_type="WBF", # Use Weighted Boxes Fusion
        postprocess_match_metric="IOU",
        postprocess_match_threshold=0.5,
    )
    
    os.makedirs(args.output_dir, exist_ok=True)
    
    print(f"Found {len(result.object_prediction_list)} symbols.")
    
    # Export annotated image
    output_name = os.path.basename(args.image)
    result.export_visuals(export_dir=args.output_dir, file_name=output_name)
    
    print(f"Prediction saved to {os.path.join(args.output_dir, output_name)}")

if __name__ == "__main__":
    main()
