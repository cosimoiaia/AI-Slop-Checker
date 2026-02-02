import logging
import requests
from typing import Dict, Any, List
from tqdm import tqdm
import statistics

class AIDetector:
    def __init__(self, config, llm_client, reviewer):
        self.config = config
        self.llm_client = llm_client
        self.reviewer = reviewer
        self.logger = logging.getLogger(__name__)
        
    def detect_ai_in_repository(self, repo_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main detection method that analyzes a repository for AI-generated code.
        
        Args:
            repo_analysis: Dictionary from CodeAnalyzer containing files and stats
            
        Returns:
            Comprehensive analysis report with:
            - Overall AI probability and percentage
            - File-level analysis details
            - Harsh review
            - Statistics and metadata
        """
        files = repo_analysis['files']
        stats = repo_analysis['stats']
        
        if not files:
            return self._handle_empty_repository(stats)
        
        self.logger.info(f"Analyzing {len(files)} files for AI-generated content...")
        
        # Analyze each file
        file_analyses = []
        ai_probabilities = []
        
        for file_data in tqdm(files, desc="Analyzing files"):
            file_result = self._analyze_single_file(file_data)
            file_analyses.append(file_result)
            
            if file_result['ai_probability'] is not None:
                ai_probabilities.append(file_result['ai_probability'])
        
        # Calculate overall statistics
        overall_probability = self._calculate_overall_probability(ai_probabilities)
        ai_percentage = self._calculate_ai_percentage(file_analyses)
        
        # Generate harsh review
        review_data = {
            'ai_probability': overall_probability,
            'ai_percentage': ai_percentage,
            'ollama_detected': stats['ollama_detected'],
            'files_analyzed': len(files),
            'total_lines': stats['total_lines'],
            'detection_details': file_analyses
        }
        
        harsh_review = self.reviewer.generate_review(review_data)
        
        return {
            'repository': {
                'files_analyzed': len(files),
                'total_lines': stats['total_lines'],
                'ollama_detected': stats['ollama_detected']
            },
            'ai_detection': {
                'overall_probability': overall_probability,
                'ai_percentage': ai_percentage,
                'threshold': self.config.ai_detection_threshold,
                'is_ai_generated': overall_probability >= self.config.ai_detection_threshold
            },
            'file_analyses': file_analyses,
            'harsh_review': harsh_review,
            'metadata': {
                'analysis_timestamp': self._get_current_timestamp(),
                'config': {
                    'model': self.config.llm_model,
                    'threshold': self.config.ai_detection_threshold
                }
            }
        }
    
    def _analyze_single_file(self, file_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a single file for AI-generated content"""
        try:
            # Determine language from file extension
            language = self._get_language_from_extension(file_data['relative_path'])
            
            file_info = {
                'relative_path': file_data['relative_path'],
                'language': language,
                'lines': file_data['lines'],
                'size_kb': file_data['size_kb']
            }
            
            # Use LLM to detect AI generation
            detection_result = self.llm_client.detect_ai_generated(
                file_data['content'], 
                file_info
            )
            
            return {
                'file_path': file_data['relative_path'],
                'language': language,
                'lines': file_data['lines'],
                'size_kb': file_data['size_kb'],
                'is_ai_generated': detection_result['is_ai_generated'],
                'ai_probability': detection_result['probability'],
                'confidence': detection_result['confidence'],
                'reasoning': detection_result['reasoning'],
                'ai_patterns': detection_result['ai_patterns'],
                'human_patterns': detection_result['human_patterns'],
                'error': detection_result.get('error')
            }
            
        except requests.exceptions.RequestException:
            # Re-raise connection errors to allow fail-fast
            raise
        except Exception as e:
            self.logger.error(f"Failed to analyze file {file_data['relative_path']}: {str(e)}")
            return {
                'file_path': file_data['relative_path'],
                'language': self._get_language_from_extension(file_data['relative_path']),
                'lines': file_data['lines'],
                'size_kb': file_data['size_kb'],
                'is_ai_generated': None,
                'ai_probability': None,
                'confidence': 0.0,
                'reasoning': f"Analysis failed: {str(e)}",
                'ai_patterns': [],
                'human_patterns': [],
                'error': str(e)
            }
    
    def _calculate_overall_probability(self, probabilities: List[float]) -> float:
        """Calculate the overall AI probability for the repository"""
        if not probabilities:
            return 0.0
            
        # Use mean probability, but apply Ollama penalty if detected
        overall_prob = statistics.mean(probabilities)
        
        # This would be adjusted in the main function based on ollama_detected
        return overall_prob
    
    def _calculate_ai_percentage(self, file_analyses: List[Dict[str, Any]]) -> float:
        """Calculate the percentage of code that is AI-generated"""
        if not file_analyses:
            return 0.0
            
        ai_files = sum(1 for analysis in file_analyses 
                      if analysis['is_ai_generated'] is True)
        
        return (ai_files / len(file_analyses)) * 100
    
    def _handle_empty_repository(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """Handle case where no code files were found"""
        review_data = {
            'ai_probability': 0.0,
            'ai_percentage': 0.0,
            'ollama_detected': stats['ollama_detected'],
            'files_analyzed': 0,
            'total_lines': 0,
            'detection_details': []
        }
        
        harsh_review = self.reviewer.generate_review(review_data)
        
        return {
            'repository': {
                'files_analyzed': 0,
                'total_lines': 0,
                'ollama_detected': stats['ollama_detected']
            },
            'ai_detection': {
                'overall_probability': 0.0,
                'ai_percentage': 0.0,
                'threshold': self.config.ai_detection_threshold,
                'is_ai_generated': False
            },
            'file_analyses': [],
            'harsh_review': harsh_review,
            'metadata': {
                'analysis_timestamp': self._get_current_timestamp(),
                'config': {
                    'model': self.config.llm_model,
                    'threshold': self.config.ai_detection_threshold
                }
            }
        }
    
    def _get_language_from_extension(self, file_path: str) -> str:
        """Get programming language from file extension"""
        ext = file_path.split('.')[-1].lower()
        
        language_map = {
            'py': 'Python',
            'js': 'JavaScript',
            'ts': 'TypeScript',
            'java': 'Java',
            'cpp': 'C++',
            'c': 'C',
            'cs': 'C#',
            'go': 'Go',
            'rb': 'Ruby',
            'php': 'PHP',
            'swift': 'Swift',
            'kt': 'Kotlin',
            'rs': 'Rust',
            'sh': 'Shell',
            'pl': 'Perl',
            'rpm': 'RPM Spec',
            'lua': 'Lua'
        }
        
        return language_map.get(ext, 'Unknown')
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp as ISO format string"""
        from datetime import datetime
        return datetime.now().isoformat()