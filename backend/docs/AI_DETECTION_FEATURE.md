# AI Image Detection Feature

## Overview
TraceFound now includes **AI-generated image detection** to ensure only genuine photos are uploaded for lost and found items.

## How It Works

The system automatically scans all uploaded images and rejects AI-generated images using multiple detection methods:

### Detection Methods

#### 1. **Metadata Analysis**
- Scans EXIF data for AI generation markers
- Detects these AI tools:
  - Midjourney
  - DALL-E / DALL-E 2 / DALL-E 3
  - Stable Diffusion
  - Adobe Firefly
  - Bing Image Creator
  - StyleGAN
  - DeepDream
  - And other AI generation tools

#### 2. **Software Signature Detection**
- Checks for AI generation software identifiers
- Looks for keywords like:
  - "AI Generated"
  - "Synthetic"
  - "Neural Network"
  - "GAN"
  - "Diffusion Model"

#### 3. **Dimensional Analysis**
- AI images often have perfect, square dimensions
- Common AI resolutions detected:
  - 512×512
  - 768×768
  - 1024×1024
  - 1536×1536
  - 2048×2048
  - And other typical AI generation sizes

#### 4. **Camera Metadata Verification**
- Real photos usually have camera information (Make, Model, DateTime)
- Images with AI-typical dimensions + no camera data are flagged as suspicious

## User Experience

When a user tries to upload an AI-generated image:

1. **Upload Attempt**: User selects an AI-generated image
2. **Automatic Scan**: System analyzes the image
3. **Rejection**: If AI is detected, upload is rejected
4. **Error Message**: User sees: `"AI-generated image detected and rejected. [Reason]"`

## Benefits

✅ **Ensures Authenticity**: Only real photos of lost/found items
✅ **Prevents Fraud**: Reduces fake item reports
✅ **Trust Building**: Users can trust the platform
✅ **Quality Control**: Maintains high-quality, genuine listings

## Testing

Test images are provided in the `test_images/` folder:

- `normal_photo.png` - Real photo (will be accepted)
- `ai_midjourney.png` - Midjourney image (will be rejected)
- `ai_dalle.png` - DALL-E image (will be rejected)
- `ai_stablediffusion.png` - Stable Diffusion image (will be rejected)

### How to Test:

1. Start the server: `python app.py`
2. Navigate to "Report Lost Item" or "Report Found Item"
3. Try uploading test images from `test_images/` folder
4. Observe the behavior:
   - Normal images: ✅ Accepted
   - AI images: ❌ Rejected with error message

## Technical Details

### Files Modified:
- `app.py` - Added `_detect_ai_generated_image()` function
- `app.py` - Updated `_save_upload_file()` to check for AI
- `requirements.txt` - Added Pillow library

### Dependencies:
```
Pillow==12.1.1  # For image analysis
```

### Error Messages:
The system provides specific error messages explaining why an image was rejected:
- "AI generation marker detected in metadata: [tool name]"
- "AI generation indicator found in image info: [marker]"
- "Suspicious AI-typical dimensions ([size]) without camera metadata"

## Configuration

The AI detection is **always enabled** by default. No configuration needed.

To temporarily disable (not recommended):
- Comment out the AI detection check in `_save_upload_file()` function

## False Positives

The system is designed to minimize false positives:
- Only flags images with clear AI markers
- Requires multiple suspicious factors for dimensional checks
- Allows borderline cases to pass through

If a legitimate photo is rejected, users should:
1. Try a different photo from a real camera
2. Ensure photo has camera EXIF data
3. Avoid perfectly square dimensions if possible

## Future Improvements

Possible enhancements:
- Machine learning model for deeper analysis
- Pattern recognition for AI artifacts
- Watermark detection
- Blockchain verification
- Advanced forensic analysis

---

**Note**: This feature helps maintain platform integrity by ensuring all item photos are genuine captures of real items, not AI-generated fakes.
