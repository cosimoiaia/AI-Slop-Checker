import requests
import time
import os
from typing import List, Dict, Any, Optional
import logging
import re
from urllib.parse import urlparse

class RedditClient:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Slop-the-slop/1.0 - AI-generated code detector'
        })
        
        # Rate limiting
        self.last_request_time = 0
        self.request_delay = 2  # seconds between requests to avoid rate limiting
        
    def get_subreddit_posts(self, subreddit: str, limit: int = 100, time_filter: str = 'week') -> List[Dict[str, Any]]:
        """
        Fetch posts from a subreddit.
        
        Args:
            subreddit: Name of the subreddit (without r/ prefix)
            limit: Maximum number of posts to fetch
            time_filter: Time filter (hour, day, week, month, year, all)
            
        Returns:
            List of post dictionaries with title, text, url, and metadata
        """
        if limit > 100:
            self.logger.warning(f"Reddit API limit is 100, reducing from {limit}")
            limit = 100
            
        # Use the correct Reddit API endpoint format
        # For short time periods (hour), use 'new' sorting to get more results
        # For longer periods, use 'top' sorting to get quality posts
        sorting = 'new' if time_filter == 'hour' else 'top'
        url = f"https://www.reddit.com/r/{subreddit}/{sorting}.json?limit={limit}&t={time_filter}"
        
        try:
            # Rate limiting
            self._enforce_rate_limit()
            
            self.logger.info(f"Fetching posts from r/{subreddit} (time filter: {time_filter})")
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            posts = []
            
            for post_data in data['data']['children']:
                post = post_data['data']
                
                # Extract relevant information
                post_info = {
                    'id': post['id'],
                    'title': post['title'],
                    'text': post.get('selftext', ''),
                    'url': post.get('url', ''),
                    'permalink': f"https://reddit.com{post['permalink']}",
                    'score': post['score'],
                    'created_utc': post['created_utc'],
                    'author': post['author'],
                    'num_comments': post['num_comments'],
                    'upvote_ratio': post.get('upvote_ratio', 0.5),
                    'subreddit': subreddit,  # Add subreddit information
                    'github_repos': self._extract_github_urls(post)
                }
                
                # Log posts that contain GitHub repositories
                if post_info['github_repos']:
                    self._log_reddit_post_with_repos(post_info)
                
                posts.append(post_info)
            
            self.logger.info(f"Retrieved {len(posts)} posts from r/{subreddit}")
            return posts
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                self.logger.error(f"Subreddit r/{subreddit} not found or private")
            elif e.response.status_code == 403:
                self.logger.error(f"Access denied to r/{subreddit} (may be private or banned)")
            elif e.response.status_code == 400:
                # Bad request - likely invalid time filter
                error_msg = str(e).lower()
                if 'time' in error_msg or 'filter' in error_msg:
                    self.logger.error(f"Invalid time filter '{time_filter}' for r/{subreddit}. Valid options: hour, day, week, month, year, all")
                else:
                    self.logger.error(f"Bad request error: {str(e)}")
            else:
                self.logger.error(f"HTTP Error {e.response.status_code}: {str(e)}")
            return []
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error fetching posts from r/{subreddit}: {str(e)}")
            return []
        except Exception as e:
            self.logger.error(f"Unexpected error fetching Reddit posts: {str(e)}")
            return []
    
    def _filter_posts_by_date(self, posts: List[Dict[str, Any]], hours: int = 24) -> List[Dict[str, Any]]:
        """Filter posts to only include those from the specified number of hours"""
        if not posts:
            return posts
            
        try:
            import time
            from datetime import datetime, timedelta
            
            # Calculate cutoff time (current time minus specified hours)
            # Using 24 hours gives us the last day of activity, which is more useful than calendar day
            cutoff_time = time.time() - (hours * 60 * 60)
            
            # Filter posts created after cutoff time
            filtered_posts = [
                post for post in posts 
                if post['created_utc'] >= cutoff_time
            ]
            
            self.logger.info(f"Filtered {len(posts)} posts to {len(filtered_posts)} posts from last {hours} hour(s)")
            return filtered_posts
            
        except Exception as e:
            self.logger.error(f"Failed to filter posts by date: {str(e)}")
            return posts
    
    def fetch_single_post(self, post_url_or_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch a single Reddit post by URL or ID.
        
        Args:
            post_url_or_id: Reddit post URL or ID (e.g., '123456' or 'https://reddit.com/...')
            
        Returns:
            Post data dictionary or None if not found
        """
        try:
            # Determine the API URL
            # If the input is already a URL, use it and append .json
            if post_url_or_id.startswith('http'):
                url = post_url_or_id
                # Remove trailing slash for consistency
                if url.endswith('/'):
                    url = url[:-1]
                if not url.endswith('.json'):
                    url += '.json'
            else:
                # Extract post ID from URL or use as-is as a fallback
                post_id = self._extract_post_id(post_url_or_id)
                if not post_id:
                    self.logger.error(f"Invalid post URL or ID: {post_url_or_id}")
                    return None
                
                # Use direct Reddit API endpoint format
                url = f"https://www.reddit.com/{post_id}.json"
            
            # Rate limiting
            self._enforce_rate_limit()
            
            self.logger.info(f"Fetching single post from: {url}")
            
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 404:
                self.logger.error(f"Post not found: {post_id}")
                return None
            elif response.status_code == 403:
                self.logger.error(f"Access denied to post: {post_id}")
                return None
            
            response.raise_for_status()
            
            data = response.json()
            
            # Extract post data from the response
            # Reddit API returns an array with two elements: [postListing, commentsListing]
            # Each Listing has a 'data' object containing 'children' (list of items)
            if isinstance(data, list) and len(data) >= 1:
                listing_data = data[0].get('data', {})
                children = listing_data.get('children', [])
                if children and len(children) >= 1:
                    return children[0].get('data')
                
                self.logger.error(f"Post Listing empty for: {post_id}")
                return None
            else:
                self.logger.error(f"Unexpected response format for post: {post_id}")
                return None
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error fetching post {post_url_or_id}: {str(e)}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to fetch single post {post_url_or_id}: {str(e)}")
            return None
    
    def _extract_post_id(self, post_url_or_id: str) -> Optional[str]:
        """Extract post ID from URL or return as-is if already an ID"""
        try:
            # If it's already just an ID (usually 6-8 characters, alphanumeric)
            if 6 <= len(post_url_or_id) <= 10 and post_url_or_id.isalnum():
                return post_url_or_id
            
            # If it's a URL, extract the ID
            if 'reddit.com' in post_url_or_id or 'redd.it' in post_url_or_id:
                # Handle redd.it short URLs
                if 'redd.it/' in post_url_or_id:
                    post_id = post_url_or_id.split('redd.it/')[1].split('/')[0].split('?')[0]
                    return post_id
                
                # Extract the part after /comments/
                parts = post_url_or_id.split('/comments/')
                if len(parts) > 1:
                    # Get the part before the next / or the end
                    post_id = parts[1].split('/')[0]
                    # Remove .json if present
                    post_id = post_id.replace('.json', '')
                    return post_id
            
            # If it doesn't match any pattern, return as-is (might be an ID)
            return post_url_or_id
            
        except Exception as e:
            self.logger.error(f"Failed to extract post ID from {post_url_or_id}: {str(e)}")
            return None
    
    def _extract_github_urls(self, post: Dict[str, Any]) -> List[str]:
        """Extract GitHub repository URLs from a post"""
        github_urls = []
        
        # Check title
        title_urls = self._find_github_urls_in_text(post['title'])
        github_urls.extend(title_urls)
        
        # Check text
        text_urls = self._find_github_urls_in_text(post.get('selftext', ''))
        github_urls.extend(text_urls)
        
        # Check URL field
        if post.get('url', ''):
            url_urls = self._find_github_urls_in_text(post['url'])
            github_urls.extend(url_urls)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_urls = []
        for url in github_urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)
        
        return unique_urls
    
    def _find_github_urls_in_text(self, text: str) -> List[str]:
        """Find GitHub repository URLs in text"""
        if not text:
            return []
            
        # GitHub URL patterns - more specific to avoid false positives
        patterns = [
            # Standard GitHub repo URLs with protocol
            r'https?://(?:www\.)?github\.com/([a-zA-Z0-9_-]{2,})/([a-zA-Z0-9_.-]{2,})(?:/|\.git)?',
            # GitHub repo URLs without protocol (but not part of other domains)
            r'(?:^|\s)github\.com/([a-zA-Z0-9_-]{2,})/([a-zA-Z0-9_.-]{2,})(?:/|\.git)?',
            # GitHub enterprise URLs
            r'https?://(?:[a-zA-Z0-9_-]+\.)?github\.com/([a-zA-Z0-9_-]{2,})/([a-zA-Z0-9_.-]{2,})(?:/|\.git)?'
        ]
        
        # Blacklist of common false positive usernames
        username_blacklist = {'it', 'com', 'co', 'status', 'www', 'img', 'image', 'images'}
        
        found_urls = []
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # Reconstruct URL
                if len(match) == 2:
                    username, repo = match
                    # Additional validation to avoid false positives
                    if (len(username) >= 2 and len(repo) >= 2 and
                        username not in username_blacklist and
                        repo not in username_blacklist):
                        url = f"https://github.com/{username}/{repo}"
                        found_urls.append(url)
        
        return found_urls
    
    def _enforce_rate_limit(self):
        """Enforce rate limiting to avoid Reddit API bans"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        
        if elapsed < self.request_delay:
            sleep_time = self.request_delay - elapsed
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.1f} seconds")
            time.sleep(sleep_time)
            
        self.last_request_time = time.time()
    
    def is_valid_github_url(self, url: str) -> bool:
        """Check if a URL is a valid GitHub repository"""
        try:
            parsed = urlparse(url)
            
            # Check if it's a GitHub URL
            if parsed.netloc != 'github.com' and not parsed.netloc.endswith('.github.com'):
                return False
                
            # Check path structure (should be user/repo)
            path_parts = parsed.path.strip('/').split('/')
            if len(path_parts) < 2:
                return False
                
            # Extract username and repo name
            username, repo = path_parts[0], path_parts[1]
            
            # GitHub username and repo name rules
            username_valid = bool(re.match(r'^[a-zA-Z0-9_-]{2,39}$', username))
            repo_valid = bool(re.match(r'^[a-zA-Z0-9_.-]{2,100}$', repo))
            
            # Additional validation - repo name can't start/end with certain characters
            if repo.startswith('.') or repo.startswith('-') or repo.endswith('.') or repo.endswith('-'):
                repo_valid = False
            
            # Blacklist common false positives and GitHub special paths
            username_blacklist = {'it', 'com', 'co', 'status', 'www', 'img', 'image', 'images', 'orgs', 'de', 'ls', 'actions', 'blog', 'about', 'contact', 'security', 'support', 'enterprise', 'education', 'jobs', 'nonprofit', 'shop', 'pricing', 'features', 'customer-stories', 'readme'}
            repo_blacklist = {'billing', 'click', 'pricing-changes', 'community', 'explore', 'trending', 'collections', 'topics', 'marketplace', 'sponsors', 'stars', 'pulls', 'issues', 'notifications', 'settings'}
            
            if (username in username_blacklist or 
                repo in repo_blacklist or 
                username in repo_blacklist):
                return False
            
            return username_valid and repo_valid
            
        except Exception:
            return False
    
    def _log_reddit_post_with_repos(self, post_info: Dict[str, Any]):
        """Log Reddit posts that contain GitHub repositories"""
        try:
            # Check if logging is enabled in config
            if not hasattr(self.config, 'enable_logging') or not self.config.enable_logging:
                return
            
            if not hasattr(self.config, 'log_dir') or not hasattr(self.config, 'reddit_log_file'):
                return
            
            log_entry = self._format_reddit_log_entry(post_info)
            log_file = os.path.join(self.config.log_dir, self.config.reddit_log_file)
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry + '\n\n')
                
            self.logger.info(f"📝 Logged Reddit post with GitHub repos: {post_info['id']}")
            
        except Exception as e:
            self.logger.error(f"Failed to log Reddit post: {str(e)}")
    
    def _format_reddit_log_entry(self, post_info: Dict[str, Any]) -> str:
        """Format a Reddit post log entry"""
        from datetime import datetime
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        entry = f"=== Reddit Post with GitHub Repos ==="
        entry += f"\nTimestamp: {timestamp}"
        entry += f"\nSubreddit: r/{post_info.get('subreddit', 'unknown')}"
        entry += f"\nPost ID: {post_info['id']}"
        entry += f"\nTitle: {post_info['title']}"
        entry += f"\nAuthor: {post_info['author']}"
        entry += f"\nScore: {post_info['score']}"
        entry += f"\nURL: {post_info['permalink']}"
        entry += f"\nGitHub Repositories Found: {len(post_info['github_repos'])}"
        
        for i, repo_url in enumerate(post_info['github_repos'], 1):
            entry += f"\n  {i}. {repo_url}"
        
        entry += f"\n--- Post Content ---"
        entry += f"\n{post_info['text'][:500]}{'...' if len(post_info['text']) > 500 else ''}"
        entry += f"\n=== End of Post ==="
        
        return entry