import os
import json
import torch
from torch.utils.data import Dataset, DataLoader
import torchvision
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.transforms import v2 as T
from torchvision import tv_tensors
import cv2
import numpy as np

class PIDCocoDataset(Dataset):
    def __init__(self, root_dir, annotation_file, transforms=None):
        self.root_dir = root_dir
        self.transforms = transforms
        
        with open(annotation_file, 'r') as f:
            self.coco = json.load(f)
            
        self.images = self.coco['images']
        self.annotations = self.coco['annotations']
        
        # Create a mapping from image_id to annotations
        self.img_to_anns = {}
        for ann in self.annotations:
            img_id = ann['image_id']
            if img_id not in self.img_to_anns:
                self.img_to_anns[img_id] = []
            self.img_to_anns[img_id].append(ann)
            
    def __len__(self):
        return len(self.images)
        
    def __getitem__(self, idx):
        img_info = self.images[idx]
        img_id = img_info['id']
        img_path = os.path.join(self.root_dir, img_info['file_name'])
        
        # Read image
        img = cv2.imread(img_path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Get annotations
        anns = self.img_to_anns.get(img_id, [])
        
        boxes = []
        labels = []
        for ann in anns:
            x, y, w, h = ann['bbox']
            # Convert to [xmin, ymin, xmax, ymax]
            boxes.append([x, y, x + w, y + h])
            # COCO category ids can be 0-indexed, PyTorch expects background=0
            labels.append(ann['category_id'] + 1)
            
        if len(boxes) > 0:
            boxes = torch.as_tensor(boxes, dtype=torch.float32)
            labels = torch.as_tensor(labels, dtype=torch.int64)
        else:
            # Handle negative samples
            boxes = torch.zeros((0, 4), dtype=torch.float32)
            labels = torch.zeros((0,), dtype=torch.int64)
            
        area = (boxes[:, 3] - boxes[:, 1]) * (boxes[:, 2] - boxes[:, 0]) if len(boxes) > 0 else torch.zeros((0,))
        iscrowd = torch.zeros((len(boxes),), dtype=torch.int64)
        
        # Wrap image and boxes in tv_tensors for v2 transforms
        img = tv_tensors.Image(img.transpose(2, 0, 1)) # C, H, W
        target = {
            "boxes": tv_tensors.BoundingBoxes(boxes, format=tv_tensors.BoundingBoxFormat.XYXY, canvas_size=img.shape[-2:]),
            "labels": labels,
            "image_id": torch.tensor([img_id]),
            "area": area,
            "iscrowd": iscrowd
        }
        
        if self.transforms is not None:
            img, target = self.transforms(img, target)
            
        return img, target

def get_transform(train):
    transforms = []
    if train:
        transforms.append(T.RandomHorizontalFlip(0.5))
        # More augmentations can be added here
    transforms.append(T.ToDtype(torch.float, scale=True))
    transforms.append(T.SanitizeBoundingBoxes())
    return T.Compose(transforms)

def collate_fn(batch):
    return tuple(zip(*batch))

def get_model(num_classes):
    # Load a pre-trained model for classification and return
    # it with the modified head. We use v2 for better baseline accuracy.
    model = torchvision.models.detection.fasterrcnn_resnet50_fpn_v2(weights="DEFAULT")
    
    # Get number of input features for the classifier
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    
    # Replace the pre-trained head with a new one
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model

def main():
    device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')
    print(f"Using device: {device}")
    
    # 33 classes in the dataset + 1 background = 34
    num_classes = 34
    
    # Dataset paths
    base_dir = r"c:\Users\91902\Documents\Other_Projects\vj_brain\data\P-id Diagram.coco"
    train_dir = os.path.join(base_dir, "train_sliced")
    train_ann = os.path.join(train_dir, "train_sliced_640_coco.json")
    
    if not os.path.exists(train_ann):
        print(f"Annotation file not found: {train_ann}")
        return
        
    dataset = PIDCocoDataset(train_dir, train_ann, transforms=get_transform(train=True))
    
    data_loader = DataLoader(
        dataset, batch_size=2, shuffle=True, num_workers=0,
        collate_fn=collate_fn
    )
    
    model = get_model(num_classes)
    model.to(device)
    
    # Construct an optimizer
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.SGD(params, lr=0.005, momentum=0.9, weight_decay=0.0005)
    
    # Learning rate scheduler
    lr_scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=3, gamma=0.1)
    
    num_epochs = 5
    print("Starting training...")
    for epoch in range(num_epochs):
        model.train()
        epoch_loss = 0
        for images, targets in data_loader:
            images = list(image.to(device) for image in images)
            targets = [{k: v.to(device) for k, v in t.items()} for t in targets]
            
            loss_dict = model(images, targets)
            losses = sum(loss for loss in loss_dict.values())
            
            optimizer.zero_grad()
            losses.backward()
            optimizer.step()
            
            epoch_loss += losses.item()
            
        lr_scheduler.step()
        print(f"Epoch {epoch+1}/{num_epochs}, Loss: {epoch_loss/len(data_loader):.4f}")
        
        # Save checkpoint
        torch.save(model.state_dict(), f"faster_rcnn_pid_epoch_{epoch}.pth")

    print("Training finished.")

if __name__ == "__main__":
    main()
