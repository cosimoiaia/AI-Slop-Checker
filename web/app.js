// AI Slop Checker - Web Application

// Configuration Management
const ConfigManager = {
    STORAGE_KEY: 'ai_slop_checker_config',
    
    defaults: {
        apiBaseUrl: 'http://localhost:8000/v1',
        apiKey: '',
        modelId: 'devstral-small',
        detectionThreshold: 0.7,
        customPrompt: ''
    },
    
    load() {
        try {
            const stored = localStorage.getItem(this.STORAGE_KEY);
            if (stored) {
                return { ...this.defaults, ...JSON.parse(stored) };
            }
        } catch (e) {
            console.error('Failed to load config:', e);
        }
        return { ...this.defaults };
    },
    
    save(config) {
        try {
            localStorage.setItem(this.STORAGE_KEY, JSON.stringify(config));
            return true;
        } catch (e) {
            console.error('Failed to save config:', e);
            return false;
        }
    },
    
    reset() {
        localStorage.removeItem(this.STORAGE_KEY);
        return { ...this.defaults };
    }
};

// API Client
const APIClient = {
    BASE_URL: '/api',
    
    async checkConnection() {
        try {
            const response = await fetch(`${this.BASE_URL}/health`);
            if (response.ok) {
                const data = await response.json();
                return { connected: true, data };
            }
            return { connected: false, error: 'Server returned error' };
        } catch (e) {
            return { connected: false, error: e.message };
        }
    },
    
    async analyzeUrl(url, config) {
        try {
            const response = await fetch(`${this.BASE_URL}/analyze/url`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    url: url,
                    config: config
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Analysis failed');
            }
            
            return await response.json();
        } catch (e) {
            throw new Error(e.message || 'Failed to analyze URL');
        }
    },
    
    async analyzeSubreddit(subreddit, limit, timeFilter, config) {
        try {
            const response = await fetch(`${this.BASE_URL}/analyze/subreddit`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    subreddit: subreddit,
                    limit: limit,
                    time_filter: timeFilter,
                    config: config
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Analysis failed');
            }
            
            return await response.json();
        } catch (e) {
            throw new Error(e.message || 'Failed to analyze subreddit');
        }
    }
};

