class VideoTranscriber {
    constructor() {
        this.currentTaskId = null;
        this.eventSource = null;
        this.apiBase = 'http://localhost:8000/api';
        this.currentLanguage = 'en';
        this.chatLoading = false;

        // Smart progress simulation
        this.smartProgress = {
            enabled: false, current: 0, target: 0, lastServerUpdate: 0,
            interval: null, estimatedDuration: 0, startTime: null, stage: 'preparing'
        };

        this.translations = {
            en: {
                title: "AI Video Transcriber",
                subtitle: "Supports automatic transcription and AI summary for YouTube, TikTok, Bilibili and other platforms",
                video_url: "Video URL",
                video_url_placeholder: "Enter YouTube, TikTok, Bilibili or other platform video URLs...",
                summary_language: "Summary Language",
                start_transcription: "Start",
                processing_progress: "Processing Progress",
                preparing: "Preparing...",
                transcription_results: "Results",
                download_transcript: "Download Transcript",
                download_translation: "Download Translation",
                download_summary: "Download Summary",
                transcript_text: "Transcript Text",
                translation: "Translation",
                intelligent_summary: "AI Summary",
                chat_tab: "Ask AI",
                footer_text: "Powered by AI, supports multi-platform video transcription",
                processing: "Processing...",
                downloading_video: "Downloading video...",
                parsing_video: "Parsing video info...",
                transcribing_audio: "Transcribing audio...",
                optimizing_transcript: "Optimizing transcript...",
                generating_summary: "Generating summary...",
                completed: "Processing completed!",
                error_invalid_url: "Please enter a valid video URL",
                error_processing_failed: "Processing failed: ",
                error_task_not_found: "Task not found",
                error_task_not_completed: "Task not completed yet",
                error_invalid_file_type: "Invalid file type",
                error_file_not_found: "File not found",
                error_download_failed: "Download failed: ",
                error_no_file_to_download: "No file available for download"
            }
        };

        this.initializeElements();
        this.bindEvents();
        this.initializeLanguage();
    }

    initializeElements() {
        this.form                  = document.getElementById('videoForm');
        this.videoUrlInput         = document.getElementById('videoUrl');
        this.summaryLanguageSelect = document.getElementById('summaryLanguage');
        this.submitBtn             = document.getElementById('submitBtn');

        this.progressSection = document.getElementById('progressSection');
        this.progressStatus  = document.getElementById('progressStatus');
        this.progressFill    = document.getElementById('progressFill');
        this.progressMessage = document.getElementById('progressMessage');

        this.errorAlert   = document.getElementById('errorAlert');
        this.errorMessage = document.getElementById('errorMessage');

        this.resultsSection        = document.getElementById('resultsSection');
        this.scriptContent         = document.getElementById('scriptContent');
        this.translationContent    = document.getElementById('translationContent');
        this.summaryContent        = document.getElementById('summaryContent');
        this.downloadScriptBtn     = document.getElementById('downloadScript');
        this.downloadTranslationBtn= document.getElementById('downloadTranslation');
        this.downloadSummaryBtn    = document.getElementById('downloadSummary');
        this.translationTabBtn     = document.getElementById('translationTabBtn');

        this.tabButtons  = document.querySelectorAll('.tab-button');
        this.tabContents = document.querySelectorAll('.tab-content');

        // Chat elements
        this.chatMessages  = document.getElementById('chatMessages');
        this.chatInput     = document.getElementById('chatInput');
        this.chatSendBtn   = document.getElementById('chatSendBtn');
        this.chatClearBtn  = document.getElementById('chatClearBtn');
        this.chatEmptyState= document.getElementById('chatEmptyState');
    }

