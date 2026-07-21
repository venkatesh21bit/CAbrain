import json
import os

def create_cell(cell_type, source, outputs=[]):
    return {
        "cell_type": cell_type,
        "metadata": {},
        "source": source if isinstance(source, list) else [source],
        "execution_count": None if cell_type == "code" else None,
        "outputs": outputs if cell_type == "code" else None
    }

cells = []

# Markdown cell
cells.append(create_cell("markdown", [
    "# High-Precision P&ID Parsing on Colab (Full Image)\n",
    "\n",
    "This notebook trains a Faster R-CNN object detection model on full-resolution P&ID diagrams. It overrides the default Region Proposal Network (RPN) anchor sizes to aggressively target tiny instrumentation symbols on the giant un-sliced sheets."
]))

# Code cell: Mount Drive
cells.append(create_cell("code", [
    "from google.colab import drive\n",
    "drive.mount('/content/drive')\n",
    "\n",
    "# Replace this path with the path where you uploaded 'P-id Diagram.coco' in your Google Drive\n",
    "dataset_path = '/content/drive/MyDrive/P-id Diagram.coco'\n",
    "print(f\"Dataset Path: {dataset_path}\")"
]))

# Code cell: Imports
cells.append(create_cell("code", [
    "import os\n",
    "import json\n",
    "import torch\n",
    "import torchvision\n",
    "import cv2\n",
    "import numpy as np\n",
    "from torch.utils.data import Dataset, DataLoader\n",
    "from torchvision.models.detection.faster_rcnn import FastRCNNPredictor\n",
    "from torchvision.models.detection.rpn import AnchorGenerator\n",
    "from torchvision.transforms import v2 as T\n",
    "from torchvision import tv_tensors\n",
    "from tqdm.notebook import tqdm\n"
]))

# Code cell: Dataset
cells.append(create_cell("code", [
    "class PIDCocoDataset(Dataset):\n",
    "    def __init__(self, root_dir, transforms=None):\n",
    "        self.root_dir = root_dir\n",
    "        self.transforms = transforms\n",
    "        \n",
    "        # Use original train annotations\n",
    "        annotation_file = os.path.join(root_dir, 'train', '_annotations.coco.json')\n",
    "        with open(annotation_file, 'r') as f:\n",
    "            self.coco = json.load(f)\n",
    "            \n",
    "        self.images = self.coco['images']\n",
    "        self.annotations = self.coco['annotations']\n",
    "        \n",
    "        self.img_to_anns = {}\n",
    "        for ann in self.annotations:\n",
    "            img_id = ann['image_id']\n",
    "            if img_id not in self.img_to_anns:\n",
    "                self.img_to_anns[img_id] = []\n",
    "            self.img_to_anns[img_id].append(ann)\n",
    "            \n",
    "    def __len__(self):\n",
    "        return len(self.images)\n",
    "        \n",
    "    def __getitem__(self, idx):\n",
    "        img_info = self.images[idx]\n",
    "        img_id = img_info['id']\n",
    "        img_path = os.path.join(self.root_dir, 'train', img_info['file_name'])\n",
    "        \n",
    "        img = cv2.imread(img_path)\n",
    "        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)\n",
    "        \n",
    "        anns = self.img_to_anns.get(img_id, [])\n",
    "        \n",
    "        boxes = []\n",
    "        labels = []\n",
    "        for ann in anns:\n",
    "            x, y, w, h = ann['bbox']\n",
    "            boxes.append([x, y, x + w, y + h])\n",
    "            labels.append(ann['category_id'] + 1) # Background is 0\n",
    "            \n",
    "        if len(boxes) > 0:\n",
    "            boxes = torch.as_tensor(boxes, dtype=torch.float32)\n",
    "            labels = torch.as_tensor(labels, dtype=torch.int64)\n",
    "        else:\n",
    "            boxes = torch.zeros((0, 4), dtype=torch.float32)\n",
    "            labels = torch.zeros((0,), dtype=torch.int64)\n",
    "            \n",
    "        area = (boxes[:, 3] - boxes[:, 1]) * (boxes[:, 2] - boxes[:, 0]) if len(boxes) > 0 else torch.zeros((0,))\n",
    "        iscrowd = torch.zeros((len(boxes),), dtype=torch.int64)\n",
    "        \n",
    "        img = tv_tensors.Image(img.transpose(2, 0, 1))\n",
    "        target = {\n",
    "            'boxes': tv_tensors.BoundingBoxes(boxes, format=tv_tensors.BoundingBoxFormat.XYXY, canvas_size=img.shape[-2:]),\n",
    "            'labels': labels,\n",
    "            'image_id': torch.tensor([img_id]),\n",
    "            'area': area,\n",
    "            'iscrowd': iscrowd\n",
    "        }\n",
    "        \n",
    "        if self.transforms is not None:\n",
    "            img, target = self.transforms(img, target)\n",
    "            \n",
    "        return img, target\n",
    "\n",
    "def get_transform():\n",
    "    return T.Compose([\n",
    "        T.ToDtype(torch.float, scale=True),\n",
    "        T.SanitizeBoundingBoxes()\n",
    "    ])\n",
    "\n",
    "def collate_fn(batch):\n",
    "    return tuple(zip(*batch))\n"
]))