// UI Manager
const UIManager = {
    elements: {},
    
    init() {
        // Cache DOM elements
        this.elements = {
            configToggle: document.getElementById('config-toggle'),
            configPanel: document.getElementById('config-panel'),
            configClose: document.getElementById('config-close'),
            configForm: document.getElementById('config-form'),
            configReset: document.getElementById('config-reset'),
            urlForm: document.getElementById('url-form'),
            subredditForm: document.getElementById('subreddit-form'),
            tabBtns: document.querySelectorAll('.tab-btn'),
            tabContents: document.querySelectorAll('.tab-content'),
            statusContainer: document.getElementById('status-container'),
            statusMessage: document.getElementById('status-message'),
            resultsSection: document.getElementById('results-section'),
            resultsContent: document.getElementById('results-content'),
            clearResults: document.getElementById('clear-results'),
            connectionStatus: document.getElementById('connection-status'),
            statusDot: document.querySelector('.status-dot'),
            statusText: document.querySelector('.status-text')
        };
        
        this.bindEvents();
        this.loadConfig();
        this.checkConnection();
    },
    
    bindEvents() {
        const { configToggle, configClose, configForm, configReset, urlForm, subredditForm, tabBtns, clearResults } = this.elements;
        
        configToggle.addEventListener('click', () => this.toggleConfigPanel());
        configClose.addEventListener('click', () => this.toggleConfigPanel(false));
        configForm.addEventListener('submit', (e) => this.handleConfigSave(e));
        configReset.addEventListener('click', () => this.handleConfigReset());
        urlForm.addEventListener('submit', (e) => this.handleUrlAnalysis(e));
        subredditForm.addEventListener('submit', (e) => this.handleSubredditAnalysis(e));
        clearResults.addEventListener('click', () => this.clearResults());
        
        tabBtns.forEach(btn => {
            btn.addEventListener('click', () => this.switchTab(btn.dataset.tab));
        });
    },
    
    toggleConfigPanel(show = null) {
        const panel = this.elements.configPanel;
        if (show === null) {
            panel.classList.toggle('hidden');
        } else if (show) {
            panel.classList.remove('hidden');
        } else {
            panel.classList.add('hidden');
        }
    },
    
    switchTab(tabName) {
        const { tabBtns, tabContents } = this.elements;
        
        tabBtns.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });
        
        tabContents.forEach(content => {
            content.classList.toggle('active', content.id === `${tabName}-tab`);
        });
    },
    
    loadConfig() {
        const config = ConfigManager.load();
        const { apiBaseUrl, apiKey, modelId, detectionThreshold, customPrompt } = this.elements;
        
        apiBaseUrl.value = config.apiBaseUrl;
        apiKey.value = config.apiKey;
        modelId.value = config.modelId;
        detectionThreshold.value = config.detectionThreshold;
        customPrompt.value = config.customPrompt;
    },
    
    handleConfigSave(e) {
        e.preventDefault();
        
        const config = {
            apiBaseUrl: document.getElementById('api-base-url').value,
            apiKey: document.getElementById('api-key').value,
            modelId: document.getElementById('model-id').value,
            detectionThreshold: parseFloat(document.getElementById('detection-threshold').value),
            customPrompt: document.getElementById('custom-prompt').value
        };
        
        if (ConfigManager.save(config)) {
            this.showStatus('Configuration saved successfully', 'success');
            this.toggleConfigPanel(false);
        } else {
            this.showStatus('Failed to save configuration', 'error');
        }
    },
    
    handleConfigReset() {
        const config = ConfigManager.reset();
        this.loadConfig();
        this.showStatus('Configuration reset to defaults', 'info');
    },
    
    async handleUrlAnalysis(e) {
        e.preventDefault();
        
        const url = document.getElementById('url-input').value.trim();
        if (!url) {
            this.showStatus('Please enter a URL to analyze', 'warning');
            return;
        }
        
        const config = ConfigManager.load();
        const btn = document.getElementById('analyze-url-btn');
        
        this.setButtonLoading(btn, true);
        this.showStatus('Analyzing URL... This may take a moment.', 'info');
        
        try {
            const result = await APIClient.analyzeUrl(url, config);
            this.displayResults(result);
            this.showStatus('Analysis completed successfully', 'success');
        } catch (e) {
            this.showStatus(`Analysis failed: ${e.message}`, 'error');
        } finally {
            this.setButtonLoading(btn, false);
        }
    },
    
    async handleSubredditAnalysis(e) {
        e.preventDefault();
        
        const subreddit = document.getElementById('subreddit-input').value.trim();
        const limit = parseInt(document.getElementById('post-limit').value) || 10;
        const timeFilter = document.getElementById('time-filter').value;
        
        if (!subreddit) {
            this.showStatus('Please enter a subreddit name', 'warning');
            return;
        }
        
        const config = ConfigManager.load();
        const btn = document.getElementById('analyze-subreddit-btn');
        
        this.setButtonLoading(btn, true);
        this.showStatus(`Analyzing r/${subreddit}... This may take a moment.`, 'info');
        
        try {
            const result = await APIClient.analyzeSubreddit(subreddit, limit, timeFilter, config);
            this.displayResults(result);
            this.showStatus('Analysis completed successfully', 'success');
        } catch (e) {
            this.showStatus(`Analysis failed: ${e.message}`, 'error');
        } finally {
            this.setButtonLoading(btn, false);
        }
    },
    
    setButtonLoading(btn, loading) {
        const text = btn.querySelector('.btn-text');
        const loader = btn.querySelector('.btn-loader');
        
        btn.disabled = loading;
        text.classList.toggle('hidden', loading);
        loader.classList.toggle('hidden', !loading);
    },
    
    showStatus(message, type = 'info') {
        const { statusContainer, statusMessage } = this.elements;
        
        statusMessage.textContent = message;
        statusMessage.className = `status-message ${type}`;
        statusContainer.classList.remove('hidden');
        
        // Auto-hide success messages after 5 seconds
        if (type === 'success') {
            setTimeout(() => {
                statusContainer.classList.add('hidden');
            }, 5000);
        }
    },
    
    displayResults(data) {
        const { resultsSection, resultsContent } = this.elements;
        
        resultsContent.innerHTML = '';
        resultsSection.classList.remove('hidden');
        
        if (data.type === 'subreddit') {
            this.displaySubredditResults(data);
        } else if (data.type === 'url') {
            this.displayUrlResults(data);
        }
    },
    
    displaySubredditResults(data) {
        const { resultsContent } = this.elements;
        const { summary, post_analyses, github_analyses } = data;
        
        // Display summary
        const summaryHtml = `
            <div class="summary-cards">
                <div class="summary-card">
                    <div class="summary-value">${summary.posts.total}</div>
                    <div class="summary-label">Posts Analyzed</div>
                </div>
                <div class="summary-card">
                    <div class="summary-value">${summary.posts.ai_percentage.toFixed(1)}%</div>
                    <div class="summary-label">AI Generated</div>
                </div>
                <div class="summary-card">
                    <div class="summary-value">${summary.github_repos.total}</div>
                    <div class="summary-label">GitHub Repos</div>
                </div>
                <div class="summary-card">
                    <div class="summary-value">${summary.github_repos.ai_percentage.toFixed(1)}%</div>
                    <div class="summary-label">Repos AI Generated</div>
                </div>
            </div>
        `;
        resultsContent.innerHTML += summaryHtml;
        
        // Display post analyses
        if (post_analyses && post_analyses.length > 0) {
            const postsHtml = '<h3>Reddit Posts</h3>';
            resultsContent.innerHTML += postsHtml;
            
            post_analyses.forEach(post => {
                const card = this.createPostCard(post);
                resultsContent.innerHTML += card;
            });
        }
        
        // Display GitHub analyses
        if (github_analyses && github_analyses.length > 0) {
            const reposHtml = '<h3>GitHub Repositories</h3>';
            resultsContent.innerHTML += reposHtml;
            
            github_analyses.forEach(repo => {
                const card = this.createRepoCard(repo);
                resultsContent.innerHTML += card;
            });
        }
    },
    
    displayUrlResults(data) {
        const { resultsContent } = this.elements;
        
        if (data.post_analysis) {
            const card = this.createPostCard(data.post_analysis);
            resultsContent.innerHTML += card;
        }
        
        if (data.github_analyses && data.github_analyses.length > 0) {
            data.github_analyses.forEach(repo => {
                const card = this.createRepoCard(repo);
                resultsContent.innerHTML += card;
            });
        }
    },
    
    createPostCard(post) {
        const isAI = post.is_ai_generated;
        const badgeClass = isAI ? 'ai' : 'human';
        const badgeText = isAI ? 'AI Generated' : 'Human Written';
        const cardClass = isAI ? 'ai-detected' : 'human-detected';
        const probability = (post.overall_ai_probability * 100).toFixed(1);
        const scoreClass = post.overall_ai_probability >= 0.7 ? 'high' : post.overall_ai_probability >= 0.4 ? 'medium' : 'low';
        
        return `
            <div class="result-card ${cardClass}">
                <div class="result-card-header">
                    <div>
                        <div class="result-title">${this.escapeHtml(post.title)}</div>
                        <a href="${post.url}" target="_blank" class="result-url">${post.url}</a>
                    </div>
                    <span class="result-badge ${badgeClass}">${badgeText}</span>
                </div>
                <div class="score-display">
                    <div class="score-bar">
                        <div class="score-fill ${scoreClass}" style="width: ${probability}%"></div>
                    </div>
                    <div class="score-value">${probability}%</div>
                </div>
                <div class="result-details">
                    <div class="detail-item">
                        <span class="detail-label">Author</span>
                        <span class="detail-value">${this.escapeHtml(post.author)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Score</span>
                        <span class="detail-value">${post.score}</span>
                    </div>
                    ${post.title_analysis && post.title_analysis.reasoning ? `
                    <div class="detail-item">
                        <span class="detail-label">Analysis</span>
                        <span class="detail-value">${this.escapeHtml(post.title_analysis.reasoning)}</span>
                    </div>
                    ` : ''}
                </div>
            </div>
        `;
    },
    
    createRepoCard(repo) {
        const analysis = repo.analysis;
        const isAI = analysis.ai_detection.is_ai_generated;
        const badgeClass = isAI ? 'ai' : 'human';
        const badgeText = isAI ? 'AI Generated' : 'Human Written';
        const cardClass = isAI ? 'ai-detected' : 'human-detected';
        const probability = (analysis.ai_detection.overall_probability * 100).toFixed(1);
        const scoreClass = analysis.ai_detection.overall_probability >= 0.7 ? 'high' : analysis.ai_detection.overall_probability >= 0.4 ? 'medium' : 'low';
        
        return `
            <div class="result-card ${cardClass}">
                <div class="result-card-header">
                    <div>
                        <div class="result-title">${this.escapeHtml(repo.repo_url)}</div>
                        <a href="${repo.repo_url}" target="_blank" class="result-url">${repo.repo_url}</a>
                    </div>
                    <span class="result-badge ${badgeClass}">${badgeText}</span>
                </div>
                <div class="score-display">
                    <div class="score-bar">
                        <div class="score-fill ${scoreClass}" style="width: ${probability}%"></div>
                    </div>
                    <div class="score-value">${probability}%</div>
                </div>
                <div class="result-details">
                    <div class="detail-item">
                        <span class="detail-label">Files Analyzed</span>
                        <span class="detail-value">${analysis.repository.files_analyzed}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Total Lines</span>
                        <span class="detail-value">${analysis.repository.total_lines}</span>
                    </div>
                    ${analysis.harsh_review ? `
                    <div class="detail-item">
                        <span class="detail-label">Review</span>
                        <span class="detail-value">${this.escapeHtml(analysis.harsh_review)}</span>
                    </div>
                    ` : ''}
                </div>
            </div>
        `;
    },
    
    clearResults() {
        const { resultsSection, resultsContent } = this.elements;
        resultsContent.innerHTML = '';
        resultsSection.classList.add('hidden');
    },
    
    async checkConnection() {
        const { statusDot, statusText } = this.elements;
        
        const result = await APIClient.checkConnection();
        
        if (result.connected) {
            statusDot.classList.add('connected');
            statusDot.classList.remove('disconnected');
            statusText.textContent = 'Connected';
        } else {
            statusDot.classList.add('disconnected');
            statusDot.classList.remove('connected');
            statusText.textContent = 'Disconnected';
        }
    },
    
    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};

// Initialize application when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    UIManager.init();
    
    // Check connection periodically
    setInterval(() => UIManager.checkConnection(), 30000);
});