    bindEvents() {
        this.form.addEventListener('submit', (e) => { e.preventDefault(); this.startTranscription(); });

        this.tabButtons.forEach(button => {
            button.addEventListener('click', () => this.switchTab(button.dataset.tab));
        });

        if (this.downloadScriptBtn)      this.downloadScriptBtn.addEventListener('click', () => this.downloadFile('script'));
        if (this.downloadTranslationBtn) this.downloadTranslationBtn.addEventListener('click', () => this.downloadFile('translation'));
        if (this.downloadSummaryBtn)     this.downloadSummaryBtn.addEventListener('click', () => this.downloadFile('summary'));

        // Chat
        this.chatSendBtn.addEventListener('click', () => this.sendChatMessage());
        this.chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); this.sendChatMessage(); }
        });
        this.chatInput.addEventListener('input', () => this.autoResizeTextarea(this.chatInput));
        this.chatClearBtn.addEventListener('click', () => this.clearChatHistory());
    }

    // ── Language ──────────────────────────────────────────────────────────
    initializeLanguage() { this.switchLanguage('en'); }
    toggleLanguage() {
        this.currentLanguage = this.currentLanguage === 'en' ? 'zh' : 'en';
        this.switchLanguage(this.currentLanguage);
    }
    switchLanguage(lang) {
        this.currentLanguage = lang;
        this.updatePageText();
        document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
        document.title = this.t('title');
    }
    t(key) { return this.translations[this.currentLanguage][key] || key; }
    updatePageText() {
        document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = this.t(el.getAttribute('data-i18n')); });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => { el.placeholder = this.t(el.getAttribute('data-i18n-placeholder')); });
    }

    // ── Transcription ─────────────────────────────────────────────────────
    async startTranscription() {
        if (this.submitBtn.disabled) return;
        const videoUrl      = this.videoUrlInput.value.trim();
        const summaryLang   = this.summaryLanguageSelect.value;
        if (!videoUrl) { this.showError(this.t('error_invalid_url')); return; }

        try {
            this.setLoading(true);
            this.hideError();
            this.hideResults();
            this.showProgress();

            const formData = new FormData();
            formData.append('url', videoUrl);
            formData.append('summary_language', summaryLang);

            const response = await fetch(`${this.apiBase}/process-video`, { method: 'POST', body: formData });
            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Request failed');
            }
            const data = await response.json();
            this.currentTaskId = data.task_id;

            this.initializeSmartProgress();
            this.updateProgress(5, this.t('preparing'), true);
            this.startSSE();
        } catch (error) {
            this.showError(this.t('error_processing_failed') + error.message);
            this.setLoading(false);
            this.hideProgress();
        }
    }

    startSSE() {
        if (!this.currentTaskId) return;
        this.eventSource = new EventSource(`${this.apiBase}/task-stream/${this.currentTaskId}`);
        this.eventSource.onmessage = (event) => {
            try {
                const task = JSON.parse(event.data);
                if (task.type === 'heartbeat') return;
                this.updateProgress(task.progress, task.message, true);
                if (task.status === 'completed') {
                    this.stopSmartProgress(); this.stopSSE(); this.setLoading(false); this.hideProgress();
                    this.showResults(task.script, task.summary, task.video_title, task.translation, task.detected_language, task.summary_language);
                    this.loadChatHistory();
                } else if (task.status === 'error') {
                    this.stopSmartProgress(); this.stopSSE(); this.setLoading(false); this.hideProgress();
                    this.showError(task.error || 'Error during processing');
                }
            } catch (e) { console.error('Failed to parse SSE data:', e); }
        };
        this.eventSource.onerror = async () => {
            this.stopSSE();
            try {
                if (this.currentTaskId) {
                    const resp = await fetch(`${this.apiBase}/task-status/${this.currentTaskId}`);
                    if (resp.ok) {
                        const task = await resp.json();
                        if (task && task.status === 'completed') {
                            this.stopSmartProgress(); this.setLoading(false); this.hideProgress();
                            this.showResults(task.script, task.summary, task.video_title, task.translation, task.detected_language, task.summary_language);
                            this.loadChatHistory();
                            return;
                        }
                    }
                }
            } catch (e) { console.error('Fallback status query failed:', e); }
            this.showError(this.t('error_processing_failed') + 'SSE connection lost');
            this.setLoading(false);
        };
    }
    stopSSE() { if (this.eventSource) { this.eventSource.close(); this.eventSource = null; } }

    // ── Progress ──────────────────────────────────────────────────────────
    updateProgress(progress, message, fromServer = false) {
        if (fromServer) this.handleServerProgress(progress, message);
        else            this.updateProgressDisplay(progress, message);
    }
    handleServerProgress(progress, message) {
        this.stopSmartProgress();
        this.smartProgress.lastServerUpdate = progress;
        this.smartProgress.current = progress;
        this.updateProgressDisplay(progress, message);
        this.updateProgressStage(progress, message);
        this.startSmartProgress();
    }
    updateProgressStage(progress, message) {
        if (message.includes('Parsing')     || message.includes('解析'))   { this.smartProgress.stage = 'parsing';      this.smartProgress.target = 60; }
        else if (message.includes('Downloading') || message.includes('下载')) { this.smartProgress.stage = 'downloading';  this.smartProgress.target = 60; }
        else if (message.includes('Transcribing')|| message.includes('转录')) { this.smartProgress.stage = 'transcribing'; this.smartProgress.target = 80; }
        else if (message.includes('Optimizing') || message.includes('优化'))  { this.smartProgress.stage = 'optimizing';  this.smartProgress.target = 90; }
        else if (message.includes('Summary')    || message.includes('摘要'))  { this.smartProgress.stage = 'summarizing'; this.smartProgress.target = 95; }
        else if (message.includes('Completed')  || message.includes('完成'))  { this.smartProgress.stage = 'completed';   this.smartProgress.target = 100; }
        if (progress >= this.smartProgress.target) this.smartProgress.target = Math.min(progress + 10, 100);
    }
    initializeSmartProgress() {
        this.smartProgress = { enabled: false, current: 0, target: 15, lastServerUpdate: 0, startTime: Date.now(), stage: 'preparing', interval: null };
    }
    startSmartProgress() {
        if (this.smartProgress.interval) clearInterval(this.smartProgress.interval);
        this.smartProgress.enabled = true;
        this.smartProgress.startTime = this.smartProgress.startTime || Date.now();
        this.smartProgress.interval = setInterval(() => this.simulateProgress(), 500);
    }
    stopSmartProgress() {
        if (this.smartProgress.interval) { clearInterval(this.smartProgress.interval); this.smartProgress.interval = null; }
        this.smartProgress.enabled = false;
    }
    simulateProgress() {
        if (!this.smartProgress.enabled) return;
        const { current, target } = this.smartProgress;
        if (current >= target) return;
        const inc = this.calculateProgressIncrement();
        const next = Math.min(current + inc, target);
        if (next > current) { this.smartProgress.current = next; this.updateProgressDisplay(next, this.getCurrentStageMessage()); }
    }
    calculateProgressIncrement() {
        const elapsed = (Date.now() - this.smartProgress.startTime) / 1000;
        const cfg = { parsing:{speed:0.3,maxTime:30}, downloading:{speed:0.2,maxTime:120}, transcribing:{speed:0.15,maxTime:180}, optimizing:{speed:0.25,maxTime:60}, summarizing:{speed:0.3,maxTime:30} };
        const c = cfg[this.smartProgress.stage] || { speed: 0.2, maxTime: 60 };
        let inc = elapsed > c.maxTime ? c.speed * 1.5 : c.speed;
        if (this.smartProgress.target - this.smartProgress.current < 5) inc *= 0.3;
        return inc;
    }
    getCurrentStageMessage() {
        const map = { parsing: this.t('parsing_video'), downloading: this.t('downloading_video'), transcribing: this.t('transcribing_audio'), optimizing: this.t('optimizing_transcript'), summarizing: this.t('generating_summary'), completed: this.t('completed') };
        return map[this.smartProgress.stage] || this.t('processing');
    }
    updateProgressDisplay(progress, message) {
        const p = Math.round(progress * 10) / 10;
        this.progressStatus.textContent = `${p}%`;
        this.progressFill.style.width = `${p}%`;
        let msg = message;
        if (msg.includes('Downloading') || msg.includes('下载'))      msg = this.t('downloading_video');
        else if (msg.includes('Parsing') || msg.includes('解析'))     msg = this.t('parsing_video');
        else if (msg.includes('Transcribing') || msg.includes('转录'))msg = this.t('transcribing_audio');
        else if (msg.includes('Optimizing') || msg.includes('优化'))  msg = this.t('optimizing_transcript');
        else if (msg.includes('Summary') || msg.includes('摘要'))     msg = this.t('generating_summary');
        else if (msg.includes('Completed') || msg.includes('完成'))   msg = this.t('completed');
        else if (msg.includes('Preparing') || msg.includes('准备'))   msg = this.t('preparing');
        this.progressMessage.textContent = msg;
    }
    showProgress() { this.progressSection.style.display = 'block'; }
    hideProgress() { this.progressSection.style.display = 'none'; }

    // ── Results ───────────────────────────────────────────────────────────
    showResults(script, summary, videoTitle = null, translation = null, detectedLanguage = null, summaryLanguage = null) {
        this.scriptContent.innerHTML  = script  ? marked.parse(script)  : '';
        this.summaryContent.innerHTML = summary ? marked.parse(summary) : '';

        const showTranslation = translation && detectedLanguage && summaryLanguage && detectedLanguage !== summaryLanguage;
        if (showTranslation) {
            if (this.translationTabBtn)   { this.translationTabBtn.style.display = 'inline-block'; }
            if (this.downloadTranslationBtn){ this.downloadTranslationBtn.style.display = 'inline-flex'; }
            if (this.translationContent)  { this.translationContent.innerHTML = marked.parse(translation); }
        } else {
            if (this.translationTabBtn)   { this.translationTabBtn.style.display = 'none'; }
            if (this.downloadTranslationBtn){ this.downloadTranslationBtn.style.display = 'none'; }
        }

        this.resultsSection.style.display = 'block';
        this.resultsSection.scrollIntoView({ behavior: 'smooth' });
        if (window.Prism) Prism.highlightAll();
    }
    hideResults() { this.resultsSection.style.display = 'none'; }

    switchTab(tabName) {
        this.tabButtons.forEach(b => b.classList.remove('active'));
        this.tabContents.forEach(c => c.classList.remove('active'));
        const btn     = document.querySelector(`[data-tab="${tabName}"]`);
        const content = document.getElementById(`${tabName}Tab`);
        if (btn)     btn.classList.add('active');
        if (content) content.classList.add('active');
    }

    // ── Download ──────────────────────────────────────────────────────────
    async downloadFile(fileType) {
        if (!this.currentTaskId) { this.showError(this.t('error_no_file_to_download')); return; }
        try {
            const taskResponse = await fetch(`${this.apiBase}/task-status/${this.currentTaskId}`);
            if (!taskResponse.ok) throw new Error('Failed to get task status');
            const taskData = await taskResponse.json();
            let filename;
            switch (fileType) {
                case 'script':
                    filename = taskData.script_path ? taskData.script_path.split(/[/\\]/).pop() : `transcript_${taskData.safe_title||'untitled'}_${taskData.short_id||'unknown'}.md`;
                    break;
                case 'summary':
                    filename = taskData.summary_path ? taskData.summary_path.split(/[/\\]/).pop() : `summary_${taskData.safe_title||'untitled'}_${taskData.short_id||'unknown'}.md`;
                    break;
                case 'translation':
                    filename = taskData.translation_path ? taskData.translation_path.split(/[/\\]/).pop() : `translation_${taskData.safe_title||'untitled'}_${taskData.short_id||'unknown'}.md`;
                    break;
                default: throw new Error('Unknown file type');
            }
            const link = document.createElement('a');
            link.href = `${this.apiBase}/download/${encodeURIComponent(filename)}`;
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        } catch (error) {
            this.showError(this.t('error_download_failed') + error.message);
        }
    }

    // ── Utility ───────────────────────────────────────────────────────────
    setLoading(loading) {
        this.submitBtn.disabled = loading;
        this.submitBtn.innerHTML = loading
            ? `<div class="loading-spinner"></div> ${this.t('processing')}`
            : `<i class="fas fa-play"></i> ${this.t('start_transcription')}`;
    }
    showError(message) {
        this.errorMessage.textContent = message;
        this.errorAlert.style.display = 'block';
        this.errorAlert.scrollIntoView({ behavior: 'smooth' });
        setTimeout(() => this.hideError(), 6000);
    }
    hideError() { this.errorAlert.style.display = 'none'; }

    // ── Chat ──────────────────────────────────────────────────────────────
    autoResizeTextarea(el) {
        el.style.height = 'auto';
        el.style.height = Math.min(el.scrollHeight, 110) + 'px';
    }

    _formatTime(isoOrNow) {
        const d = isoOrNow ? new Date(isoOrNow) : new Date();
        return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    _appendMessage(role, content, timestamp) {
        // Hide empty state
        if (this.chatEmptyState) this.chatEmptyState.style.display = 'none';

        const row = document.createElement('div');
        row.className = `chat-bubble-row ${role}`;

        const avatar = document.createElement('div');
        avatar.className = `chat-avatar ${role}`;
        avatar.innerHTML = role === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';

        const wrap = document.createElement('div');

        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${role}`;
        if (role === 'assistant') {
            bubble.innerHTML = marked.parse(content);
        } else {
            bubble.textContent = content;
        }

        const ts = document.createElement('div');
        ts.className = 'chat-timestamp';
        ts.textContent = this._formatTime(timestamp);

        wrap.appendChild(bubble);
        wrap.appendChild(ts);
        row.appendChild(avatar);
        row.appendChild(wrap);
        this.chatMessages.appendChild(row);
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        return row;
    }

    _appendThinking() {
        if (this.chatEmptyState) this.chatEmptyState.style.display = 'none';
        const row = document.createElement('div');
        row.className = 'chat-bubble-row assistant';
        row.id = 'chat-thinking';

        const avatar = document.createElement('div');
        avatar.className = 'chat-avatar assistant';
        avatar.innerHTML = '<i class="fas fa-robot"></i>';

        const bubble = document.createElement('div');
        bubble.className = 'chat-bubble thinking';
        bubble.innerHTML = 'Thinking <span class="dot-anim"><span>•</span><span>•</span><span>•</span></span>';

        row.appendChild(avatar);
        row.appendChild(bubble);
        this.chatMessages.appendChild(row);
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        return row;
    }

    _removeThinking() {
        const el = document.getElementById('chat-thinking');
        if (el) el.remove();
    }

    async sendChatMessage() {
        if (!this.currentTaskId || this.chatLoading) return;
        const question = this.chatInput.value.trim();
        if (!question) return;

        // Optimistic user bubble
        this._appendMessage('user', question);
        this.chatInput.value = '';
        this.autoResizeTextarea(this.chatInput);

        // Thinking indicator
        const thinkingRow = this._appendThinking();
        this.chatLoading = true;
        this.chatSendBtn.disabled = true;

        try {
            const resp = await fetch(`${this.apiBase}/chat/${this.currentTaskId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question })
            });

            this._removeThinking();

            if (!resp.ok) {
                const err = await resp.json();
                this._appendMessage('assistant', `⚠️ ${err.detail || 'Something went wrong. Please try again.'}`);
            } else {
                const data = await resp.json();
                this._appendMessage('assistant', data.answer);
            }
        } catch (e) {
            this._removeThinking();
            this._appendMessage('assistant', '⚠️ Network error. Please check your connection and try again.');
        } finally {
            this.chatLoading = false;
            this.chatSendBtn.disabled = false;
            this.chatInput.focus();
        }
    }

    async loadChatHistory() {
        if (!this.currentTaskId) return;
        try {
            const resp = await fetch(`${this.apiBase}/chat/${this.currentTaskId}/history`);
            if (!resp.ok) return;
            const data = await resp.json();
            if (data.history && data.history.length > 0) {
                // Clear existing messages first (except empty state)
                while (this.chatMessages.firstChild) {
                    if (this.chatMessages.firstChild === this.chatEmptyState) break;
                    this.chatMessages.removeChild(this.chatMessages.firstChild);
                }
                data.history.forEach(msg => this._appendMessage(msg.role, msg.content, msg.created_at));
            }
        } catch (e) {
            console.warn('Could not load chat history:', e);
        }
    }

    async clearChatHistory() {
        if (!this.currentTaskId) return;
        if (!confirm('Clear all chat history for this video?')) return;
        try {
            await fetch(`${this.apiBase}/chat/${this.currentTaskId}/history`, { method: 'DELETE' });
        } catch (e) { /* silent */ }
        // Clear DOM
        this.chatMessages.innerHTML = '';
        if (this.chatEmptyState) {
            this.chatEmptyState.style.display = '';
            this.chatMessages.appendChild(this.chatEmptyState);
        }
    }
}

// ── Boot ──────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => { window.transcriber = new VideoTranscriber(); });
window.addEventListener('beforeunload', () => { if (window.transcriber?.eventSource) window.transcriber.stopSSE(); });