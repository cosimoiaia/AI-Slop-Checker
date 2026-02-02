import os
from dotenv import load_dotenv
from typing import Optional

class Config:
    def __init__(self):
        load_dotenv()
        
        # API Configuration
        self.llm_api_base_url = os.getenv('LLM_API_BASE_URL', 'http://localhost:8000/v1')
        self.llm_api_key = os.getenv('LLM_API_KEY', '')
        self.llm_model = os.getenv('LLM_MODEL', 'devstral-small')
        
        # Detection thresholds
        self.ai_detection_threshold = float(os.getenv('AI_DETECTION_THRESHOLD', '0.7'))
        self.ollama_penalty = float(os.getenv('OLLAMA_PENALTY', '-0.5'))
        
        # File analysis settings
        self.max_file_size_kb = int(os.getenv('MAX_FILE_SIZE_KB', '100'))  # Skip files larger than 100KB
        self.code_extensions = [
            '.py', '.js', '.ts', '.java', '.cpp', '.c', '.cs', '.go', 
            '.rb', '.php', '.swift', '.kt', '.rs', '.sh', '.pl', '.rpm', '.lua'
        ]
        
        # Review standards
        self.high_standards = True
        self.ollama_automatic_failure = True
        
        # Reddit analysis configuration
        self.reddit_post_limit = int(os.getenv('REDDIT_POST_LIMIT', '50'))
        self.reddit_time_filter = os.getenv('REDDIT_TIME_FILTER', 'week')
        self.reddit_rate_limit_delay = float(os.getenv('REDDIT_RATE_LIMIT_DELAY', '2'))
        self.usefulness_threshold = float(os.getenv('USEFULNESS_THRESHOLD', '0.5'))
        self.reddit_recent_hours = int(os.getenv('REDDIT_RECENT_HOURS', '48'))  # Filter to posts from last N hours
        
        # Logging configuration
        self.enable_logging = os.getenv('ENABLE_LOGGING', 'true').lower() == 'true'
        self.log_dir = os.getenv('LOG_DIR', 'logs')
        self.reddit_log_file = os.getenv('REDDIT_LOG_FILE', 'reddit_posts_with_repos.log')
        self.llm_log_file = os.getenv('LLM_LOG_FILE', 'llm_api_calls.log')
        
        # Create log directory if it doesn't exist
        if self.enable_logging:
            os.makedirs(self.log_dir, exist_ok=True)