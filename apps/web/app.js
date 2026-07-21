document.addEventListener('DOMContentLoaded', () => {
    const uploadInput = document.getElementById('upload-input');
    const emptyState = document.getElementById('empty-state');
    const canvasWrapper = document.getElementById('canvas-wrapper');
    const pidImage = document.getElementById('pid-image');
    const overlaysContainer = document.getElementById('overlays-container');
    const viewerControls = document.getElementById('viewer-controls');
    
    const componentsList = document.getElementById('components-list');
    const detectionCount = document.getElementById('detection-count');
    const tabs = document.querySelectorAll('.tab');
    const searchInput = document.getElementById('search-input');
    
    let currentDetections = [];
    let currentFilter = 'all';
    let searchQuery = '';
    
    // Pan & Zoom State
    let scale = 1;
    let translateX = 0;
    let translateY = 0;
    let isDragging = false;
    let startX, startY;
    
    // Config
    const API_URL = 'http://127.0.0.1:8000/api/detect';

    // File Upload Handler
    uploadInput.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        // Reset state
        scale = 1;
        translateX = 0;
        translateY = 0;
        updateTransform();
        
        // Show image immediately locally
        const objUrl = URL.createObjectURL(file);
        pidImage.src = objUrl;
        
        pidImage.onload = () => {
            emptyState.style.display = 'none';
            canvasWrapper.style.display = 'block';
            viewerControls.style.display = 'flex';
            
            // Calculate scale to fit image in container
            requestAnimationFrame(() => {
                const container = document.getElementById('viewer-container');
                const imgW = pidImage.naturalWidth;
                const imgH = pidImage.naturalHeight;
                
                const rect = container.getBoundingClientRect();
                const scaleX = rect.width / imgW;
                const scaleY = rect.height / imgH;
                scale = Math.min(scaleX, scaleY) * 0.95; // Fit with 5% padding
                
                // Center image initially
                translateX = (rect.width - imgW * scale) / 2;
                translateY = (rect.height - imgH * scale) / 2;
                updateTransform();
            });
        };

        // Send to API
        const formData = new FormData();
        formData.append('file', file);
        
        componentsList.innerHTML = '<div style="padding: 20px; text-align: center;">Running detection...</div>';
        
        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            
            if (data.status === 'success') {
                currentDetections = data.detections;
                renderOverlays();
                renderSidebar();
            }
        } catch (err) {
            console.error("Error during detection:", err);
            componentsList.innerHTML = '<div style="padding: 20px; color: red;">Failed to connect to API</div>';
        }
    });

    // Panning Logic
    canvasWrapper.addEventListener('mousedown', (e) => {
        // Only drag if left clicking on the wrapper (not on a bbox)
        if (e.target !== canvasWrapper && e.target !== pidImage) return;
        isDragging = true;
        startX = e.clientX - translateX;
        startY = e.clientY - translateY;
    });

    window.addEventListener('mousemove', (e) => {
        if (!isDragging) return;
        translateX = e.clientX - startX;
        translateY = e.clientY - startY;
        updateTransform();
    });

    window.addEventListener('mouseup', () => {
        isDragging = false;
    });

    // Zooming Logic (Wheel)
    document.getElementById('viewer-container').addEventListener('wheel', (e) => {
        if (canvasWrapper.style.display === 'none') return;
        e.preventDefault();
        
        const zoomSensitivity = 0.1;
        const delta = e.deltaY > 0 ? -1 : 1;
        
        // Get mouse position relative to container
        const rect = document.getElementById('viewer-container').getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;
        
        // Calculate point to zoom into
        const pointX = (mouseX - translateX) / scale;
        const pointY = (mouseY - translateY) / scale;
        
        // Apply zoom
        let newScale = scale + (delta * zoomSensitivity * scale);
        newScale = Math.max(0.005, Math.min(newScale, 50)); // wider bounds
        
        // Adjust translation to zoom into mouse point
        translateX = mouseX - (pointX * newScale);
        translateY = mouseY - (pointY * newScale);
        scale = newScale;
        
        updateTransform();
    });

    // Controls
    document.getElementById('btn-zoom-in').addEventListener('click', () => {
        scale = Math.min(scale * 1.2, 10);
        updateTransform();
    });
    
    document.getElementById('btn-zoom-out').addEventListener('click', () => {
        scale = Math.max(scale / 1.2, 0.005);
        updateTransform();
    });
    
    document.getElementById('btn-reset').addEventListener('click', () => {
        const container = document.getElementById('viewer-container');
        const imgW = pidImage.naturalWidth;
        const imgH = pidImage.naturalHeight;
        
        const rect = container.getBoundingClientRect();
        const scaleX = rect.width / imgW;
        const scaleY = rect.height / imgH;
        scale = Math.min(scaleX, scaleY) * 0.95;
        translateX = (rect.width - imgW * scale) / 2;
        translateY = (rect.height - imgH * scale) / 2;
        updateTransform();
    });

    function updateTransform() {
        // Use toFixed(2) to prevent scientific notation (e.g. 1e-13) which breaks CSS transform parsing
        canvasWrapper.style.transform = `translate(${translateX.toFixed(2)}px, ${translateY.toFixed(2)}px) scale(${scale.toFixed(4)})`;
    }

    // Render Bounding Boxes
    function renderOverlays() {
        overlaysContainer.innerHTML = '';
        
        currentDetections.forEach(det => {
            const [x1, y1, x2, y2] = det.bbox;
            const width = x2 - x1;
            const height = y2 - y1;
            
            const box = document.createElement('div');
            box.className = 'bbox';
            box.id = `bbox-${det.id}`;
            box.style.left = `${x1}px`;
            box.style.top = `${y1}px`;
            box.style.width = `${width}px`;
            box.style.height = `${height}px`;
            
            // Apply color based on group
            let colorVar = '--box-equip';
            if (det.group === 'Valve') colorVar = '--box-valve';
            else if (det.group === 'Instrument') colorVar = '--box-inst';
            
            box.style.backgroundColor = `var(${colorVar})`;
            box.style.borderColor = `var(${colorVar}-border)`;
            
            // Tooltip
            const tooltip = document.createElement('div');
            tooltip.className = 'bbox-tooltip';
            tooltip.textContent = `${det.tag} (${Math.round(det.confidence * 100)}%)`;
            box.appendChild(tooltip);
            
            // Click to select
            box.addEventListener('click', (e) => {
                e.stopPropagation();
                selectComponent(det.id);
            });
            
            overlaysContainer.appendChild(box);
        });
    }

    // Sidebar Logic
    tabs.forEach(tab => {
        tab.addEventListener('click', (e) => {
            tabs.forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            currentFilter = e.target.dataset.filter;
            renderSidebar();
        });
    });

    searchInput.addEventListener('input', (e) => {
        searchQuery = e.target.value.toLowerCase();
        renderSidebar();
    });

    function renderSidebar() {
        componentsList.innerHTML = '';
        
        // Filter
        let filtered = currentDetections.filter(d => {
            const matchFilter = currentFilter === 'all' || d.group === currentFilter;
            const matchSearch = d.tag.toLowerCase().includes(searchQuery) || d.category.toLowerCase().includes(searchQuery);
            return matchFilter && matchSearch;
        });
        
        detectionCount.textContent = filtered.length;
        
        // Grouping
        const groups = {};
        filtered.forEach(d => {
            if (!groups[d.group]) groups[d.group] = [];
            groups[d.group].push(d);
        });
        
        // Render
        Object.keys(groups).sort().forEach(groupName => {
            const header = document.createElement('div');
            header.className = 'group-header';
            header.textContent = `${groupName} ${groups[groupName].length}`;
            componentsList.appendChild(header);
            
            groups[groupName].forEach(det => {
                const item = document.createElement('div');
                item.className = 'component-item';
                item.id = `list-item-${det.id}`;
                
                let confClass = 'conf-high';
                if (det.confidence < 0.90) confClass = 'conf-med';
                if (det.confidence < 0.80) confClass = 'conf-low';
                
                item.innerHTML = `
                    <div class="comp-info">
                        <span class="comp-tag">${det.tag}</span>
                        <span class="comp-category">${det.category}</span>
                    </div>
                    <div class="comp-conf ${confClass}">
                        ${Math.round(det.confidence * 100)}%
                    </div>
                `;
                
                item.addEventListener('click', () => {
                    selectComponent(det.id);
                });
                
                componentsList.appendChild(item);
            });
        });
    }

    function selectComponent(id) {
        // Remove active class from all
        document.querySelectorAll('.bbox.active').forEach(el => el.classList.remove('active'));
        document.querySelectorAll('.component-item.active').forEach(el => el.classList.remove('active'));
        
        // Add active to selected
        const box = document.getElementById(`bbox-${id}`);
        const listItem = document.getElementById(`list-item-${id}`);
        
        if (box) box.classList.add('active');
        if (listItem) {
            listItem.classList.add('active');
            listItem.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
        
        // Center camera on box
        const det = currentDetections.find(d => d.id === id);
        if (det && box) {
            const [x1, y1, x2, y2] = det.bbox;
            const cx = x1 + (x2 - x1) / 2;
            const cy = y1 + (y2 - y1) / 2;
            
            const container = document.getElementById('viewer-container');
            
            // Set a good zoom level for viewing components
            scale = 2.5;
            
            // Calculate translate to put cx, cy in center of container
            translateX = (container.clientWidth / 2) - (cx * scale);
            translateY = (container.clientHeight / 2) - (cy * scale);
            
            // Add CSS transition for smooth camera movement
            canvasWrapper.style.transition = 'transform 0.5s cubic-bezier(0.2, 0, 0, 1)';
            updateTransform();
            
            // Remove transition after it's done so panning is instant again
            setTimeout(() => {
                canvasWrapper.style.transition = '';
            }, 500);
        }
    }
});