# Code cell: Model Setup
cells.append(create_cell("code", [
    "def get_tuned_model(num_classes):\n",
    "    # Configure tiny anchor sizes for the RPN\n",
    "    # Standard Faster R-CNN uses (32, 64, 128, 256, 512)\n",
    "    # We are shifting to microscopic anchors to find symbols in the full massive image\n",
    "    anchor_sizes = ((4,), (8,), (16,), (32,), (64,))\n",
    "    aspect_ratios = ((0.5, 1.0, 2.0),) * len(anchor_sizes)\n",
    "    rpn_anchor_generator = AnchorGenerator(\n",
    "        sizes=anchor_sizes,\n",
    "        aspect_ratios=aspect_ratios\n",
    "    )\n",
    "    \n",
    "    # Load a pre-trained ResNet50 backbone model\n",
    "    # max_size=2048 dynamically downscales images just enough to prevent OOM errors on A100/V100 GPUs\n",
    "    model = torchvision.models.detection.fasterrcnn_resnet50_fpn_v2(\n",
    "        weights='DEFAULT', \n",
    "        rpn_anchor_generator=rpn_anchor_generator,\n",
    "        max_size=2048\n",
    "    )\n",
    "    \n",
    "    in_features = model.roi_heads.box_predictor.cls_score.in_features\n",
    "    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)\n",
    "    return model\n"
]))

# Code cell: Training Loop
cells.append(create_cell("code", [
    "device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')\n",
    "print(f\"Training on: {device}\")\n",
    "\n",
    "num_classes = 34 # 33 object classes + 1 background\n",
    "\n",
    "# Create Dataset and DataLoader\n",
    "dataset = PIDCocoDataset(dataset_path, transforms=get_transform())\n",
    "\n",
    "# Note: With large images, keep batch size small (1 or 2) to avoid OOM\n",
    "data_loader = DataLoader(dataset, batch_size=2, shuffle=True, num_workers=2, collate_fn=collate_fn)\n",
    "\n",
    "model = get_tuned_model(num_classes)\n",
    "model.to(device)\n",
    "\n",
    "params = [p for p in model.parameters() if p.requires_grad]\n",
    "optimizer = torch.optim.SGD(params, lr=0.005, momentum=0.9, weight_decay=0.0005)\n",
    "lr_scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=3, gamma=0.1)\n",
    "\n",
    "num_epochs = 5\n",
    "output_dir = '/content/drive/MyDrive/PID_Weights/'\n",
    "os.makedirs(output_dir, exist_ok=True)\n",
    "\n",
    "for epoch in range(num_epochs):\n",
    "    model.train()\n",
    "    epoch_loss = 0\n",
    "    \n",
    "    print(f\"\\nEpoch {epoch+1}/{num_epochs}\")\n",
    "    progress_bar = tqdm(data_loader, desc=\"Training Iterations\")\n",
    "    \n",
    "    for images, targets in progress_bar:\n",
    "        images = list(image.to(device) for image in images)\n",
    "        targets = [{k: v.to(device) for k, v in t.items()} for t in targets]\n",
    "        \n",
    "        loss_dict = model(images, targets)\n",
    "        losses = sum(loss for loss in loss_dict.values())\n",
    "        \n",
    "        optimizer.zero_grad()\n",
    "        losses.backward()\n",
    "        optimizer.step()\n",
    "        \n",
    "        epoch_loss += losses.item()\n",
    "        progress_bar.set_postfix(loss=losses.item())\n",
    "        \n",
    "    lr_scheduler.step()\n",
    "    print(f\"End of Epoch {epoch+1} - Avg Loss: {epoch_loss/len(data_loader):.4f}\")\n",
    "    \n",
    "    # Save the model to Google Drive\n",
    "    torch.save(model.state_dict(), os.path.join(output_dir, f\"faster_rcnn_pid_full_img_epoch_{epoch}.pth\"))\n",
    "    print(\"Checkpoint Saved!\")\n"
]))

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

with open("c:\\Users\\91902\\Documents\\Other_Projects\\vj_brain\\colab_training.ipynb", "w") as f:
    json.dump(notebook, f, indent=2)
