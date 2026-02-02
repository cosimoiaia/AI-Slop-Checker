# 🚨 AI Slop Checker - Web Interface

A clean, responsive web interface for the AI content detection tool that analyzes Reddit posts and GitHub repositories.

## Features

- **Single-page application** - All functionality in one HTML file with embedded CSS and JavaScript
- **Configuration panel** - Manage API endpoints, model identifiers, and custom analysis prompts
- **URL Analysis** - Analyze Reddit posts and GitHub repositories directly
- **Subreddit Analysis** - Analyze multiple posts from a subreddit
- **Responsive design** - Works on desktop and mobile devices
- **Real-time feedback** - Loading states and clear error messages
- **Result visualization** - AI detection scores with visual indicators

## Files

- [`index.html`](index.html) - Main single-page application
- [`style.css`](style.css) - Responsive, minimalist styling
- [`app.js`](app.js) - JavaScript for configuration management, API calls, and UI state management
- [`server.py`](server.py) - Flask backend API server

## Installation

### Prerequisites

- Python 3.8+
- Flask
- Flask-CORS
- Git (for GitHub repository analysis)

### Install Dependencies

```bash
pip install flask flask-cors
```

## Usage

### Starting the Server

Navigate to the web directory and run the server:

```bash
cd web
python server.py
```

By default, the server runs on `http://127.0.0.1:5000`.

### Command-line Options

```bash
python server.py --help
```

Options:
- `--host`: Host to bind to (default: `127.0.0.1`)
- `--port`: Port to bind to (default: `5000`)
- `--debug`: Enable debug mode

Example:
```bash
python server.py --host 0.0.0.0 --port 8080
```

### Accessing the Web Interface

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

## Configuration

### Using the Configuration Panel

1. Click the gear icon (⚙️) in the top-right corner
2. Configure the following settings:
   - **LLM API Base URL**: The base URL for your LLM API endpoint (e.g., `http://localhost:8000/v1`)
   - **API Key**: Optional API key for your LLM service (leave empty for local servers)
   - **Model Identifier**: The model to use for AI detection (e.g., `devstral-small`)
   - **AI Detection Threshold**: Probability threshold (0.0 - 1.0) for AI detection (default: 0.7)
   - **Custom Analysis Prompt**: Optional custom prompt to override the default analysis prompt
3. Click "Save Configuration" to save your settings

Configuration is saved to your browser's localStorage and persists between sessions.

### Environment Variables

You can also configure the tool using environment variables (see the main project's [`.env.example`](../.env.example) file):

- `LLM_API_BASE_URL`: LLM API base URL
- `LLM_API_KEY`: Optional API key
- `LLM_MODEL`: Model identifier
- `AI_DETECTION_THRESHOLD`: AI detection threshold

## Analyzing Content

### URL Analysis

1. Click the "URL Analysis" tab
2. Enter a Reddit post URL or GitHub repository URL
3. Click "Analyze URL"
4. View the results in the results section

Supported URL formats:
- Reddit: `https://reddit.com/r/subreddit/comments/post_id/...`
- GitHub: `https://github.com/username/repository`

### Subreddit Analysis

1. Click the "Subreddit Analysis" tab
2. Enter a subreddit name (e.g., `programming`, `learnpython`)
3. Set the number of posts to analyze (1-100)
4. Choose a time filter (Last Hour, Last 24 Hours, Last Week, etc.)
5. Click "Analyze Subreddit"
6. View the summary and individual post results

## Understanding Results

### Result Cards

Each result card shows:
- **Title/URL**: The content being analyzed
- **AI Badge**: Indicates if content is AI-generated or human-written
- **Score Bar**: Visual representation of AI probability
- **Details**: Author, score, files analyzed, and reasoning

### Score Interpretation

- **High (70%+)**: Likely AI-generated
- **Medium (40-70%)**: Mixed or uncertain
- **Low (<40%)**: Likely human-written

### Summary Cards (Subreddit Analysis)

- **Posts Analyzed**: Total number of posts analyzed
- **AI Generated**: Percentage of posts flagged as AI-generated
- **GitHub Repos**: Number of repositories found and analyzed
- **Repos AI Generated**: Percentage of repositories flagged as AI-generated

## API Endpoints

The server exposes the following REST API endpoints:

### `GET /api/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "analyzer_initialized": true
}
```

### `POST /api/analyze/url`

Analyze a single URL (Reddit post or GitHub repository).

**Request:**
```json
{
  "url": "https://reddit.com/r/programming/comments/...",
  "config": {
    "apiBaseUrl": "http://localhost:8000/v1",
    "apiKey": "",
    "modelId": "devstral-small",
    "detectionThreshold": 0.7,
    "customPrompt": ""
  }
}
```

**Response:**
```json
{
  "type": "url",
  "post_analysis": { ... },
  "github_analyses": [ ... ],
  "metadata": { ... }
}
```

### `POST /api/analyze/subreddit`

Analyze a subreddit for AI-generated content.

**Request:**
```json
{
  "subreddit": "programming",
  "limit": 10,
  "time_filter": "week",
  "config": { ... }
}
```

**Response:**
```json
{
  "type": "subreddit",
  "subreddit": "programming",
  "time_filter": "week",
  "posts_analyzed": 10,
  "github_repos_found": 3,
  "summary": { ... },
  "post_analyses": [ ... ],
  "github_analyses": [ ... ],
  "metadata": { ... }
}
```

## Troubleshooting

### Server Won't Start

- Ensure Flask and Flask-CORS are installed
- Check that port 5000 is not already in use
- Try running with `--debug` flag for more detailed error messages

### Connection Status Shows "Disconnected"

- Verify the server is running
- Check the browser console for errors
- Ensure CORS is properly configured (Flask-CORS is included)

### Analysis Fails

- Verify your LLM API is accessible
- Check the API base URL and model identifier in configuration
- Ensure you have a stable internet connection
- Check the server logs for detailed error messages

### GitHub Repository Analysis Fails

- Ensure Git is installed and accessible
- Verify the repository URL is correct and public
- Check that you have sufficient disk space for cloning repositories

## Development

### Project Structure

```
web/
├── index.html      # Main HTML page
├── style.css       # Styling
├── app.js          # Frontend JavaScript
├── server.py       # Flask backend
└── README.md       # This file
```

### Modifying the Interface

- **HTML**: Edit [`index.html`](index.html) for structure
- **CSS**: Edit [`style.css`](style.css) for styling
- **JavaScript**: Edit [`app.js`](app.js) for frontend logic
- **Backend**: Edit [`server.py`](server.py) for API endpoints

## License

This web interface is part of the AI Slop Checker project. See the main project's LICENSE file for details.
