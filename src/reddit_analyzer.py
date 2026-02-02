import logging
import requests
from typing import List, Dict, Any, Optional
from tqdm import tqdm
import statistics

class RedditAnalyzer:
    def __init__(self, config, reddit_client, llm_client, github_analyzer, detector):
        self.config = config
        self.reddit_client = reddit_client
        self.llm_client = llm_client
        self.github_analyzer = github_analyzer
        self.detector = detector
        self.logger = logging.getLogger(__name__)
        
    def analyze_subreddit(self, subreddit: str, limit: int = 50, time_filter: str = 'week') -> Dict[str, Any]:
        """
        Analyze a subreddit for AI-generated content and GitHub repositories.
        
        Args:
            subreddit: Name of the subreddit
            limit: Maximum number of posts to analyze
            time_filter: Time filter for posts
            
        Returns:
            Comprehensive analysis report
        """
        self.logger.info(f"🔍 Analyzing r/{subreddit} for AI-generated content...")
        
        # Fetch posts from Reddit
        posts = self.reddit_client.get_subreddit_posts(subreddit, limit, time_filter)
        
        if not posts:
            return self._handle_no_posts(subreddit, time_filter)
        
        # Filter posts to recent time window for more relevant results
        recent_hours = getattr(self.config, 'reddit_recent_hours', 48)
        posts = self.reddit_client._filter_posts_by_date(posts, hours=recent_hours)
        
        if not posts:
            self.logger.info(f"No posts from the current day found in r/{subreddit}")
            return self._handle_no_posts(subreddit, time_filter)
        
        # Analyze each post
        post_analyses = []
        github_repo_analyses = []
        
        for post in tqdm(posts, desc="Analyzing Reddit posts"):
            post_result = self._analyze_single_post(post)
            post_analyses.append(post_result)
            
            # If post contains GitHub repos, analyze them too
            if post_result['github_repos']:
                # Log the Reddit post with GitHub repos
                self.reddit_client._log_reddit_post_with_repos(post)
                
                for repo_url in post_result['github_repos']:
                    if self.reddit_client.is_valid_github_url(repo_url):
                        github_analysis = self._analyze_github_repo(repo_url)
                        if github_analysis:
                            github_repo_analyses.append(github_analysis)
        
        # Generate summary statistics
        summary = self._generate_summary(post_analyses, github_repo_analyses)
        
        return {
            'subreddit': subreddit,
            'time_filter': time_filter,
            'posts_analyzed': len(post_analyses),
            'github_repos_found': len(github_repo_analyses),
            'post_analyses': post_analyses,
            'github_analyses': github_repo_analyses,
            'summary': summary,
            'metadata': {
                'analysis_timestamp': self._get_current_timestamp(),
                'config': {
                    'model': self.config.llm_model,
                    'threshold': self.config.ai_detection_threshold
                }
            }
        }
    
    def analyze_single_post(self, post_url_or_id: str, content: str = None, title: str = None) -> Dict[str, Any]:
        """
        Analyze a single Reddit post for AI-generated content and GitHub repositories.
        
        Args:
            post_url_or_id: Reddit post URL or ID
            content: Optional post content (if not fetching from Reddit)
            title: Optional post title (if not fetching from Reddit)
            
        Returns:
            Analysis report for the single post
        """
        try:
            # If content is provided, use it directly
            if content is None or title is None:
                # Fetch the post from Reddit
                post_data = self.reddit_client.fetch_single_post(post_url_or_id)
                if not post_data:
                    return {
                        'error': f'Post not found: {post_url_or_id}',
                        'post_id': post_url_or_id,
                        'success': False
                    }
                
                title = post_data['title']
                content = post_data.get('selftext', '')
                post_id = post_data['id']
                subreddit = post_data['subreddit']
                author = post_data['author']
                score = post_data['score']
                created_utc = post_data['created_utc']
            else:
                # Use provided content
                import time
                post_id = post_url_or_id
                subreddit = 'unknown'
                author = 'unknown'
                score = 0
                created_utc = time.time()
            
            # Create post info structure
            post_info = {
                'id': post_id,
                'title': title,
                'text': content,
                'url': f'https://reddit.com/r/{subreddit}/comments/{post_id}',
                'permalink': f'https://reddit.com/r/{subreddit}/comments/{post_id}',
                'score': score,
                'created_utc': created_utc,
                'author': author,
                'num_comments': 0,
                'upvote_ratio': 0.5,
                'subreddit': subreddit,
                'github_repos': self._extract_github_urls_from_text(title + ' ' + content)
            }
            
            # Analyze the single post
            post_result = self._analyze_single_post(post_info)
            
            # Analyze any GitHub repos found
            github_analyses = []
            if post_result['github_repos']:
                for repo_url in post_result['github_repos']:
                    if self.reddit_client.is_valid_github_url(repo_url):
                        github_analysis = self._analyze_github_repo(repo_url)
                        if github_analysis:
                            github_analyses.append(github_analysis)
            
            return {
                'success': True,
                'post_analysis': post_result,
                'github_analyses': github_analyses,
                'post_info': post_info,
                'metadata': {
                    'analysis_timestamp': self._get_current_timestamp()
                }
            }
            
        except requests.exceptions.RequestException:
            # Re-raise connection errors to allow fail-fast
            raise
        except Exception as e:
            self.logger.error(f"Failed to analyze single post: {str(e)}")
            return {
                'error': str(e),
                'post_id': post_url_or_id,
                'success': False
            }
    
    def _analyze_single_post(self, post: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a single Reddit post for AI-generated content"""
        try:
            # Analyze title
            title_info = {
                'subreddit': post['subreddit'] if 'subreddit' in post else 'unknown',
                'author': post['author'],
                'score': post['score'],
                'content_type': 'reddit_title'
            }
            
            title_analysis = self.llm_client.detect_ai_generated(
                post['title'], 
                title_info, 
                'reddit_post'
            )
            
            # Analyze text content
            text_analysis = None
            if post['text']:
                text_info = {
                    'subreddit': post['subreddit'] if 'subreddit' in post else 'unknown',
                    'author': post['author'],
                    'score': post['score'],
                    'content_type': 'reddit_text'
                }
                
                text_analysis = self.llm_client.detect_ai_generated(
                    post['text'], 
                    text_info, 
                    'reddit_post'
                )
            
            # Calculate overall post scores
            overall_probability = self._calculate_overall_post_probability(title_analysis, text_analysis)
            overall_usefulness = self._calculate_overall_usefulness(title_analysis, text_analysis)
            
            return {
                'post_id': post['id'],
                'title': post['title'],
                'text': post['text'],
                'url': post['url'],
                'permalink': post['permalink'],
                'author': post['author'],
                'score': post['score'],
                'created_utc': post['created_utc'],
                'num_comments': post['num_comments'],
                'upvote_ratio': post['upvote_ratio'],
                'github_repos': post['github_repos'],
                'title_analysis': title_analysis,
                'text_analysis': text_analysis,
                'overall_ai_probability': overall_probability,
                'overall_usefulness_score': overall_usefulness,
                'is_ai_generated': overall_probability >= self.config.ai_detection_threshold,
                'is_useful': overall_usefulness >= 0.5
            }
            
        except requests.exceptions.RequestException:
            # Re-raise connection errors to allow fail-fast
            raise
        except Exception as e:
            self.logger.error(f"Failed to analyze post {post['id']}: {str(e)}")
            return {
                'post_id': post['id'],
                'title': post['title'],
                'error': str(e),
                'github_repos': post['github_repos']
            }
    
    def _analyze_github_repo(self, repo_url: str) -> Optional[Dict[str, Any]]:
        """Analyze a GitHub repository found in a Reddit post"""
        try:
            self.logger.info(f"🔍 Analyzing GitHub repo: {repo_url}")
            
            # Clone and analyze the repository
            cloner = GitHubCloner()
            repo_path, error = cloner.clone_repository(repo_url)
            
            if error:
                self.logger.warning(f"Failed to clone {repo_url}: {error}")
                return None
                
            # Analyze the code
            repo_analysis = self.github_analyzer.analyze_repository(repo_path)
            
            # Run full AI detection
            full_analysis = self.detector.detect_ai_in_repository(repo_analysis)
            
            # Clean up
            cloner.cleanup()
            
            return {
                'repo_url': repo_url,
                'analysis': full_analysis,
                'ai_probability': full_analysis['ai_detection']['overall_probability'],
                'ai_percentage': full_analysis['ai_detection']['ai_percentage'],
                'is_ai_generated': full_analysis['ai_detection']['is_ai_generated'],
                'ollama_detected': full_analysis['repository']['ollama_detected']
            }
            
        except requests.exceptions.RequestException:
            # Re-raise connection errors to allow fail-fast
            raise
        except Exception as e:
            self.logger.error(f"Failed to analyze GitHub repo {repo_url}: {str(e)}")
            return None
    
    def _calculate_overall_post_probability(self, title_analysis: Dict[str, Any], text_analysis: Optional[Dict[str, Any]]) -> float:
        """Calculate overall AI probability for a post"""
        probabilities = [title_analysis['probability']]
        
        if text_analysis:
            probabilities.append(text_analysis['probability'])
        
        # Weighted average: title counts more
        if len(probabilities) == 1:
            return probabilities[0]
        else:
            return (probabilities[0] * 0.6) + (probabilities[1] * 0.4)
    
    def _calculate_overall_usefulness(self, title_analysis: Dict[str, Any], text_analysis: Optional[Dict[str, Any]]) -> float:
        """Calculate overall usefulness score for a post"""
        usefulness_scores = []
        
        if 'usefulness_score' in title_analysis:
            usefulness_scores.append(title_analysis['usefulness_score'])
        
        if text_analysis and 'usefulness_score' in text_analysis:
            usefulness_scores.append(text_analysis['usefulness_score'])
        
        if not usefulness_scores:
            return 0.5  # Neutral score if not available
        
        return statistics.mean(usefulness_scores)
    
    def _generate_summary(self, post_analyses: List[Dict[str, Any]], github_analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary statistics for the analysis"""
        # Post statistics
        ai_posts = sum(1 for post in post_analyses 
                      if post.get('is_ai_generated', False))
        useful_posts = sum(1 for post in post_analyses 
                         if post.get('is_useful', False))
        
        post_probabilities = [post['overall_ai_probability'] for post in post_analyses 
                            if 'overall_ai_probability' in post]
        usefulness_scores = [post['overall_usefulness_score'] for post in post_analyses 
                            if 'overall_usefulness_score' in post]
        
        # GitHub statistics
        ai_repos = sum(1 for repo in github_analyses 
                      if repo.get('is_ai_generated', False))
        ollama_repos = sum(1 for repo in github_analyses 
                          if repo.get('ollama_detected', False))
        
        repo_probabilities = [repo['ai_probability'] for repo in github_analyses 
                            if 'ai_probability' in repo]
        
        return {
            'posts': {
                'total': len(post_analyses),
                'ai_generated': ai_posts,
                'ai_percentage': (ai_posts / len(post_analyses) * 100) if post_analyses else 0,
                'average_ai_probability': statistics.mean(post_probabilities) if post_probabilities else 0,
                'useful': useful_posts,
                'useful_percentage': (useful_posts / len(post_analyses) * 100) if post_analyses else 0,
                'average_usefulness': statistics.mean(usefulness_scores) if usefulness_scores else 0
            },
            'github_repos': {
                'total': len(github_analyses),
                'ai_generated': ai_repos,
                'ai_percentage': (ai_repos / len(github_analyses) * 100) if github_analyses else 0,
                'average_ai_probability': statistics.mean(repo_probabilities) if repo_probabilities else 0,
                'ollama_detected': ollama_repos,
                'ollama_percentage': (ollama_repos / len(github_analyses) * 100) if github_analyses else 0
            }
        }
    
    def _handle_no_posts(self, subreddit: str, time_filter: str = 'unknown') -> Dict[str, Any]:
        """Handle case where no posts were retrieved"""
        return {
            'subreddit': subreddit,
            'time_filter': time_filter,
            'error': 'No posts retrieved',
            'posts_analyzed': 0,
            'github_repos_found': 0,
            'post_analyses': [],
            'github_analyses': [],
            'summary': {
                'posts': {
                    'total': 0,
                    'ai_generated': 0,
                    'ai_percentage': 0,
                    'average_ai_probability': 0,
                    'useful': 0,
                    'useful_percentage': 0,
                    'average_usefulness': 0
                },
                'github_repos': {
                    'total': 0,
                    'ai_generated': 0,
                    'ai_percentage': 0,
                    'average_ai_probability': 0,
                    'ollama_detected': 0,
                    'ollama_percentage': 0
                }
            }
        }
    
    def _extract_github_urls_from_text(self, text: str) -> List[str]:
        """Extract GitHub URLs from text content"""
        return self.reddit_client._find_github_urls_in_text(text)
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp as ISO format string"""
        from datetime import datetime
        return datetime.now().isoformat()

# Import GitHubCloner here to avoid circular imports
try:
    # Try relative import first (for package installation)
    from .github_cloner import GitHubCloner
except ImportError:
    # Fallback to absolute import (for standalone execution)
    from github_cloner import GitHubCloner