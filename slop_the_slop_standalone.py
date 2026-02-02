#!/usr/bin/env python3

"""
Slop-the-slop - Standalone version that runs without installation
"""

import sys
import os
import argparse
import logging
import json
import traceback
import requests
from datetime import datetime

# Add src directory to path
src_dir = os.path.join(os.path.dirname(__file__), 'src')
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

# Now we can import our modules
from config import Config
from github_cloner import GitHubCloner
from code_analyzer import CodeAnalyzer
from llm_client import LLMAPIClient
from detector import AIDetector
from reviewer import HarshReviewer
from reddit_client import RedditClient
from reddit_analyzer import RedditAnalyzer

def setup_logging(verbose=False):
    """Set up logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def print_help():
    """Print help information"""
    help_text = """
Slop-the-slop - Detect AI-generated code and content

Usage:
  slop_the_slop_standalone.py check <repo_url> [options]
  slop_the_slop_standalone.py check-reddit <subreddit> [options]
  slop_the_slop_standalone.py check-post <post_url_or_id> [options]

Commands:
  check <repo_url>           Analyze a GitHub repository
  check-reddit <subreddit>   Analyze a subreddit for AI-generated posts
  check-post <post_url_or_id> Analyze a single Reddit post

Options:
  --output, -o <file>       Save results to JSON file
  --verbose, -v             Enable verbose logging
  --limit <num>             Max posts to analyze (Reddit only, default: 50)
  --time-filter <filter>    Time filter for posts (Reddit only: hour, day, week, month, year, all)
  --help, -h                Show this help message

Examples:
  # Analyze a GitHub repository
  python slop_the_slop_standalone.py check https://github.com/user/repo.git
  
  # Analyze a subreddit
  python slop_the_slop_standalone.py check-reddit LocalLLaMA --limit 100
  
  # Analyze a single Reddit post
  python slop_the_slop_standalone.py check-post https://reddit.com/r/programming/comments/abc123
  python slop_the_slop_standalone.py check-post abc123 --title "My Post" --content "Post content..."
  
  # Save results to file
  python slop_the_slop_standalone.py check-reddit LocalLLaMA --output results.json
