/**
 * OCEANIA — AI Scientific Conversational Copilot Controller
 * Manages floating assistant shell, data-grounded conversations,
 * closed client-side command dispatching, and citation presentation.
 * Adheres strictly to "The Globe is the Hero" (compact instrument <25% width, non-intrusive).
 */

class AICopilotController {
    constructor(state) {
        this.state = state;
        this.isOpen = false;
        this.sessionId = `sess_${Math.random().toString(36).substring(2, 10)}`;
        this.conversationHistory = [];
        this.isProcessing = false;

        this.bubbleBtn = document.getElementById('btn-copilot-trigger') || document.getElementById('btn-ai-bubble');
        this.popupEl = document.getElementById('ai-assistant-popup');
        this.closeBtn = document.getElementById('btn-close-ai-popup');
        this.dialogueBox = document.querySelector('.ai-dialogue-box');
        this.inputEl = document.querySelector('.popup-input');
        this.sendBtn = document.querySelector('.popup-send');
        this.quickQueryChips = document.querySelectorAll('.query-chip');

        this._init();
    }

    _init() {
        // Enable input and send button
        if (this.inputEl) {
            this.inputEl.disabled = false;
            this.inputEl.placeholder = 'Ask ocean intelligence or control globe...';
        }
        if (this.sendBtn) {
            this.sendBtn.disabled = false;
        }

        this._setupEventListeners();
        this._loadSessionHistory();
    }

