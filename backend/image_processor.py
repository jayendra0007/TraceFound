"""
Image Optimization Pipeline
Processes and optimizes images without altering stored originals
"""

import logging
import os
from pathlib import Path
from typing import Optional, Dict, Tuple
import io

logger = logging.getLogger(__name__)

# Image optimization settings
THUMBNAIL_SIZE = (200, 200)
MEDIUM_SIZE = (500, 500)
OPTIMIZED_QUALITY = 85
COMPRESS_QUALITY = 75
MAX_FILE_SIZE_MB = 10
ALLOWED_FORMATS = {'jpg', 'jpeg', 'png', 'webp', 'gif'}


class ImageProcessor:
    """Image optimization and processing"""
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """Get file extension"""
        return Path(filename).suffix.lstrip('.').lower()
    
    @staticmethod
    def validate_image(file_path: str) -> Tuple[bool, str]:
        """Validate image file"""
        if not os.path.exists(file_path):
            return False, "File not found"
        
        # Check file size
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if file_size_mb > MAX_FILE_SIZE_MB:
            return False, f"File too large ({file_size_mb:.1f}MB > {MAX_FILE_SIZE_MB}MB)"
        
        # Check extension
        ext = ImageProcessor.get_file_extension(file_path)
        if ext not in ALLOWED_FORMATS:
            return False, f"Invalid format: {ext}"
        
        return True, "Valid"
    
    @staticmethod
    def process_image(source_path: str, output_dir: Optional[str] = None) -> Dict[str, str]:
        """Process image and generate optimized versions
        
        Without modifying the original stored file
        """
        try:
            from PIL import Image
        except ImportError:
            logger.warning("PIL not available. Returning original path.")
            return {'thumbnail': source_path, 'medium': source_path, 'optimized': source_path}
        
        if output_dir is None:
            output_dir = os.path.dirname(source_path)
        
        # Validate source
        is_valid, message = ImageProcessor.validate_image(source_path)
        if not is_valid:
            logger.warning(f"Image validation failed: {message}")
            return {'error': message}
        
        try:
            # Open original image
            img = Image.open(source_path)
            base_name = Path(source_path).stem
            ext = ImageProcessor.get_file_extension(source_path)
            
            results = {}
            
            # Generate thumbnail
            try:
                thumb_path = os.path.join(output_dir, f"{base_name}_thumb.{ext}")
                thumb_img = img.copy()
                thumb_img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
                thumb_img.save(thumb_path, quality=COMPRESS_QUALITY, optimize=True)
                results['thumbnail'] = thumb_path
                logger.debug(f"Thumbnail created: {thumb_path}")
            except Exception as e:
                logger.warning(f"Thumbnail generation failed: {e}")
                results['thumbnail'] = source_path
            
            # Generate medium size
            try:
                medium_path = os.path.join(output_dir, f"{base_name}_medium.{ext}")
                medium_img = img.copy()
                medium_img.thumbnail(MEDIUM_SIZE, Image.Resampling.LANCZOS)
                medium_img.save(medium_path, quality=OPTIMIZED_QUALITY, optimize=True)
                results['medium'] = medium_path
                logger.debug(f"Medium image created: {medium_path}")
            except Exception as e:
                logger.warning(f"Medium image generation failed: {e}")
                results['medium'] = source_path
            
            # Generate optimized version
            try:
                opt_path = os.path.join(output_dir, f"{base_name}_opt.{ext}")
                opt_img = img.copy()
                opt_img.save(opt_path, quality=OPTIMIZED_QUALITY, optimize=True)
                results['optimized'] = opt_path
                logger.debug(f"Optimized image created: {opt_path}")
            except Exception as e:
                logger.warning(f"Optimization failed: {e}")
                results['optimized'] = source_path
            
            logger.info(f"Image processed successfully: {source_path}")
            return results
        
        except Exception as e:
            logger.error(f"Image processing error: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def get_image_dimensions(file_path: str) -> Optional[Tuple[int, int]]:
        """Get image dimensions"""
        try:
            from PIL import Image
            img = Image.open(file_path)
            return img.size
        except Exception as e:
            logger.warning(f"Could not get image dimensions: {e}")
            return None
    
    @staticmethod
    def get_image_info(file_path: str) -> Dict[str, any]:
        """Get complete image information"""
        try:
            from PIL import Image
            img = Image.open(file_path)
            
            file_size_kb = os.path.getsize(file_path) / 1024
            
            return {
                'width': img.width,
                'height': img.height,
                'format': img.format,
                'mode': img.mode,
                'file_size_kb': file_size_kb,
                'has_transparency': img.mode in ('RGBA', 'LA', 'PA')
            }
        except Exception as e:
            logger.warning(f"Could not get image info: {e}")
            return {}


class ImageOptimizationStats:
    """Track image optimization statistics"""
    
    def __init__(self):
        self.stats = {
            'total_processed': 0,
            'total_original_size_kb': 0,
            'total_optimized_size_kb': 0,
            'errors': 0
        }
    
    def add_optimization(self, original_size_kb: float, optimized_size_kb: float):
        """Add optimization statistics"""
        self.stats['total_processed'] += 1
        self.stats['total_original_size_kb'] += original_size_kb
        self.stats['total_optimized_size_kb'] += optimized_size_kb
    
    def add_error(self):
        """Add error count"""
        self.stats['errors'] += 1
    
    def get_compression_ratio(self) -> float:
        """Get overall compression ratio"""
        if self.stats['total_original_size_kb'] == 0:
            return 0.0
        
        return (1 - self.stats['total_optimized_size_kb'] / self.stats['total_original_size_kb']) * 100
    
    def get_stats(self) -> Dict:
        """Get statistics summary"""
        return {
            **self.stats,
            'compression_ratio_percent': self.get_compression_ratio(),
            'space_saved_kb': self.stats['total_original_size_kb'] - self.stats['total_optimized_size_kb']
        }


class ImageCDNHelper:
    """Helper for CDN integration"""
    
    @staticmethod
    def get_cdn_url(file_path: str, cdn_base_url: str, variant: str = 'optimized') -> str:
        """Get CDN URL for image variant
        
        Variants: 'original', 'thumbnail', 'medium', 'optimized'
        """
        file_name = Path(file_path).name
        base_name = Path(file_path).stem
        ext = ImageProcessor.get_file_extension(file_path)
        
        if variant == 'original':
            return f"{cdn_base_url}/images/{file_name}"
        elif variant == 'thumbnail':
            return f"{cdn_base_url}/images/{base_name}_thumb.{ext}"
        elif variant == 'medium':
            return f"{cdn_base_url}/images/{base_name}_medium.{ext}"
        elif variant == 'optimized':
            return f"{cdn_base_url}/images/{base_name}_opt.{ext}"
        else:
            return f"{cdn_base_url}/images/{file_name}"
    
    @staticmethod
    def generate_responsive_images(file_path: str, cdn_base_url: str) -> str:
        """Generate HTML for responsive images"""
        base_name = Path(file_path).stem
        ext = ImageProcessor.get_file_extension(file_path)
        
        html = f"""
        <picture>
            <source srcset="{ImageCDNHelper.get_cdn_url(file_path, cdn_base_url, 'medium')}" media="(min-width: 768px)">
            <img src="{ImageCDNHelper.get_cdn_url(file_path, cdn_base_url, 'thumbnail')}" 
                 alt="Item image" 
                 loading="lazy">
        </picture>
        """
        
        return html.strip()


# Global optimization stats
optimization_stats = ImageOptimizationStats()
