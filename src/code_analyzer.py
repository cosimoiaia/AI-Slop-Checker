import os
from typing import List, Dict, Tuple
import logging

class CodeAnalyzer:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
    def analyze_repository(self, repo_path: str) -> Dict[str, any]:
        """
        Analyze a repository and extract code files for AI detection.
        
        Args:
            repo_path: Path to the local repository
            
        Returns:
            Dictionary containing:
            - 'files': List of code files with their content
            - 'stats': Statistics about the repository
            - 'ollama_detected': Boolean indicating if Ollama is used
        """
        if not os.path.exists(repo_path):
            raise ValueError(f"Repository path does not exist: {repo_path}")
            
        files_data = []
        stats = {
            'total_files': 0,
            'code_files': 0, 
            'skipped_files': 0,
            'total_lines': 0,
            'ollama_detected': False
        }
        
        # Walk through the repository
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                stats['total_files'] += 1
                file_path = os.path.join(root, file)
                
                # Skip non-code files
                if not self._is_code_file(file):
                    continue
                    
                # Check file size
                file_size_kb = os.path.getsize(file_path) / 1024
                if file_size_kb > self.config.max_file_size_kb:
                    stats['skipped_files'] += 1
                    self.logger.debug(f"Skipped large file: {file_path} ({file_size_kb:.1f}KB)")
                    continue
                    
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        
                    # Check for Ollama usage
                    if not stats['ollama_detected'] and self._contains_ollama(content):
                        stats['ollama_detected'] = True
                        
                    files_data.append({
                        'path': file_path,
                        'relative_path': os.path.relpath(file_path, repo_path),
                        'content': content,
                        'lines': content.count('\n'),
                        'size_kb': file_size_kb
                    })
                    
                    stats['code_files'] += 1
                    stats['total_lines'] += files_data[-1]['lines']
                    
                except (UnicodeDecodeError, PermissionError) as e:
                    self.logger.debug(f"Skipped file due to error: {file_path} - {str(e)}")
                    stats['skipped_files'] += 1
        
        return {
            'files': files_data,
            'stats': stats
        }
    
    def _is_code_file(self, filename: str) -> bool:
        """Check if a file has a code extension"""
        _, ext = os.path.splitext(filename)
        return ext.lower() in self.config.code_extensions
        
    def _contains_ollama(self, content: str) -> bool:
        """Check if content contains Ollama-related code"""
        ollama_indicators = [
            'ollama',
            'from ollama',
            'import ollama',
            'ollama.',
            'Ollama(',
            'ollama:',
            'ollama_model',
            'ollama_api'
        ]
        
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in ollama_indicators)