"""
    print(help_text)

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Slop-the-slop - Detect AI-generated code and content',
        add_help=False  # We'll handle help manually
    )
    
    # Positional arguments
    parser.add_argument('command', choices=['check', 'check-reddit', 'check-post', 'help'], 
                      help='Command to execute')
    parser.add_argument('target', nargs='?', help='Repository URL or subreddit name')
    
    # Optional arguments
    parser.add_argument('--output', '-o', help='Output file for results')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    parser.add_argument('--limit', type=int, default=50, help='Max posts to analyze (Reddit)')
    parser.add_argument('--time-filter', choices=['hour', 'day', 'week', 'month', 'year', 'all'], 
                      default='week', help='Time filter for posts (Reddit)')
    parser.add_argument('--title', '-t', help='Post title (for single post analysis)')
    parser.add_argument('--content', '-c', help='Post content (for single post analysis)')
    
    # Parse arguments
    args = parser.parse_args()
    
    # Handle help command or --help
    if args.command == 'help' or '--help' in sys.argv or '-h' in sys.argv:
        print_help()
        sys.exit(0)
    
    # Validate required arguments
    if not args.target:
        print("❌ Error: Missing target (repository URL or subreddit name)")
        print_help()
        sys.exit(1)
    
    return args

def analyze_github_repository(repo_url, output_file=None, verbose=False):
    """Analyze a GitHub repository for AI-generated code"""
    setup_logging(verbose)
    
    try:
        logging.info(f"Starting analysis of repository: {repo_url}")
        
        # Initialize components
        config = Config()
        cloner = GitHubCloner()
        analyzer = CodeAnalyzer(config)
        llm_client = LLMAPIClient(config)
        reviewer = HarshReviewer(config)
        detector = AIDetector(config, llm_client, reviewer)
        
        # Clone repository
        repo_path, error = cloner.clone_repository(repo_url)
        if error:
            if "Git is not installed" in error:
                print("❌ Git is not installed or not available in PATH.")
                print("   Please install Git first:")
                print("   - Linux: sudo apt install git")
                print("   - Mac: brew install git")
                print("   - Windows: Download from https://git-scm.com/")
            elif "Repository not found" in error or "does not exist" in error:
                print("❌ Repository not found or invalid URL.")
                print(f"   URL: {repo_url}")
                print("   Please check:")
                print("   - The repository URL is correct")
                print("   - The repository exists on GitHub")
                print("   - You have access to the repository (if private)")
                print("   - The URL format is: https://github.com/username/repo.git")
            elif "Access denied" in error or "permission denied" in error:
                print("❌ Access denied to repository.")
                print(f"   URL: {repo_url}")
                print("   This repository may be private or you may not have permission.")
            elif "Authentication failed" in error or "credentials" in error:
                print("❌ Authentication failed.")
                print(f"   URL: {repo_url}")
                print("   Private repositories may require authentication.")
            else:
                print(f"❌ Error cloning repository: {error}")
            return False
        
        # Analyze code
        repo_analysis = analyzer.analyze_repository(repo_path)
        
        # Perform AI detection
        results = detector.detect_ai_in_repository(repo_analysis)
        
        # Display results
        display_github_results(results)
        
        # Save to file if requested
        if output_file:
            save_results(results, output_file)
            print(f"💾 Results saved to: {output_file}")
        
        # Cleanup
        cloner.cleanup()
    except requests.exceptions.RequestException:
        print(f"❌ Error: LLM is unavailable. Please check your connection and configuration.")
        sys.exit(1)
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Fatal error: {error_msg}")
        
        if verbose:
            traceback.print_exc()
        return False

def analyze_reddit_subreddit(subreddit, limit=50, time_filter='week', output_file=None, verbose=False):
    """Analyze a subreddit for AI-generated posts"""
    setup_logging(verbose)
    
    try:
        logging.info(f"Starting analysis of subreddit: r/{subreddit}")
        
        # Initialize components
        config = Config()
        reddit_client = RedditClient(config)
        llm_client = LLMAPIClient(config)
        github_analyzer = CodeAnalyzer(config)
        reviewer = HarshReviewer(config)
        detector = AIDetector(config, llm_client, reviewer)
        reddit_analyzer = RedditAnalyzer(config, reddit_client, llm_client, github_analyzer, detector)
        
        # Analyze subreddit
        results = reddit_analyzer.analyze_subreddit(subreddit, limit, time_filter)
        
        if results is None:
            print(f"❌ Error: No results returned for subreddit r/{subreddit}")
            return False

        # Display results
        display_reddit_results(results)
        
        # Save to file if requested
        if output_file:
            save_results(results, output_file)
            print(f"💾 Results saved to: {output_file}")
        
        return True
        
    except requests.exceptions.RequestException:
        print(f"❌ Error: LLM is unavailable. Please check your connection and configuration.")
        sys.exit(1)
    except Exception as e:
        error_msg = str(e)
        if "Subreddit" in error_msg and "not found" in error_msg:
            print(f"❌ Subreddit not found or private: {subreddit}")
            print("   Please check the subreddit name and try again.")
        elif "Access denied" in error_msg:
            print(f"❌ Access denied to subreddit: r/{subreddit}")
            print("   The subreddit may be private or your access may be restricted.")
        else:
            print(f"❌ Fatal error: {error_msg}")
        
        if verbose:
            traceback.print_exc()
        return False


def analyze_single_post(post_url_or_id: str, content: str = None, title: str = None, 
                      output_file: str = None, verbose: bool = False) -> bool:
    """
    Analyze a single Reddit post for AI-generated content and GitHub repositories
    """
    try:
        print(f"🔍 Analyzing single Reddit post: {post_url_or_id}")
        
        # Initialize components
        config = Config()
        reddit_client = RedditClient(config)
        llm_client = LLMAPIClient(config)
        github_analyzer = CodeAnalyzer(config)
        reviewer = HarshReviewer(config)
        detector = AIDetector(config, llm_client, reviewer)
        reddit_analyzer = RedditAnalyzer(config, reddit_client, llm_client, github_analyzer, detector)
        
        # Perform analysis
        results = reddit_analyzer.analyze_single_post(post_url_or_id, content, title)
        
        # Display results
        if results.get('success', False):
            print("\n" + "="*60)
            print("📋 SINGLE POST ANALYSIS RESULTS")
            print("="*60)
            
            post_info = results.get('post_info', {})
            post_analysis = results.get('post_analysis', {})
            github_analyses = results.get('github_analyses', [])
            
            print(f"📁 Post: {post_info.get('title', 'unknown')[:60]}...")
            print(f"👤 Author: {post_info.get('author', 'unknown')}")
            print(f"⭐ Score: {post_info.get('score', 0)}")
            print(f"🔗 URL: {post_info.get('permalink', 'unknown')}")
            
            # AI results
            ai_prob = post_analysis.get('overall_ai_probability', 0)
            is_ai = post_analysis.get('is_ai_generated', False)
            
            print(f"\n🎯 AI Detection:")
            print(f"   AI Generated: {'YES ❌' if is_ai else 'NO ✅'}")
            print(f"   Probability: {ai_prob:.1%}")
            
            # GitHub repos
            if github_analyses:
                print(f"\n💻 GitHub Repos Found: {len(github_analyses)}")
                for i, repo in enumerate(github_analyses, 1):
                    print(f"   {i}. {repo['repo_url']} ({repo['ai_probability']:.1%})")
            elif post_info.get('github_repos'):
                print(f"\n🔍 GitHub Repos Mentioned: {len(post_info['github_repos'])}")
            
            # Usefulness
            if 'overall_usefulness_score' in post_analysis:
                usefulness = post_analysis['overall_usefulness_score']
                print(f"\n💬 Usefulness: {usefulness:.1%}")
            
            print("\n✅ Analysis completed successfully!")
        else:
            print(f"❌ Analysis failed: {results.get('error', 'Unknown error')}")
            return False
        
        # Save results
        if output_file:
            try:
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
                print(f"💾 Results saved to: {output_file}")
            except Exception as e:
                print(f"❌ Failed to save results: {str(e)}")
        return True
    except requests.exceptions.RequestException:
        print(f"❌ Error: LLM is unavailable. Please check your connection and configuration.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        if verbose:
            traceback.print_exc()
        return False




def display_github_results(results):
    """Display GitHub analysis results"""
    repo = results['repository']
    ai_detection = results['ai_detection']
    
    print("\n" + "="*60)
    print("📋 REPOSITORY ANALYSIS RESULTS")
    print("="*60)
    
    print(f"📁 Files Analyzed: {repo['files_analyzed']}")
    print(f"📝 Total Lines: {repo['total_lines']}")
    print(f"🤖 Ollama Detected: {'YES ⚠️' if repo['ollama_detected'] else 'NO ✅'}")
    
    print("\n" + "="*60)
    print("🎯 AI DETECTION RESULTS")
    print("="*60)
    
    print(f"📊 Overall AI Probability: {ai_detection['overall_probability']:.1%}")
    print(f"📊 AI-Generated Percentage: {ai_detection['ai_percentage']:.1f}%")
    print(f"📊 Threshold: {ai_detection['threshold']:.1%}")
    print(f"🚨 AI Generated: {'YES ❌' if ai_detection['is_ai_generated'] else 'NO ✅'}")
    
    print("\n" + "="*60)
    print("💬 HARSH REVIEW")
    print("="*60)
    print(results['harsh_review'])
    
    # File-level details
    if results['file_analyses']:
        ai_files = sum(1 for f in results['file_analyses'] if f['is_ai_generated'])
        human_files = sum(1 for f in results['file_analyses'] if f['is_ai_generated'] is False)
        
        print("\n" + "="*60)
        print("📁 FILE ANALYSIS SUMMARY")
        print("="*60)
        print(f"🤖 AI-Generated Files: {ai_files}")
        print(f"👨‍💻 Human Files: {human_files}")

def display_reddit_results(results):
    """Display Reddit analysis results"""
    summary = results['summary']
    
    print("\n" + "="*60)
    print("📋 REDDIT ANALYSIS RESULTS")
    print("="*60)
    
    print(f"📁 Subreddit: r/{results.get('subreddit', 'unknown')}")
    print(f"📝 Time Filter: {results.get('time_filter', 'unknown')}")
    print(f"📊 Posts Analyzed: {summary['posts']['total']}")
    print(f"🔗 GitHub Repos Found: {summary['github_repos']['total']}")
    
    print("\n" + "="*60)
    print("🎯 POST ANALYSIS SUMMARY")
    print("="*60)
    
    print(f"🤖 AI-Generated Posts: {summary['posts']['ai_generated']} ({summary['posts']['ai_percentage']:.1f}%)")
    print(f"📊 Avg AI Probability: {summary['posts']['average_ai_probability']:.1%}")
    print(f"✅ Useful Posts: {summary['posts']['useful']} ({summary['posts']['useful_percentage']:.1f}%)")
    print(f"📊 Avg Usefulness: {summary['posts']['average_usefulness']:.1%}")
    
    print("\n" + "="*60)
    print("💻 GITHUB REPOSITORY ANALYSIS")
    print("="*60)
    
    print(f"🤖 AI-Generated Repos: {summary['github_repos']['ai_generated']} ({summary['github_repos']['ai_percentage']:.1f}%)")
    print(f"📊 Avg AI Probability: {summary['github_repos']['average_ai_probability']:.1%}")
    print(f"🚨 Ollama Repos: {summary['github_repos']['ollama_detected']} ({summary['github_repos']['ollama_percentage']:.1f}%)")

def save_results(results, output_path):
    """Save results to a JSON file"""
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"❌ Failed to save results: {str(e)}")
        raise

def main():
    """Main entry point"""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Execute the appropriate command
        if args.command == 'check':
            success = analyze_github_repository(
                args.target,
                args.output,
                args.verbose
            )
        elif args.command == 'check-reddit':
            success = analyze_reddit_subreddit(
                args.target,
                args.limit,
                args.time_filter,
                args.output,
                args.verbose
            )
        
        elif args.command == 'check-post':
            success = analyze_single_post(
                args.target,
                content=args.content,
                title=args.title,
                output_file=args.output,
                verbose=args.verbose
            )
            sys.exit(0 if success else 1)
    
    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()