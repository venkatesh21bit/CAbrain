import cv2
import numpy as np

def skeletonize_fallback(img):
    """
    Standard morphological skeletonization using basic OpenCV operations.
    Used as a fallback if cv2.ximgproc is not available.
    """
    size = np.size(img)
    skel = np.zeros(img.shape, np.uint8)
    
    _, img = cv2.threshold(img, 127, 255, 0)
    element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    
    while True:
        eroded = cv2.erode(img, element)
        temp = cv2.dilate(eroded, element)
        temp = cv2.subtract(img, temp)
        skel = cv2.bitwise_or(skel, temp)
        img = eroded.copy()
        
        zeros = size - cv2.countNonZero(img)
        if zeros == size:
            break
            
    return skel

def extract_connections(image, component_bboxes, text_bboxes, scale=0.25):
    """
    Reconstructs topology by tracing lines between components.
    
    image: PIL Image or numpy array (RGB)
    component_bboxes: list of dicts {"id": str, "bbox": [x1, y1, x2, y2]}
    text_bboxes: list of dicts {"text": str, "bbox": [x1, y1, x2, y2]}
    """
    # 1. Convert to numpy if PIL
    if not isinstance(image, np.ndarray):
        img_np = np.array(image)
        if len(img_np.shape) == 3:
            img_np = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
    else:
        img_np = image.copy()

    # Downscale for memory and speed
    h, w = img_np.shape[:2]
    new_w, new_h = int(w * scale), int(h * scale)
    img_np = cv2.resize(img_np, (new_w, new_h), interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
    
    # 2. Binarize (assuming dark lines on light background)
    # Inverse threshold so lines are white (255) and background is black (0)
    _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    
    # 3. Mask out text and components
    mask = thresh.copy()
    
    # Mask texts completely (draw black rectangles)
    for tb in text_bboxes:
        x1, y1, x2, y2 = [int(v * scale) for v in tb["bbox"]]
        pad = max(1, int(2 * scale))
        cv2.rectangle(mask, (max(0, x1-pad), max(0, y1-pad)), (min(new_w, x2+pad), min(new_h, y2+pad)), 0, -1)
        
    # Mask components with a slight padding to remove symbols but let lines approach the edge
    for cb in component_bboxes:
        x1, y1, x2, y2 = [int(v * scale) for v in cb["bbox"]]
        pad = max(1, int(5 * scale))
        cv2.rectangle(mask, (max(0, x1-pad), max(0, y1-pad)), (min(new_w, x2+pad), min(new_h, y2+pad)), 0, -1)
        
    # 4. Morphological cleaning to remove noise (small dots, thin noise)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    cleaned = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    
    # 5. Skeletonization (Thinning)
    try:
        # Use Zhang-Suen algorithm if opencv-contrib-python is installed
        skeleton = cv2.ximgproc.thinning(cleaned, thinningType=cv2.ximgproc.THINNING_ZHANGSUEN)
    except AttributeError:
        # Fallback to standard morphological operations
        skeleton = skeletonize_fallback(cleaned)
        
    # 6. Connected Components on the skeleton
    # This groups continuous line segments into single components
    num_labels, labels = cv2.connectedComponents(skeleton, connectivity=8)
    
    pipelines = []
    
    # Prepare expanded bounding boxes for intersection testing
    expanded_bboxes = {}
    pad_intersect = max(3, int(30 * scale)) # generous padding to catch lines
    for cb in component_bboxes:
        x1, y1, x2, y2 = [int(v * scale) for v in cb["bbox"]]
        expanded_bboxes[cb["id"]] = [x1-pad_intersect, y1-pad_intersect, x2+pad_intersect, y2+pad_intersect]
        
    # For each line component, find which bounding boxes it intersects
    for label in range(1, num_labels): # 0 is background
        # Create a mask for this line
        line_mask = np.uint8(labels == label) * 255
        
        # Dilate line slightly to ensure it overlaps the expanded bounding boxes
        dilated_line = cv2.dilate(line_mask, kernel, iterations=1)
        
        connected_ids = []
        for cid, bbox in expanded_bboxes.items():
            x1, y1, x2, y2 = bbox
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(dilated_line.shape[1], x2), min(dilated_line.shape[0], y2)
            
            # Check if there are any white pixels in the line mask within this bbox
            roi = dilated_line[y1:y2, x1:x2]
            if cv2.countNonZero(roi) > 0:
                connected_ids.append(cid)
                
        # If this line connects 2 or more components, record it
        if len(connected_ids) >= 2:
            pipelines.append({
                "id": f"PIPE-{label:04d}",
                "connected_components": connected_ids
            })
            
    return pipelines
