# 🚨 Slop-the-slop

**Detect AI-generated code in GitHub repositories and Reddit posts with harsh, uncompromising standards.**

**WARNING: It is AI Slop by itself. "I used the slop to destroy the slop".**

## 🎯 Purpose

Slop-the-slop analyzes GitHub repositories **and Reddit posts** to determine if the content is AI-generated, provides probability scores, and delivers brutally honest reviews based on exceptionally high standards. 

## 🚀 Features

### 🔧 GitHub Repository Analysis
- **AI Detection**: Uses LLM (via OpenAI-compatible API) to detect AI-generated code
- **Probability Scoring**: Provides likelihood percentages for AI generation
- **Harsh Reviews**: Blunt, uncompromising assessments with automatic Ollama penalties
- **Comprehensive Analysis**: File-by-file breakdown with detailed reasoning
- **Local LLM Support**: Works with llama.cpp and other OpenAI-compatible APIs

### 📰 Reddit Post Analysis (NEW!)
- **Reddit Integration**: Fetch and analyze posts from any subreddit
- **GitHub URL Detection**: Automatically find and analyze GitHub repos mentioned in posts
- **Text AI Detection**: Analyze both post titles and text content for AI generation
- **Usefulness Scoring**: Evaluate how useful/valuable the content actually is
- **Integrated Analysis**: Full Slop-the-slop analysis on any GitHub repos found
- **Comprehensive Reporting**: Detailed breakdown of AI-generated posts and repos

## 🔧 Requirements

- Python 3.8+
- Git
- OpenAI-compatible LLM API (local or remote)

### 🤖 Local LLM Setup (Recommended)

For best results with local inference:

```bash
# Install llama.cpp
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp
make

# Download a model (e.g., Devstral-Small)
# Place the model file in the llama.cpp directory

# Start the API server
./server -m devstral-small.gguf --host 0.0.0.0 --port 8000
```

**No API key needed** for local servers! The tool will work without authentication.

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/your-repo/slop-the-slop.git
cd slop-the-slop

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install .
```

## 🚀 Usage

### 📋 Simple: Standalone Script (No Installation Required)

```bash
cd slop_the_slop
python3 slop_the_slop_standalone.py --help
```

### ✅ Option 1: Install as package
```bash
cd slop_the_slop
pip install -e .
slop-the-slop --help
```

### ✅ Option 2: Run as module
```bash
cd slop_the_slop
PYTHONPATH=src python -m slop_the_slop.slop_the_slop --help
```

### GitHub Repository Analysis

```bash
# Standalone
python3 slop_the_slop_standalone.py check https://github.com/username/repo.git

# After installation
slop-the-slop check https://github.com/username/repo.git

# As module
PYTHONPATH=src python -m slop_the_slop.slop_the_slop check https://github.com/username/repo.git
```

### Reddit Subreddit Analysis (NEW!)

```bash
# Analyze a subreddit for AI-generated posts
python3 slop_the_slop_standalone.py check-reddit LocalLLaMA

# With options
python3 slop_the_slop_standalone.py check-reddit LocalLLaMA --limit 100 --time-filter week

# Save results to file
python3 slop_the_slop_standalone.py check-reddit LocalLLaMA --output reddit_results.json

# Verbose logging
python3 slop_the_slop_standalone.py check-reddit LocalLLaMA --verbose

# After installation
slop-the-slop check-reddit LocalLLaMA --limit 100 --time-filter week
```

### 🌐 Web Interface (NEW!)

A clean, responsive web interface is now available for visual analysis of Reddit posts and GitHub repositories.

```bash
# Navigate to the web directory
cd web

# Start the Flask server
python server.py

# The web interface will be available at http://127.0.0.1:5000
```

**Features:**
- Single-page application with real-time analysis
- Configuration panel for API settings
- URL analysis for Reddit posts and GitHub repositories
- Subreddit analysis with batch processing
- Visual result cards with AI detection scores

For detailed documentation, see [`web/README.md`](web/README.md).

### As module (alternative)

```bash
# GitHub analysis
PYTHONPATH=src python -m slop_the_slop.slop_the_slop check https://github.com/username/repo.git

# Reddit analysis
PYTHONPATH=src python -m slop_the_slop.slop_the_slop check-reddit LocalLLaMA
```

### Advanced Options (GitHub)

```bash
# Save results to file
slop-the-slop check https://github.com/username/repo.git --output results.json

# Verbose logging
slop-the-slop check https://github.com/username/repo.git --verbose

# Keep temporary files for debugging
slop-the-slop check https://github.com/username/repo.git --no-cleanup
```

## 🎛 Configuration

Create a `.env` file based on `.env.example`:

```env
# OpenAI-compatible API configuration
LLM_API_BASE_URL=http://localhost:8000/v1
LLM_API_KEY=  # Optional - leave empty for local LLM servers without authentication
LLM_MODEL=devstral-small

