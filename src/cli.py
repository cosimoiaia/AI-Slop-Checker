import click
import logging
import json
import sys
from pathlib import Path
from .config import Config
from .github_cloner import GitHubCloner
from .code_analyzer import CodeAnalyzer
from .llm_client import LLMAPIClient
from .detector import AIDetector
from .reviewer import HarshReviewer
from .reddit_client import RedditClient
from .reddit_analyzer import RedditAnalyzer

@click.group()
@click.version_option(version='0.1.0')
def cli():
    """Slop-the-slop - Detect AI-generated code in GitHub repositories"""
    pass

@cli.command()
@click.argument('repo_url')
@click.option('--output', '-o', type=click.Path(), help='Output file for results (JSON format)')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--no-cleanup', is_flag=True, help='Keep temporary files for debugging')
def check(repo_url, output, verbose, no_cleanup):
    """Check a GitHub repository for AI-generated code"""
    
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Initialize components
        config = Config()
        
        if verbose:
            click.echo(f"Using LLM API at: {config.llm_api_base_url}")
            click.echo(f"Model: {config.llm_model}")
            click.echo(f"AI Detection Threshold: {config.ai_detection_threshold}")
        
        # Clone repository
        cloner = GitHubCloner(None if no_cleanup else None)
        repo_path, error = cloner.clone_repository(repo_url)
        
        if error:
            click.echo(f"❌ Error cloning repository: {error}", err=True)
            sys.exit(1)
            
        click.echo(f"✅ Successfully cloned repository to: {repo_path}")
        
        # Analyze code
        analyzer = CodeAnalyzer(config)
        repo_analysis = analyzer.analyze_repository(repo_path)
        
        click.echo(f"📊 Analyzed {repo_analysis['stats']['code_files']} code files")
        click.echo(f"📊 Found {repo_analysis['stats']['total_lines']} lines of code")
        
        if repo_analysis['stats']['ollama_detected']:
            click.echo("⚠️  Ollama usage detected - automatic penalty will be applied")
        
        # Set up LLM client and detector
        llm_client = LLMAPIClient(config)
        reviewer = HarshReviewer(config)
        detector = AIDetector(config, llm_client, reviewer)
        
        # Perform AI detection
        click.echo("🔍 Analyzing files for AI-generated content...")
        results = detector.detect_ai_in_repository(repo_analysis)
        
        # Display results
        _display_results(results)
        
        # Save to file if requested
        if output:
            _save_results(results, output)
            click.echo(f"💾 Results saved to: {output}")
        
        # Cleanup
        if not no_cleanup:
            cloner.cleanup()
        
    except Exception as e:
        click.echo(f"❌ Fatal error: {str(e)}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

@cli.command()
@click.argument('subreddit')
@click.option('--limit', '-l', type=int, default=50, help='Maximum number of posts to analyze')
@click.option('--time-filter', '-t', type=click.Choice(['hour', 'day', 'week', 'month', 'year', 'all']), default='week', help='Time filter for posts')
@click.option('--output', '-o', type=click.Path(), help='Output file for results (JSON format)')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def check_reddit(subreddit, limit, time_filter, output, verbose):
    """Check a subreddit for AI-generated posts and GitHub repositories"""
    
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Initialize components
        config = Config()
        
        if verbose:
            click.echo(f"Using LLM API at: {config.llm_api_base_url}")
            click.echo(f"Model: {config.llm_model}")
            click.echo(f"AI Detection Threshold: {config.ai_detection_threshold}")
        
        # Initialize Reddit components
        reddit_client = RedditClient(config)
        llm_client = LLMAPIClient(config)
        github_analyzer = CodeAnalyzer(config)
        detector = AIDetector(config, llm_client, HarshReviewer(config))
        reddit_analyzer = RedditAnalyzer(config, reddit_client, llm_client, github_analyzer, detector)
        
        click.echo(f"🔍 Analyzing r/{subreddit} for AI-generated content...")
        
        # Perform Reddit analysis
        results = reddit_analyzer.analyze_subreddit(subreddit, limit, time_filter)
        
        # Display results
        _display_reddit_results(results)
        
        # Save to file if requested
        if output:
            _save_results(results, output)
            click.echo(f"💾 Results saved to: {output}")
        
    except Exception as e:
        click.echo(f"❌ Fatal error: {str(e)}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

@cli.command()
@click.argument('post_url_or_id')
@click.option('--content', '-c', help='Optional post content (if not fetching from Reddit)')
@click.option('--title', '-t', help='Optional post title (if not fetching from Reddit)')
@click.option('--output', '-o', type=click.Path(), help='Output file for results (JSON format)')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def check_reddit_post(post_url_or_id, content, title, output, verbose):
    """Check a single Reddit post for AI-generated content and GitHub repositories"""
    
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Initialize components
        config = Config()
        
        if verbose:
            click.echo(f"Using LLM API at: {config.llm_api_base_url}")
            click.echo(f"Model: {config.llm_model}")
            click.echo(f"AI Detection Threshold: {config.ai_detection_threshold}")
        
        # Initialize Reddit components
        reddit_client = RedditClient(config)
        llm_client = LLMAPIClient(config)
        github_analyzer = CodeAnalyzer(config)
        detector = AIDetector(config, llm_client, HarshReviewer(config))
        reddit_analyzer = RedditAnalyzer(config, reddit_client, llm_client, github_analyzer, detector)
        
        click.echo(f"🔍 Analyzing Reddit post: {post_url_or_id}")
        
        # Perform single post analysis
        results = reddit_analyzer.analyze_single_post(post_url_or_id, content, title)
        
        # Display results
        _display_single_post_results(results)
        
        # Save to file if requested
        if output:
            _save_results(results, output)
            click.echo(f"💾 Results saved to: {output}")
        
    except Exception as e:
        click.echo(f"❌ Fatal error: {str(e)}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)

@cli.command()
def version():
    """Show version information"""
    click.echo("Slop-the-slop v0.1.0")
    click.echo("Detect AI-generated code with harsh, uncompromising standards")

def _display_single_post_results(results: dict):
    """Display single post analysis results in a user-friendly format"""
    
    if not results.get('success', False):
        click.echo(f"❌ Analysis failed: {results.get('error', 'Unknown error')}")
        return
    
    post_info = results.get('post_info', {})
    post_analysis = results.get('post_analysis', {})
    github_analyses = results.get('github_analyses', [])
    
    # Post information
    click.echo("\n" + "="*60)
    click.echo("📋 SINGLE POST ANALYSIS RESULTS")
    click.echo("="*60)
    
    click.echo(f"📁 Post ID: {post_info.get('id', 'unknown')}")
    click.echo(f"📝 Title: {post_info.get('title', 'unknown')[:80]}...")
    click.echo(f"👤 Author: {post_info.get('author', 'unknown')}")
    click.echo(f"⭐ Score: {post_info.get('score', 0)}")
    click.echo(f"🕒 Age: {_format_post_age(post_info.get('created_utc'))}")
    click.echo(f"🔗 URL: {post_info.get('permalink', 'unknown')}")
    
    # AI analysis results
    click.echo("\n" + "="*60)
    click.echo("🎯 AI DETECTION RESULTS")
    click.echo("="*60)
    
    ai_prob = post_analysis.get('overall_ai_probability', 0)
    is_ai = post_analysis.get('is_ai_generated', False)
    
    click.echo(f"🤖 AI Generated: {'YES ❌' if is_ai else 'NO ✅'}")
    click.echo(f"📊 AI Probability: {ai_prob:.1%}")
    click.echo(f"📊 Confidence: {post_analysis.get('confidence', 0):.1%}")
    
    # Title analysis
    if 'title_analysis' in post_analysis:
        title_ai = post_analysis['title_analysis'].get('is_ai_generated', False)
        title_prob = post_analysis['title_analysis'].get('probability', 0)
        click.echo(f"\n📰 Title Analysis:")
        click.echo(f"   AI Generated: {'YES' if title_ai else 'NO'}")
        click.echo(f"   Probability: {title_prob:.1%}")
    
    # Text analysis
    if 'text_analysis' in post_analysis:
        text_ai = post_analysis['text_analysis'].get('is_ai_generated', False)
        text_prob = post_analysis['text_analysis'].get('probability', 0)
        click.echo(f"\n📄 Text Analysis:")
        click.echo(f"   AI Generated: {'YES' if text_ai else 'NO'}")
        click.echo(f"   Probability: {text_prob:.1%}")
    
    # GitHub repositories
    if github_analyses:
        click.echo("\n" + "="*60)
        click.echo("💻 GITHUB REPOSITORIES FOUND")
        click.echo("="*60)
        
        for i, repo in enumerate(github_analyses, 1):
            click.echo(f"{i}. {repo['repo_url']}")
            click.echo(f"   AI Probability: {repo['ai_probability']:.1%}")
            click.echo(f"   Ollama Detected: {'YES ⚠️' if repo['ollama_detected'] else 'NO ✅'}")
    elif post_info.get('github_repos'):
        click.echo("\n" + "="*60)
        click.echo("🔍 GITHUB REPOSITORIES MENTIONED (Not analyzed)")
        click.echo("="*60)
        
        for i, repo_url in enumerate(post_info['github_repos'], 1):
            click.echo(f"{i}. {repo_url}")
    
    # Usefulness score
    if 'overall_usefulness_score' in post_analysis:
        usefulness = post_analysis['overall_usefulness_score']
        click.echo("\n" + "="*60)
        click.echo("💬 USEFULNESS ASSESSMENT")
        click.echo("="*60)
        click.echo(f"📊 Usefulness Score: {usefulness:.1%}")
        click.echo(f"👍 Useful: {'YES' if usefulness >= 0.5 else 'NO'}")
    
    # Harsh review
    if 'title_analysis' in post_analysis and 'reasoning' in post_analysis['title_analysis']:
        click.echo("\n" + "="*60)
        click.echo("💭 AI DETECTION REASONING")
        click.echo("="*60)
        reasoning = post_analysis['title_analysis']['reasoning']
        click.echo(f"{reasoning[:500]}...")

def _display_results(results: dict):
    """Display the analysis results in a user-friendly format"""
    
    # Repository info
    click.echo("\n" + "="*60)
    click.echo("📋 REPOSITORY ANALYSIS RESULTS")
    click.echo("="*60)
    
    repo = results['repository']
    ai_detection = results['ai_detection']
    
    click.echo(f"📁 Files Analyzed: {repo['files_analyzed']}")
    click.echo(f"📝 Total Lines: {repo['total_lines']}")
    click.echo(f"🤖 Ollama Detected: {'YES ⚠️' if repo['ollama_detected'] else 'NO ✅'}")
    
    click.echo("\n" + "="*60)
    click.echo("🎯 AI DETECTION RESULTS")
    click.echo("="*60)
    
    click.echo(f"📊 Overall AI Probability: {ai_detection['overall_probability']:.1%}")
    click.echo(f"📊 AI-Generated Percentage: {ai_detection['ai_percentage']:.1f}%")
    click.echo(f"📊 Threshold: {ai_detection['threshold']:.1%}")
    click.echo(f"🚨 AI Generated: {'YES ❌' if ai_detection['is_ai_generated'] else 'NO ✅'}")
    
    click.echo("\n" + "="*60)
    click.echo("💬 HARSH REVIEW")
    click.echo("="*60)
    click.echo(results['harsh_review'])
    
    # File-level details (summary)
    if results['file_analyses']:
        ai_files = sum(1 for f in results['file_analyses'] if f['is_ai_generated'])
        human_files = sum(1 for f in results['file_analyses'] if f['is_ai_generated'] is False)
        
        click.echo("\n" + "="*60)
        click.echo("📁 FILE ANALYSIS SUMMARY")
        click.echo("="*60)
        click.echo(f"🤖 AI-Generated Files: {ai_files}")
        click.echo(f"👨‍💻 Human Files: {human_files}")
        
        # Show top 3 most AI-like files
        ai_files_sorted = sorted(
            [f for f in results['file_analyses'] if f['ai_probability'] is not None],
            key=lambda x: x['ai_probability'], 
            reverse=True
        )[:3]
        
        if ai_files_sorted:
            click.echo("\n🔝 Top AI-Generated Files:")
            for i, file in enumerate(ai_files_sorted, 1):
                click.echo(f"  {i}. {file['file_path']} - {file['ai_probability']:.1%} probability")

def _display_reddit_results(results: dict):
    """Display Reddit analysis results in a user-friendly format"""
    
    # Summary info
    click.echo("\n" + "="*60)
    click.echo("📋 REDDIT ANALYSIS RESULTS")
    click.echo("="*60)
    
    summary = results['summary']
    
    click.echo(f"📁 Subreddit: r/{results['subreddit']}")
    click.echo(f"📝 Time Filter: {results['time_filter']}")
    click.echo(f"📊 Posts Analyzed: {summary['posts']['total']}")
    click.echo(f"🔗 GitHub Repos Found: {summary['github_repos']['total']}")
    
    click.echo("\n" + "="*60)
    click.echo("🎯 POST ANALYSIS SUMMARY")
    click.echo("="*60)
    
    click.echo(f"🤖 AI-Generated Posts: {summary['posts']['ai_generated']} ({summary['posts']['ai_percentage']:.1f}%)")
    click.echo(f"📊 Avg AI Probability: {summary['posts']['average_ai_probability']:.1%}")
    click.echo(f"✅ Useful Posts: {summary['posts']['useful']} ({summary['posts']['useful_percentage']:.1f}%)")
    click.echo(f"📊 Avg Usefulness: {summary['posts']['average_usefulness']:.1%}")
    
    click.echo("\n" + "="*60)
    click.echo("💻 GITHUB REPOSITORY ANALYSIS")
    click.echo("="*60)
    
    click.echo(f"🤖 AI-Generated Repos: {summary['github_repos']['ai_generated']} ({summary['github_repos']['ai_percentage']:.1f}%)")
    click.echo(f"📊 Avg AI Probability: {summary['github_repos']['average_ai_probability']:.1%}")
    click.echo(f"🚨 Ollama Repos: {summary['github_repos']['ollama_detected']} ({summary['github_repos']['ollama_percentage']:.1f}%)")
    
    # Show top AI posts
    if results['post_analyses']:
        ai_posts = [p for p in results['post_analyses'] 
                   if p.get('is_ai_generated', False) and 'overall_ai_probability' in p]
        
        if ai_posts:
            ai_posts_sorted = sorted(ai_posts, key=lambda x: x['overall_ai_probability'], reverse=True)[:3]
            
            click.echo("\n🔝 Top AI-Generated Posts:")
            for i, post in enumerate(ai_posts_sorted, 1):
                click.echo(f"  {i}. {post['title'][:60]}... - {post['overall_ai_probability']:.1%} probability")
                click.echo(f"     🔗 {post['permalink']}")
    
    # Show top GitHub repos
    if results['github_analyses']:
        ai_repos = [r for r in results['github_analyses'] if r.get('is_ai_generated', False)]
        
        if ai_repos:
            ai_repos_sorted = sorted(ai_repos, key=lambda x: x['ai_probability'], reverse=True)[:3]
            
            click.echo("\n🔝 Top AI-Generated GitHub Repos:")
            for i, repo in enumerate(ai_repos_sorted, 1):
                click.echo(f"  {i}. {repo['repo_url']} - {repo['ai_probability']:.1%} probability")
                if repo['ollama_detected']:
                    click.echo(f"     ⚠️  OLLAMA DETECTED - Automatic penalty applied")

def _format_post_age(created_utc: float) -> str:
    """Format post age in human-readable format"""
    try:
        import time
        from datetime import datetime
        
        age_seconds = time.time() - created_utc
        
        if age_seconds < 60:
            return f"{int(age_seconds)} seconds ago"
        elif age_seconds < 3600:
            return f"{int(age_seconds/60)} minutes ago"
        elif age_seconds < 86400:
            return f"{int(age_seconds/3600)} hours ago"
        else:
            return f"{int(age_seconds/86400)} days ago"
            
    except Exception:
        return "unknown age"

def _save_results(results: dict, output_path: str):
    """Save results to a JSON file"""
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
    except Exception as e:
        click.echo(f"❌ Failed to save results: {str(e)}", err=True)
        raise

if __name__ == '__main__':
    cli()