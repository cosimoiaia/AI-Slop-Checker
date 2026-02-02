#!/usr/bin/env python3

"""
Basic test script to verify the AI Slop Checker structure
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test that all modules can be imported"""
    print("🧪 Testing module imports...")
    
    try:
        # Test basic Python imports (should work)
        import logging
        import json
        from typing import Dict, Any
        print("✅ Basic Python imports work")
        
        # Test our module structure
        try:
            # Test config module structure
            import config
            print("✅ Config module structure OK")
            
            # Test other modules
            import github_cloner
            print("✅ GitHub cloner module structure OK")
            
            import code_analyzer
            print("✅ Code analyzer module structure OK")
            
            import llm_client
            print("✅ LLM client module structure OK")
            
            import detector
            print("✅ Detector module structure OK")
            
            import reviewer
            print("✅ Reviewer module structure OK")
            
            import cli
            print("✅ CLI module structure OK")
            
            import slop_the_slop
            print("✅ Main module structure OK")
            
            return True
            
        except ImportError as e:
            print(f"❌ Module import failed: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_config_class():
    """Test that Config class can be instantiated (without dependencies)"""
    print("\n🧪 Testing Config class...")
    
    try:
        # Mock the dotenv import
        import sys
        from unittest.mock import MagicMock
        
        # Create mock modules
        sys.modules['dotenv'] = MagicMock()
        sys.modules['python_dotenv'] = MagicMock()
        
        # Now import config
        import config
        
        # Test instantiation
        config_obj = config.Config()
        print("✅ Config class instantiated successfully")
        print(f"   LLM Model: {config_obj.llm_model}")
        print(f"   AI Threshold: {config_obj.ai_detection_threshold}")
        print(f"   Ollama Penalty: {config_obj.ollama_penalty}")
        
        return True
        
    except Exception as e:
        print(f"❌ Config test failed: {e}")
        return False

def test_file_structure():
    """Test that all expected files exist"""
    print("\n🧪 Testing file structure...")
    
    expected_files = [
        'src/config.py',
        'src/github_cloner.py', 
        'src/code_analyzer.py',
        'src/llm_client.py',
        'src/detector.py',
        'src/reviewer.py',
        'src/cli.py',
        'src/slop_the_slop.py',
        'src/__init__.py',
        'requirements.txt',
        'setup.py',
        '.env.example',
        'README.md'
    ]
    
    base_dir = os.path.dirname(__file__)
    all_exist = True
    
    for file_path in expected_files:
        full_path = os.path.join(base_dir, file_path)
        if os.path.exists(full_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - MISSING")
            all_exist = False
    
    return all_exist

def main():
    """Run all tests"""
    print("🚀 Slop-the-slop - Basic Structure Test")
    print("=" * 50)
    
    results = []
    
    # Run tests
    results.append(test_file_structure())
    results.append(test_imports())
    results.append(test_config_class())
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All basic structure tests passed!")
        print("\n📋 Next steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Set up .env file from .env.example")
        print("3. Start your LLM API server")
        print("4. Run: python -m slop_the_slop check <repo_url>")
        return 0
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return 1

if __name__ == '__main__':
    sys.exit(main())