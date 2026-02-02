import os
import tempfile
import shutil
from git import Repo, GitCommandError, InvalidGitRepositoryError
from typing import Optional, Tuple
import logging

class GitHubCloner:
    def __init__(self, temp_dir: Optional[str] = None):
        self.temp_dir = temp_dir or tempfile.mkdtemp(prefix='ai_slop_')
        self.logger = logging.getLogger(__name__)
        
    def clone_repository(self, repo_url: str) -> Tuple[Optional[str], str]:
        """
        Clone a GitHub repository and return the local path.
        
        Args:
            repo_url: URL of the GitHub repository
            
        Returns:
            Tuple of (local_path, error_message) or (local_path, None) if successful
        """
        try:
            # Extract repo name from URL for local directory
            repo_name = repo_url.split('/')[-1]
            if repo_name.endswith('.git'):
                repo_name = repo_name[:-4]
                
            local_path = os.path.join(self.temp_dir, repo_name)
            
            self.logger.info(f"Cloning repository {repo_url} to {local_path}")
            
            # Clone the repository
            Repo.clone_from(repo_url, local_path)
            
            return local_path, None
            
        except GitCommandError as e:
            error_msg = str(e)
            if "exit code(128)" in error_msg:
                # Git exit code 128 can mean several things
                if "not found" in error_msg.lower() or "command not found" in error_msg.lower():
                    error_msg = "Git is not installed or not available in PATH."
                elif "repository not found" in error_msg.lower() or "does not exist" in error_msg.lower():
                    error_msg = f"Repository not found or invalid URL: {repo_url}"
                elif "permission denied" in error_msg.lower() or "access denied" in error_msg.lower():
                    error_msg = f"Access denied to repository: {repo_url} (may be private)"
                elif "authentication failed" in error_msg.lower() or "credentials" in error_msg.lower():
                    error_msg = f"Authentication failed for repository: {repo_url}"
                elif "network" in error_msg.lower() or "connection" in error_msg.lower():
                    error_msg = f"Network error while accessing repository: {repo_url}"
                elif "fatal: could not read username" in error_msg.lower():
                    error_msg = f"Authentication required for private repository: {repo_url}"
                elif "fatal: repository not found" in error_msg.lower():
                    error_msg = f"Repository not found: {repo_url}"
                elif "fatal: could not read password" in error_msg.lower():
                    error_msg = f"Authentication failed for repository: {repo_url}"
                elif "fatal: early eof" in error_msg.lower() or "fatal: index-pack failed" in error_msg.lower():
                    error_msg = f"Network or data transfer error while cloning: {repo_url}"
                elif "fatal: unable to access" in error_msg.lower():
                    error_msg = f"Unable to access repository (may be private or network issue): {repo_url}"
                else:
                    error_msg = f"Git error (exit code 128) while cloning: {repo_url}. This could be due to various Git issues."
            else:
                error_msg = f"Failed to clone repository: {error_msg}"
            self.logger.error(error_msg)
            return None, error_msg
            
        except InvalidGitRepositoryError as e:
            error_msg = f"Invalid Git repository URL: {str(e)}"
            self.logger.error(error_msg)
            return None, error_msg
            
        except Exception as e:
            error_msg = f"Unexpected error cloning repository: {str(e)}"
            self.logger.error(error_msg)
            return None, error_msg
    
    def cleanup(self):
        """Clean up temporary directory"""
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                self.logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            self.logger.error(f"Failed to cleanup temporary directory: {str(e)}")
    
    def __del__(self):
        """Destructor to ensure cleanup"""
        self.cleanup()