    _setupEventListeners() {
        // Prevent clicks inside popup from bubbling
        if (this.popupEl) {
            this.popupEl.addEventListener('click', (e) => {
                e.stopPropagation();
            });
        }

        // Toggle popup on header button click
        if (this.bubbleBtn) {
            this.bubbleBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                e.preventDefault();
                this.toggleCopilot();
            });
        }

        // Close popup button
        if (this.closeBtn) {
            this.closeBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                e.preventDefault();
                this.closeCopilot();
            });
        }

        // Close when clicking outside popup
        document.addEventListener('click', (e) => {
            if (this.isOpen && this.popupEl && !this.popupEl.contains(e.target) && this.bubbleBtn && !this.bubbleBtn.contains(e.target)) {
                this.closeCopilot();
            }
        });

        // Send on click
        if (this.sendBtn) {
            this.sendBtn.addEventListener('click', () => this.handleSendMessage());
        }

        // Send on Enter key
        if (this.inputEl) {
            this.inputEl.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.handleSendMessage();
                }
            });
        }

        // Quick query chips
        this.quickQueryChips.forEach((chip) => {
            chip.addEventListener('click', (e) => {
                e.stopPropagation();
                const text = chip.textContent.replace(/^"|"$/g, '');
                if (this.inputEl) {
                    this.inputEl.value = text;
                    this.handleSendMessage();
                }
            });
        });
    }

    toggleCopilot() {
        if (this.isOpen) {
            this.closeCopilot();
        } else {
            this.openCopilot();
        }
    }

    openCopilot() {
        if (!this.popupEl) return;
        this.isOpen = true;
        this.popupEl.classList.remove('hidden');

        if (window.oceaniaMotion) {
            window.oceaniaMotion.animateCopilot(this.popupEl, true);
        }

        if (this.inputEl) {
            this.inputEl.focus();
        }
    }

    closeCopilot() {
        if (!this.popupEl) return;
        this.isOpen = false;

        if (window.oceaniaMotion) {
            window.oceaniaMotion.animateCopilot(this.popupEl, false);
        } else {
            this.popupEl.classList.add('hidden');
        }
    }

    /**
     * Handle user sending a prompt
     */
    async handleSendMessage() {
        if (!this.inputEl || this.isProcessing) return;

        const messageText = this.inputEl.value.trim();
        if (!messageText) return;

        this.inputEl.value = '';
        this.appendUserMessage(messageText);

        // Capture live runtime state snapshot
        const sessionContext = {
            session_id: this.sessionId,
            current_variable: this.state.get('currentVariable') || 'salinity',
            current_depth: this.state.get('currentDepth') || 0,
            current_date: this.state.get('currentDate') ? this.state.get('currentDate').toISOString().split('T')[0] : '2026-08-21',
            scene_mode: this.state.get('sceneMode') || '3D',
            selected_location: this.state.get('selectedLocation') || null,
            selected_float: this.state.get('selectedArgoFloat') || null,
            active_analytics_tab: window.analyticsWorkspaceController ? window.analyticsWorkspaceController.activeTab : 'profile'
        };

        this.showThinkingIndicator();
        this.isProcessing = true;

        try {
            const res = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: messageText,
                    session_context: sessionContext,
                    history: this.conversationHistory
                })
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const responseData = await res.json();

            this.hideThinkingIndicator();
            this.appendAssistantResponse(responseData);

            // Execute approved commands via closed command switch
            if (responseData.commands && responseData.commands.length > 0) {
                this.executeApprovedCommands(responseData.commands);
            }

            // Save turn to history
            this.conversationHistory.push(
                { role: 'user', content: messageText },
                { role: 'assistant', content: responseData.text, commands: responseData.commands, citations: responseData.citations }
            );
            this._saveSessionHistory();

        } catch (err) {
            console.error('[Copilot] Message processing error:', err);
            this.hideThinkingIndicator();
            this.appendErrorMessage('Unable to connect to Oceania Conversational Intelligence service.');
        } finally {
            this.isProcessing = false;
        }
    }

    /**
     * Closed Client-Side Command Switch
     * ONLY executes commands explicitly defined in Oceania's closed vocabulary.
     */
    executeApprovedCommands(commands) {
        commands.forEach((cmd) => {
            console.log(`🤖 [Copilot Executing Action]:`, cmd.action, cmd.params);

            switch (cmd.action) {
                case 'setVariable':
                    if (cmd.params && cmd.params.variable) {
                        this.state.set('currentVariable', cmd.params.variable);
                    }
                    break;

                case 'setDate':
                    if (cmd.params && cmd.params.date) {
                        const dt = new Date(cmd.params.date);
                        if (!isNaN(dt.getTime())) {
                            this.state.set('currentDate', dt);
                        }
                    }
                    break;

                case 'setDepth':
                    if (cmd.params && cmd.params.depth_m !== undefined) {
                        this.state.set('currentDepth', Number(cmd.params.depth_m));
                    }
                    break;

                case 'setSceneMode':
                    if (cmd.params && cmd.params.mode) {
                        this.state.set('sceneMode', cmd.params.mode);
                        if (window.globeEngine) {
                            window.globeEngine.setSceneMode(cmd.params.mode);
                        }
                    }
                    break;

                case 'panTo':
                    if (cmd.params && cmd.params.lat !== undefined && cmd.params.lon !== undefined) {
                        if (window.globeEngine) {
                            window.globeEngine.flyTo(cmd.params.lat, cmd.params.lon);
                        }
                    }
                    break;

                case 'selectFloat':
                    if (cmd.params && cmd.params.platform_id) {
                        if (window.argoLayerManager) {
                            window.argoLayerManager.selectFloatById(cmd.params.platform_id);
                        }
                    }
                    break;

                case 'toggleTrajectory':
                    if (cmd.params && cmd.params.on !== undefined) {
                        this.state.set('argoTrajectoryEnabled', Boolean(cmd.params.on));
                    }
                    break;

                case 'openAnalyticsWorkspace':
                    if (window.analyticsWorkspaceController) {
                        if (cmd.params && cmd.params.tab) {
                            window.analyticsWorkspaceController.switchTab(cmd.params.tab);
                        }
                        window.analyticsWorkspaceController.openWorkspace();
                    }
                    break;

                case 'closeAnalyticsWorkspace':
                    if (window.analyticsWorkspaceController) {
                        window.analyticsWorkspaceController.closeWorkspace();
                    }
                    break;

                case 'setColorblindMode':
                    if (cmd.params && cmd.params.on !== undefined) {
                        this.state.set('colorblindMode', Boolean(cmd.params.on));
                    }
                    break;

                default:
                    console.warn(`⚠️ [Copilot] Disallowed or unhandled action command: ${cmd.action}`);
            }
        });
    }

    appendUserMessage(text) {
        if (!this.dialogueBox) return;
        const msgEl = document.createElement('div');
        msgEl.className = 'ai-msg user-msg';
        msgEl.innerHTML = `<p>${this._escapeHtml(text)}</p>`;
        this.dialogueBox.appendChild(msgEl);
        this._scrollToBottom();
    }

    appendAssistantResponse(data) {
        if (!this.dialogueBox) return;
        const msgEl = document.createElement('div');
        msgEl.className = 'ai-msg assistant-msg';

        let html = `<div class="ai-content-body">${this._formatMarkdown(data.text)}</div>`;

        // Render verified citations
        if (data.citations && data.citations.length > 0) {
            html += `<div class="ai-citations-list">`;
            data.citations.forEach((cit) => {
                html += `
                    <a href="${this._escapeHtml(cit.url)}" target="_blank" rel="noopener noreferrer" class="citation-pill" title="${this._escapeHtml(cit.title)}">
                        <svg viewBox="0 0 16 16" width="10" height="10" fill="currentColor"><path d="M4.75 3.5a.75.75 0 00-.75.75v7.5c0 .414.336.75.75.75h6.5a.75.75 0 00.75-.75v-7.5a.75.75 0 00-.75-.75h-6.5zm7.25.75v7.5a1.75 1.75 0 01-1.75 1.75h-6.5A1.75 1.75 0 012.5 11.75v-7.5A1.75 1.75 0 014.25 2.5h6.5a1.75 1.75 0 011.75 1.75z"/></svg>
                        <span>${this._escapeHtml(cit.source || 'Citation')}</span>
                    </a>
                `;
            });
            html += `</div>`;
        }

        msgEl.innerHTML = html;
        this.dialogueBox.appendChild(msgEl);
        this._scrollToBottom();
    }

    appendErrorMessage(errText) {
        if (!this.dialogueBox) return;
        const msgEl = document.createElement('div');
        msgEl.className = 'ai-msg error-msg';
        msgEl.innerHTML = `<p>${this._escapeHtml(errText)}</p>`;
        this.dialogueBox.appendChild(msgEl);
        this._scrollToBottom();
    }

    showThinkingIndicator() {
        if (!this.dialogueBox) return;
        let thinkEl = document.getElementById('ai-thinking-indicator');
        if (!thinkEl) {
            thinkEl = document.createElement('div');
            thinkEl.id = 'ai-thinking-indicator';
            thinkEl.className = 'ai-thinking-pill';
            thinkEl.innerHTML = `<span>Thinking</span><span class="dot-1">.</span><span class="dot-2">.</span><span class="dot-3">.</span>`;
            this.dialogueBox.appendChild(thinkEl);
        }
        this._scrollToBottom();
    }

    hideThinkingIndicator() {
        const thinkEl = document.getElementById('ai-thinking-indicator');
        if (thinkEl && thinkEl.parentNode) {
            thinkEl.parentNode.removeChild(thinkEl);
        }
    }

    _scrollToBottom() {
        if (this.dialogueBox) {
            this.dialogueBox.scrollTop = this.dialogueBox.scrollHeight;
        }
    }

    _escapeHtml(str) {
        if (!str) return '';
        return str
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    _formatMarkdown(text) {
        if (!text) return '';
        let out = this._escapeHtml(text);

        // Headers: ### Header
        out = out.replace(/^### (.*?)$/gm, '<h4 class="ai-heading">$1</h4>');
        out = out.replace(/^## (.*?)$/gm, '<h3 class="ai-heading">$1</h3>');

        // Bold: **text**
        out = out.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Italic: *text*
        out = out.replace(/\*(.*?)\*/g, '<em>$1</em>');
        // Code: `code`
        out = out.replace(/`(.*?)`/g, '<code>$1</code>');

        // Bullet lists: - item
        out = out.replace(/^\s*-\s+(.*?)$/gm, '<li class="ai-list-item">$1</li>');
        out = out.replace(/(<li class="ai-list-item">.*?<\/li>)/gs, '<ul class="ai-list">$1</ul>');

        // Clean redundant adjacent </ul><ul class="ai-list">
        out = out.replace(/<\/ul>\s*<ul class="ai-list">/g, '');

        // Paragraphs & newlines
        out = out.replace(/\n\n+/g, '</p><p>');
        out = out.replace(/\n/g, '<br>');

        return out;
    }

    _saveSessionHistory() {
        try {
            sessionStorage.setItem(`oceania_chat_${this.sessionId}`, JSON.stringify(this.conversationHistory));
        } catch (e) {
            // Ignore storage errors
        }
    }

    _loadSessionHistory() {
        try {
            const raw = sessionStorage.getItem(`oceania_chat_${this.sessionId}`);
            if (raw) {
                this.conversationHistory = JSON.parse(raw);
            }
        } catch (e) {
            this.conversationHistory = [];
        }
    }
}

// Global Singleton Instance
window.aiCopilotController = new AICopilotController(window.appState);
