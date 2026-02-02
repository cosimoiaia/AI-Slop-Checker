#!/usr/bin/env python3
"""
Flask server for AI Slop Checker web interface.
Provides REST API endpoints for analyzing Reddit posts and GitHub repositories.
"""

import os
import sys
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import threading
import traceback

# Add parent directory to path to import src modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Config
from src.reddit_analyzer import RedditAnalyzer
from src.reddit_client import RedditClient
from src.llm_client import LLMAPIClient
from src.code_analyzer import CodeAnalyzer
from src.detector import AIDetector
from src.reviewer import HarshReviewer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, static_folder='.')
CORS(app)

# Global configuration and analyzer instances
config = None
reddit_analyzer = None

# Thread-safe lock for analysis operations
analysis_lock = threading.Lock()


def initialize_analyzer():
    """Initialize the analyzer with configuration."""
    global config, reddit_analyzer
    
    try:
        config = Config()
        
        # Initialize components
        reddit_client = RedditClient(config)
        llm_client = LLMAPIClient(config)
        code_analyzer = CodeAnalyzer(config)
        reviewer = HarshReviewer(config)
        detector = AIDetector(config, llm_client, reviewer)
        
        # Initialize Reddit analyzer
        reddit_analyzer = RedditAnalyzer(
            config, reddit_client, llm_client, code_analyzer, detector
        )
        
        logger.info("Analyzer initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize analyzer: {str(e)}")
        logger.error(traceback.format_exc())
        return False


def update_config_from_request(request_config):
    """Update configuration from request data."""
    global config
    
    if not config:
        config = Config()
    
    if request_config:
        if 'apiBaseUrl' in request_config:
            config.llm_api_base_url = request_config['apiBaseUrl']
        if 'apiKey' in request_config:
            config.llm_api_key = request_config['apiKey']
        if 'modelId' in request_config:
            config.llm_model = request_config['modelId']
        if 'detectionThreshold' in request_config:
            config.ai_detection_threshold = float(request_config['detectionThreshold'])
        if 'customPrompt' in request_config and request_config['customPrompt']:
            # Store custom prompt for potential use
            config.custom_prompt = request_config['customPrompt']


@app.route('/')
def index():
    """Serve the main HTML page."""
    return send_from_directory('.', 'index.html')


@app.route('/style.css')
def styles():
    """Serve the CSS file."""
    return send_from_directory('.', 'style.css')


@app.route('/app.js')
def scripts():
    """Serve the JavaScript file."""
    return send_from_directory('.', 'app.js')


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'analyzer_initialized': reddit_analyzer is not None
    })


@app.route('/api/analyze/url', methods=['POST'])
def analyze_url():
    """Analyze a single URL (Reddit post or GitHub repository)."""
    global reddit_analyzer
    
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({'error': 'URL is required'}), 400
        
        url = data['url'].strip()
        request_config = data.get('config', {})
        
        # Update configuration from request
        update_config_from_request(request_config)
        
        # Reinitialize analyzer if needed
        if not reddit_analyzer:
            if not initialize_analyzer():
                return jsonify({'error': 'Failed to initialize analyzer'}), 500
        
        # Determine URL type and analyze
        if 'reddit.com' in url.lower():
            # Analyze Reddit post
            logger.info(f"Analyzing Reddit post: {url}")
            
            with analysis_lock:
                result = reddit_analyzer.analyze_single_post(url)
            
            if not result.get('success'):
                return jsonify({'error': result.get('error', 'Analysis failed')}), 400
            
            # Format response for web interface
            response = {
                'type': 'url',
                'post_analysis': result['post_analysis'],
                'github_analyses': result.get('github_analyses', []),
                'metadata': result.get('metadata', {})
            }
            
            return jsonify(response)
            
        elif 'github.com' in url.lower():
            # Analyze GitHub repository
            logger.info(f"Analyzing GitHub repository: {url}")
            
            with analysis_lock:
                # Clone and analyze repository
                from src.github_cloner import GitHubCloner
                cloner = GitHubCloner()
                repo_path, error = cloner.clone_repository(url)
                
                if error:
                    return jsonify({'error': error}), 400
                
                try:
                    # Analyze the code
                    code_analyzer = CodeAnalyzer(config)
                    repo_analysis = code_analyzer.analyze_repository(repo_path)
                    
                    # Run AI detection
                    llm_client = LLMAPIClient(config)
                    reviewer = HarshReviewer(config)
                    detector = AIDetector(config, llm_client, reviewer)
                    full_analysis = detector.detect_ai_in_repository(repo_analysis)
                    
                    # Format response
                    response = {
                        'type': 'url',
                        'github_analyses': [{
                            'repo_url': url,
                            'analysis': full_analysis,
                            'ai_probability': full_analysis['ai_detection']['overall_probability'],
                            'ai_percentage': full_analysis['ai_detection']['ai_percentage'],
                            'is_ai_generated': full_analysis['ai_detection']['is_ai_generated'],
                            'ollama_detected': full_analysis['repository']['ollama_detected']
                        }],
                        'metadata': full_analysis.get('metadata', {})
                    }
                    
                    return jsonify(response)
                    
                finally:
                    cloner.cleanup()
        else:
            return jsonify({'error': 'Unsupported URL type. Only Reddit and GitHub URLs are supported.'}), 400
            
    except Exception as e:
        logger.error(f"Error analyzing URL: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze/subreddit', methods=['POST'])
def analyze_subreddit():
    """Analyze a subreddit for AI-generated content."""
    global reddit_analyzer
    
    try:
        data = request.get_json()
        
        if not data or 'subreddit' not in data:
            return jsonify({'error': 'Subreddit name is required'}), 400
        
        subreddit = data['subreddit'].strip()
        limit = int(data.get('limit', 10))
        time_filter = data.get('time_filter', 'week')
        request_config = data.get('config', {})
        
        # Validate inputs
        if not subreddit:
            return jsonify({'error': 'Subreddit name cannot be empty'}), 400
        
        if limit < 1 or limit > 100:
            return jsonify({'error': 'Limit must be between 1 and 100'}), 400
        
        # Update configuration from request
        update_config_from_request(request_config)
        
        # Reinitialize analyzer if needed
        if not reddit_analyzer:
            if not initialize_analyzer():
                return jsonify({'error': 'Failed to initialize analyzer'}), 500
        
        logger.info(f"Analyzing subreddit r/{subreddit} with limit {limit}")
        
        # Analyze subreddit
        with analysis_lock:
            result = reddit_analyzer.analyze_subreddit(subreddit, limit, time_filter)
        
        # Format response for web interface
        response = {
            'type': 'subreddit',
            'subreddit': result['subreddit'],
            'time_filter': result['time_filter'],
            'posts_analyzed': result['posts_analyzed'],
            'github_repos_found': result['github_repos_found'],
            'summary': result['summary'],
            'post_analyses': result['post_analyses'],
            'github_analyses': result['github_analyses'],
            'metadata': result.get('metadata', {})
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error analyzing subreddit: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


def main():
    """Main entry point for the server."""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Slop Checker Web Server')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    # Initialize analyzer on startup
    logger.info("Initializing AI Slop Checker server...")
    if initialize_analyzer():
        logger.info("Server ready to accept requests")
    else:
        logger.warning("Analyzer initialization failed. Some features may not work.")
    
    # Run the server
    logger.info(f"Starting server on {args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == '__main__':
    main()
