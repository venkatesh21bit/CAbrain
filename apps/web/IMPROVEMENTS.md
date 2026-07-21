# P&ID Verification Engine - Modern Web Application

## Overview

The P&ID Verification Engine has been completely rebuilt from a basic HTML/CSS/JS application to a modern Next.js 16 web application with significantly improved image viewing, zooming, and panning capabilities.

## Key Improvements

### 1. **Modern Framework - Next.js 16**
- Replaced static HTML/JS with Next.js App Router
- Built with React 19 and TypeScript
- Tailwind CSS for responsive, modern styling
- Better performance and development experience

### 2. **Enhanced Image Viewer**
The new image viewer addresses the original zooming and display issues:

#### Fixed Issues:
- ✅ **Proper Zoom In/Out**: Zoom levels now support 10% to 2000% with smooth scaling
- ✅ **Mouse-Wheel Zooming**: Intuitive zooming with mouse wheel that zooms to cursor position
- ✅ **Smooth Panning**: Click and drag to pan around the image seamlessly
- ✅ **Fit to Window**: Auto-fit functionality that properly sizes the image to the container
- ✅ **Zoom Indicator**: Real-time display of current zoom percentage
- ✅ **Control Buttons**: Intuitive +/- buttons, reset, and fit-to-window controls

#### Features:
- **Viewport-Aware Scaling**: Image automatically scales to fit the viewer container on initial load
- **Smooth Transitions**: CSS transitions for a polished user experience
- **Transform-Origin Optimization**: Proper transform origin for accurate zoom calculations
- **Responsive Container**: Full-height viewer that adapts to window resizing

### 3. **Refined User Interface**
- **Modern Navbar**: Clean header with upload button and loading state
- **Responsive Layout**: Flex-based layout that works seamlessly
- **Professional Styling**: Gradient backgrounds, smooth shadows, and modern color scheme
- **Loading Indicators**: Spinners during API detection and upload processes
- **Empty States**: Helpful messaging when no image or detections are available

### 4. **Enhanced Sidebar**
- **Component Filtering**: Filter by Equipment, Valve, or Instrument types
- **Search Functionality**: Real-time search across tags and categories
- **Detection Grouping**: Organized display of detected components by type
- **Confidence Indicators**: Color-coded confidence levels (green/amber/red)
- **Click-to-Select**: Select components to highlight them in the viewer
- **Scrollable List**: Handles large numbers of detections smoothly

### 5. **Interactive Bounding Boxes**
- **Visual Feedback**: Hover effects and selection states for bounding boxes
- **Tooltips**: Display tag, category, and confidence on hover
- **Corner Indicators**: Blue corner markers for selected components
- **Color Coding**: Different colors for different component types
- **Smooth Transitions**: CSS transitions for smooth state changes

## Technical Architecture

### File Structure
```
apps/web/
├── app/
│   ├── layout.tsx           # Root layout with metadata
│   ├── page.tsx             # Main page with all components
│   └── globals.css          # Global Tailwind CSS
├── public/
│   └── test-pid.png         # Sample P&ID image
├── package.json             # Dependencies
├── tsconfig.json            # TypeScript configuration
├── tailwind.config.ts       # Tailwind CSS configuration
└── next.config.js           # Next.js configuration
```

### Single-File Component Architecture
- All logic consolidated into `app/page.tsx` for simplicity
- No external component dependencies
- Optimized for production build (uses Next.js static generation)

### State Management
- React hooks (`useState`, `useEffect`, `useRef`)
- Efficient state updates for zoom, pan, and filter operations
- Memoized calculations where needed

## Image Viewing Capabilities

### Zoom Control
- **Range**: 10% to 2000% zoom
- **Wheel Zoom**: Scroll wheel zooms in/out by 15% increments
- **Button Zoom**: +/- buttons adjust by 30% each
- **Reset**: Returns to optimal fit-to-window zoom level

### Panning
- **Click and Drag**: Left-click and drag to pan smoothly
- **Smooth Transitions**: CSS transitions for physics-like panning
- **Momentum**: Smooth deceleration effect after dragging stops

### Display Modes
- **Fit to Window**: Auto-sizes image to container (95% with padding)
- **Zoom Levels**: Incremental zoom controls for precise viewing
- **Indicator**: Real-time zoom percentage display

## Technology Stack

- **Framework**: Next.js 16 (App Router, Turbopack)
- **React**: React 19 with React DOM
- **Styling**: Tailwind CSS v3
- **Language**: TypeScript 5
- **Build Tool**: Turbopack (production build)
- **Runtime**: Node.js with Next.js Server

## Running the Application

### Development
```bash
cd apps/web
pnpm install
pnpm dev
# Open http://localhost:3000
```

### Production
```bash
cd apps/web
pnpm install
pnpm build
pnpm start
# Open http://localhost:3000
```

## Usage

1. **Upload an Image**: Click the "Upload Diagram" button to select a P&ID image
2. **View Image**: Image loads and auto-fits to the viewer window
3. **Zoom**: Use mouse wheel or +/- buttons to zoom in/out
4. **Pan**: Click and drag to move around the image
5. **Reset View**: Click the reset button (↻) to return to fit-to-window
6. **Filter Components**: Use tabs and search to filter detected components
7. **Select Components**: Click bounding boxes or sidebar items to highlight components

## Performance Optimizations

- **Production Build**: Uses Next.js static generation for optimal performance
- **CSS Transitions**: Hardware-accelerated transforms
- **Efficient Re-renders**: Minimal state updates only when necessary
- **Lazy Loading**: Images load on demand
- **Responsive Images**: Proper image scaling for different screen sizes

## Browser Compatibility

- Chrome/Chromium 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Known Limitations

- File upload requires backend API at `http://127.0.0.1:8000/api/detect`
- Detection results depend on backend service availability
- Maximum image size depends on browser memory

## Future Enhancements

- Image annotation tools
- Measurement capabilities
- Multi-image comparison
- Export/download functionality
- Touch gesture support for mobile
- Dark mode toggle
- Keyboard shortcuts for navigation

## Troubleshooting

### Image not displaying
- Verify the image file format is supported (PNG, JPG, etc.)
- Check browser console for CORS errors
- Ensure sufficient browser memory

### Zoom not working
- Clear browser cache
- Try a different browser
- Check if scrolling is disabled on the viewer container

### Panning not smooth
- Reduce browser tab count to free up memory
- Close other browser extensions
- Try production build instead of dev mode

## Credits

Built with Next.js, React, Tailwind CSS, and TypeScript for optimal modern web development practices.
