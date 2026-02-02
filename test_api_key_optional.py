#!/usr/bin/env python3

"""
Test script to verify that API key is optional for local LLM servers
"""

import sys
import os
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_api_key_optional():
    """Test that the LLM client works without API key"""
    print("🧪 Testing API key optional functionality...")
    
    try:
        # Mock the dotenv import
        sys.modules['dotenv'] = MagicMock()
        sys.modules['python_dotenv'] = MagicMock()
        
        # Mock os.getenv to return empty API key
        with patch('os.getenv') as mock_getenv:
            mock_getenv.side_effect = lambda key, default=None: {
                'LLM_API_BASE_URL': 'http://localhost:8000/v1',
                'LLM_API_KEY': '',  # Empty API key
                'LLM_MODEL': 'devstral-small',
                'AI_DETECTION_THRESHOLD': '0.7',
                'OLLAMA_PENALTY': '-0.5'
            }.get(key, default)
            
            # Import config
            import config
            
            # Test instantiation
            config_obj = config.Config()
            
            print("✅ Config instantiated successfully with empty API key")
            print(f"   LLM API Base URL: {config_obj.llm_api_base_url}")
            print(f"   LLM API Key: '{config_obj.llm_api_key}' (empty)")
            print(f"   LLM Model: {config_obj.llm_model}")
            
            # Test LLM client headers
            from llm_client import LLMAPIClient
            
            llm_client = LLMAPIClient(config_obj)
            
            # Mock the session.post to capture headers
            with patch.object(llm_client.session, 'post') as mock_post:
                mock_response = MagicMock()
                mock_response.json.return_value = {
                    'choices': [{
                        'message': {
                            'content': '{"is_ai_generated": false, "probability": 0.2, "confidence": 0.8, "reasoning": "test"}'
                        }
                    }]
                }
                mock_response.raise_for_status.return_value = None
                mock_post.return_value = mock_response
                
                # Call detect_ai_generated
                try:
                    result = llm_client.detect_ai_generated("test content", {}, "text")
                    
                    # Check that post was called
                    assert mock_post.called, "POST method should have been called"
                    
                    # Get the headers that were used
                    call_args = mock_post.call_args
                    headers = call_args[1]['headers']
                    
                    print("✅ LLM API call successful without API key")
                    print(f"   Headers sent: {headers}")
                    
                    # Verify no Authorization header
                    if 'Authorization' not in headers:
                        print("✅ No Authorization header sent (correct for local servers)")
                    else:
                        print("❌ Authorization header sent when API key is empty")
                        return False
                    
                    return True
                    
                except Exception as e:
                    print(f"❌ LLM API call failed: {str(e)}")
                    return False
                    
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the API key optional test"""
    print("🚀 Slop-the-slop - API Key Optional Test")
    print("=" * 50)
    
    success = test_api_key_optional()
    
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    
    if success:
        print("🎉 API key optional functionality works correctly!")
        print("\n✅ The tool can work with local LLM servers without authentication")
        print("✅ No API key required for llama.cpp and similar local servers")
        return 0
    else:
        print("❌ API key optional functionality test failed")
        return 1

if __name__ == '__main__':
    sys.exit(main())