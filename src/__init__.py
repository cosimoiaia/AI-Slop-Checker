"""
Slop-the-slop - Detect AI-generated code in GitHub repositories and Reddit posts

This tool analyzes GitHub repositories and Reddit posts to determine if the content 
is AI-generated, provides probability scores, and gives harsh reviews based on high standards.
"""

from .config import Config
from .github_cloner import GitHubCloner
from .code_analyzer import CodeAnalyzer
from .llm_client import LLMAPIClient
from .detector import AIDetector
from .reviewer import HarshReviewer
from .reddit_client import RedditClient
from .reddit_analyzer import RedditAnalyzer

__version__ = "0.1.0"