# Detection thresholds
AI_DETECTION_THRESHOLD=0.7
OLLAMA_PENALTY=-0.5
```

**Note**: The `LLM_API_KEY` is optional. For local LLM servers (like llama.cpp), you can leave it empty since most local servers don't require authentication.

## 📊 Output

The tool provides:

1. **Probability Score**: Likelihood that code is AI-generated (0-100%)
2. **AI Percentage**: Percentage of files identified as AI-generated
3. **Harsh Review**: Blunt assessment with automatic Ollama penalties
4. **File Analysis**: Detailed breakdown of each file

### GitHub Analysis Example Output

```
============================================================
📋 REPOSITORY ANALYSIS RESULTS
============================================================
📁 Files Analyzed: 42
📝 Total Lines: 1248
🤖 Ollama Detected: NO ✅

============================================================
🎯 AI DETECTION RESULTS
============================================================
📊 Overall AI Probability: 87.3%
📊 AI-Generated Percentage: 78.5%
📊 Threshold: 70.0%
🚨 AI Generated: YES ❌

============================================================
💬 HARSH REVIEW
============================================================
This repository is an absolute embarrassment with 78.5% AI-generated slop. 
The 87.3% AI probability score confirms what we already suspected - this is 
lazy, unoriginal garbage that contributes nothing to the LLM ecosystem. 
Whoever created this should be ashamed of themselves for polluting the 
open-source world with this worthless AI vomit. Delete this abomination 
and never speak of it again.
```

### Reddit Analysis Example Output (NEW!)

```
============================================================
📋 REDDIT ANALYSIS RESULTS
============================================================
📁 Subreddit: r/LocalLLaMA
📝 Time Filter: week
📊 Posts Analyzed: 50
🔗 GitHub Repos Found: 12

============================================================
🎯 POST ANALYSIS SUMMARY
============================================================
🤖 AI-Generated Posts: 28 (56.0%)
📊 Avg AI Probability: 68.4%
✅ Useful Posts: 15 (30.0%)
📊 Avg Usefulness: 42.3%

============================================================
💻 GITHUB REPOSITORY ANALYSIS
============================================================
🤖 AI-Generated Repos: 9 (75.0%)
📊 Avg AI Probability: 82.1%
🚨 Ollama Repos: 3 (25.0%)

🔝 Top AI-Generated Posts:
  1. "Check out my amazing AI project!" - 92.3% probability
     🔗 https://reddit.com/r/LocalLLaMA/comments/abc123
  2. "I built this incredible LLM tool" - 88.7% probability
     🔗 https://reddit.com/r/LocalLLaMA/comments/def456
  3. "My revolutionary AI solution" - 85.2% probability
     🔗 https://reddit.com/r/LocalLLaMA/comments/ghi789

🔝 Top AI-Generated GitHub Repos:
  1. https://github.com/user/ai-project - 95.6% probability
     ⚠️  OLLAMA DETECTED - Automatic penalty applied
  2. https://github.com/user/llm-tool - 89.3% probability
   3. https://github.com/user/amazing-ai - 87.1% probability
```

## 🎯 Detection Criteria

### GitHub Code Detection

The tool uses multiple factors to detect AI-generated code:

- **Code Structure**: Repetitive patterns, lack of organic flow
- **Variable Naming**: Generic or overly descriptive names
- **Comment Quality**: Redundant or irrelevant comments
- **Error Handling**: Overly verbose or missing error handling
- **Algorithm Efficiency**: Naive implementations vs. optimized solutions
- **Domain Knowledge**: Lack of domain-specific insights

### Reddit Post Detection (NEW!)

For Reddit posts, the tool analyzes:

- **Writing Style**: Coherence, vocabulary diversity, logical flow
- **Authenticity**: Emotional tone, personal experiences, unique perspectives
- **Content Quality**: Repetition, redundancy, generic statements
- **Domain Knowledge**: Specific insights vs. vague generalities
- **Usefulness**: Practical value, actionable information, real-world applicability
- **AI Patterns**: Characteristic AI-generated phrasing and structure

### Usefulness Scoring

Posts are evaluated for usefulness based on:

- **Practical Value**: Does it provide actionable information?
- **Originality**: Does it contain unique insights or just regurgitate common knowledge?
- **Depth**: Does it demonstrate deep understanding or just surface-level awareness?
- **Relevance**: Is the content relevant to the subreddit's purpose?
- **Impact**: Could this content actually help someone solve a problem?

## ⚠️ Ollama Policy

**Projects using Ollama receive automatic extreme negative reviews.**

Ollama is considered the "training wheels" of LLM development. Any project that relies on Ollama demonstrates a lack of understanding of real LLM infrastructure needs.

## 🔍 Supported Languages

- Python (.py)
- JavaScript/TypeScript (.js, .ts)
- Java (.java)
- C/C++ (.c, .cpp)
- C# (.cs)
- Go (.go)
- Ruby (.rb)
- PHP (.php)
- Swift (.swift)
- Kotlin (.kt)
- Rust (.rs)
- Shell (.sh)
- Perl (.pl)
- Lua (.lua)

## 📈 Performance Considerations

- Files larger than 100KB are skipped by default
- Analysis time depends on repository size and LLM response speed
- Local LLM APIs (llama.cpp) are recommended for best performance

## 🛡 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please open issues and pull requests for:
- Bug fixes
- New language support
- Improved detection algorithms
- Better harsh review templates

## 📋 Roadmap

- [ ] Support for private repositories
- [ ] Batch analysis of multiple repositories
- [x] Web interface for visual analysis
- [ ] Historical tracking and comparison
- [ ] Integration with CI/CD pipelines
