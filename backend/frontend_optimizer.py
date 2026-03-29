"""
Frontend Optimization & Bundling Configuration
Includes minification, bundling, and asset optimization
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class FrontendOptimizationConfig:
    """Frontend optimization configuration"""
    
    # JavaScript files to minify (development assets)
    JS_FILES = [
        'static/js/main.js',
        'static/js/auth.js',
        'static/js/items.js',
        'static/js/messaging.js',
        'static/js/utils.js',
    ]
    
    # CSS files to minify
    CSS_FILES = [
        'static/css/style.css',
        'static/css/responsive.css',
        'static/css/animations.css',
    ]
    
    # Minimum file size to attempt minification (bytes)
    MIN_SIZE_THRESHOLD = 1024  # 1KB
    
    # Output directory for minified files
    DIST_DIR = 'static/dist'
    MINIFIED_JS_DIR = 'static/dist/js'
    MINIFIED_CSS_DIR = 'static/dist/css'


class JavaScriptMinifier:
    """JavaScript minification utility"""
    
    @staticmethod
    def minify_js(input_file: str, output_file: Optional[str] = None) -> Dict[str, any]:
        """Minify JavaScript file"""
        if output_file is None:
            base_name = Path(input_file).stem
            output_file = f"{FrontendOptimizationConfig.MINIFIED_JS_DIR}/{base_name}.min.js"
        
        try:
            # Try using external tool first
            result = JavaScriptMinifier._minify_external(input_file, output_file)
            if result['success']:
                return result
        except Exception as e:
            logger.debug(f"External minifier not available: {e}")
        
        # Fallback to basic minification
        return JavaScriptMinifier._minify_basic(input_file, output_file)
    
    @staticmethod
    def _minify_external(input_file: str, output_file: str) -> Dict[str, any]:
        """Use external minifier (terser/uglify-js)"""
        import subprocess
        
        try:
            result = subprocess.run(
                ['npx', 'terser', input_file, '-o', output_file, '-c', '-m'],
                capture_output=True,
                timeout=10
            )
            
            if result.returncode == 0:
                original_size = os.path.getsize(input_file)
                minified_size = os.path.getsize(output_file)
                compression = (1 - minified_size / original_size) * 100
                
                logger.info(f"✅ Minified JS: {Path(input_file).name} ({compression:.1f}% reduction)")
                
                return {
                    'success': True,
                    'input': input_file,
                    'output': output_file,
                    'original_size': original_size,
                    'minified_size': minified_size,
                    'compression_percent': compression
                }
        except Exception as e:
            logger.debug(f"External minification failed: {e}")
            raise
    
    @staticmethod
    def _minify_basic(input_file: str, output_file: str) -> Dict[str, any]:
        """Basic JavaScript minification"""
        try:
            with open(input_file, 'r') as f:
                code = f.read()
            
            # Basic minification
            minified = JavaScriptMinifier._basic_minify(code)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # Write minified code
            with open(output_file, 'w') as f:
                f.write(minified)
            
            original_size = len(code)
            minified_size = len(minified)
            compression = (1 - minified_size / original_size) * 100
            
            logger.info(f"✅ Basic minified JS: {Path(input_file).name} ({compression:.1f}% reduction)")
            
            return {
                'success': True,
                'input': input_file,
                'output': output_file,
                'original_size': original_size,
                'minified_size': minified_size,
                'compression_percent': compression,
                'method': 'basic'
            }
        except Exception as e:
            logger.error(f"Basic minification failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _basic_minify(code: str) -> str:
        """Perform basic minification"""
        import re
        
        # Remove comments
        code = re.sub(r'//.*?$', '', code, flags=re.MULTILINE)
        code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        
        # Remove unnecessary whitespace
        code = re.sub(r'\s+', ' ', code)
        code = re.sub(r'\s*([{}();,:])\s*', r'\1', code)
        
        return code.strip()


class CSSMinifier:
    """CSS minification utility"""
    
    @staticmethod
    def minify_css(input_file: str, output_file: Optional[str] = None) -> Dict[str, any]:
        """Minify CSS file"""
        if output_file is None:
            base_name = Path(input_file).stem
            output_file = f"{FrontendOptimizationConfig.MINIFIED_CSS_DIR}/{base_name}.min.css"
        
        try:
            # Try using external tool first
            result = CSSMinifier._minify_external(input_file, output_file)
            if result['success']:
                return result
        except Exception as e:
            logger.debug(f"External CSS minifier not available: {e}")
        
        # Fallback to basic minification
        return CSSMinifier._minify_basic(input_file, output_file)
    
    @staticmethod
    def _minify_external(input_file: str, output_file: str) -> Dict[str, any]:
        """Use external CSS minifier (csso-cli/cleancss)"""
        import subprocess
        
        try:
            result = subprocess.run(
                ['npx', 'cleancss', input_file, '-o', output_file],
                capture_output=True,
                timeout=10
            )
            
            if result.returncode == 0:
                original_size = os.path.getsize(input_file)
                minified_size = os.path.getsize(output_file)
                compression = (1 - minified_size / original_size) * 100
                
                logger.info(f"✅ Minified CSS: {Path(input_file).name} ({compression:.1f}% reduction)")
                
                return {
                    'success': True,
                    'input': input_file,
                    'output': output_file,
                    'original_size': original_size,
                    'minified_size': minified_size,
                    'compression_percent': compression
                }
        except Exception as e:
            logger.debug(f"External CSS minification failed: {e}")
            raise
    
    @staticmethod
    def _minify_basic(input_file: str, output_file: str) -> Dict[str, any]:
        """Basic CSS minification"""
        try:
            with open(input_file, 'r') as f:
                code = f.read()
            
            # Basic minification
            minified = CSSMinifier._basic_minify(code)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # Write minified code
            with open(output_file, 'w') as f:
                f.write(minified)
            
            original_size = len(code)
            minified_size = len(minified)
            compression = (1 - minified_size / original_size) * 100
            
            logger.info(f"✅ Basic minified CSS: {Path(input_file).name} ({compression:.1f}% reduction)")
            
            return {
                'success': True,
                'input': input_file,
                'output': output_file,
                'original_size': original_size,
                'minified_size': minified_size,
                'compression_percent': compression,
                'method': 'basic'
            }
        except Exception as e:
            logger.error(f"Basic CSS minification failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _basic_minify(code: str) -> str:
        """Perform basic CSS minification"""
        import re
        
        # Remove comments
        code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        
        # Remove unnecessary whitespace
        code = re.sub(r'\s+', ' ', code)
        code = re.sub(r'\s*([{}:;,>+~])\s*', r'\1', code)
        
        # Remove trailing semicolon in blocks
        code = re.sub(r';}', '}', code)
        
        return code.strip()


class AssetBundler:
    """Bundle and optimize frontend assets"""
    
    @staticmethod
    def bundle_js_files(files: List[str], output_file: str) -> Dict[str, any]:
        """Bundle multiple JS files into one"""
        try:
            combined_code = ""
            original_size = 0
            
            for file_path in files:
                if os.path.exists(file_path):
                    with open(file_path, 'r') as f:
                        code = f.read()
                        combined_code += f"\n// {file_path}\n{code}\n"
                        original_size += len(code)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # Write bundled file
            with open(output_file, 'w') as f:
                f.write(combined_code)
            
            bundled_size = len(combined_code)
            
            logger.info(f"✅ Bundled {len(files)} JS files into {output_file}")
            
            return {
                'success': True,
                'files': len(files),
                'output': output_file,
                'original_size': original_size,
                'bundled_size': bundled_size
            }
        except Exception as e:
            logger.error(f"JS bundling failed: {e}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def bundle_css_files(files: List[str], output_file: str) -> Dict[str, any]:
        """Bundle multiple CSS files into one"""
        try:
            combined_code = ""
            original_size = 0
            
            for file_path in files:
                if os.path.exists(file_path):
                    with open(file_path, 'r') as f:
                        code = f.read()
                        combined_code += f"\n/* {file_path} */\n{code}\n"
                        original_size += len(code)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            # Write bundled file
            with open(output_file, 'w') as f:
                f.write(combined_code)
            
            bundled_size = len(combined_code)
            
            logger.info(f"✅ Bundled {len(files)} CSS files into {output_file}")
            
            return {
                'success': True,
                'files': len(files),
                'output': output_file,
                'original_size': original_size,
                'bundled_size': bundled_size
            }
        except Exception as e:
            logger.error(f"CSS bundling failed: {e}")
            return {'success': False, 'error': str(e)}


class FrontendOptimizer:
    """Main frontend optimizer"""
    
    @staticmethod
    def optimize_all() -> Dict[str, any]:
        """Optimize all frontend assets"""
        results = {
            'js_minified': [],
            'css_minified': [],
            'js_bundled': False,
            'css_bundled': False,
            'errors': []
        }
        
        try:
            # Minify JS files
            for js_file in FrontendOptimizationConfig.JS_FILES:
                if os.path.exists(js_file):
                    result = JavaScriptMinifier.minify_js(js_file)
                    if result.get('success'):
                        results['js_minified'].append(result)
                    else:
                        results['errors'].append(f"JS minification failed: {js_file}")
            
            # Minify CSS files
            for css_file in FrontendOptimizationConfig.CSS_FILES:
                if os.path.exists(css_file):
                    result = CSSMinifier.minify_css(css_file)
                    if result.get('success'):
                        results['css_minified'].append(result)
                    else:
                        results['errors'].append(f"CSS minification failed: {css_file}")
            
            # Bundle files
            bundle_js = os.path.join(
                FrontendOptimizationConfig.MINIFIED_JS_DIR,
                'bundle.min.js'
            )
            bundle_result = AssetBundler.bundle_js_files(
                FrontendOptimizationConfig.JS_FILES,
                bundle_js
            )
            results['js_bundled'] = bundle_result.get('success', False)
            
            bundle_css = os.path.join(
                FrontendOptimizationConfig.MINIFIED_CSS_DIR,
                'bundle.min.css'
            )
            bundle_result = AssetBundler.bundle_css_files(
                FrontendOptimizationConfig.CSS_FILES,
                bundle_css
            )
            results['css_bundled'] = bundle_result.get('success', False)
            
            logger.info("✅ Frontend optimization completed")
            
        except Exception as e:
            logger.error(f"Frontend optimization failed: {e}")
            results['errors'].append(str(e))
        
        return results
