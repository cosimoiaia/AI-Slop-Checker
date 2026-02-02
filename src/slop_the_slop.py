"""
Main entry point for Slop-the-slop
"""

import sys
import os

# Add src directory to path to enable imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the CLI
try:
    from cli import cli
except ImportError:
    # Fallback for when running as module
    from .cli import cli

if __name__ == '__main__':
    cli()