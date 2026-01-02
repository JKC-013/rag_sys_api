(function () {
    // 1. Create and Inject CSS
    const THEME_COLOR = "#E6B325";
    const style = document.createElement('style');
    style.innerHTML = `
        #rag-chat-container {
            position: fixed;
            bottom: 30px;
            right: 30px;
            z-index: 10000;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        #rag-chat-toggle {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background-color: ${THEME_COLOR};
            color: white;
            border: none;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.3s ease, background-color 0.3s ease;
        }
        #rag-chat-toggle:hover {
            transform: scale(1.05);
            background-color: #d4a21d;
        }
        #rag-chat-window {
            position: absolute;
            bottom: 80px;
            right: 0;
            width: 380px;
            height: 550px;
            background: white;
            border-radius: 16px;
            box-shadow: 0 12px 24px rgba(0,0,0,0.2);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            transition: all 0.3s cubic-bezier(0.18, 0.89, 0.32, 1.28);
            transform-origin: bottom right;
        }
        #rag-chat-window.hidden {
            opacity: 0;
            transform: scale(0.8) translateY(20px);
            pointer-events: none;
        }
        #rag-chat-header {
            background-color: ${THEME_COLOR};
            color: white;
            padding: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        #rag-chat-header h3 {
            margin: 0;
            font-size: 1.1rem;
            font-weight: 600;
        }
        #rag-chat-close {
            background: none;
            border: none;
            color: white;
            font-size: 24px;
            cursor: pointer;
            line-height: 1;
        }
        #rag-chat-messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            background-color: #FDFDFB;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .message {
            max-width: 80%;
            padding: 12px 16px;
            border-radius: 12px;
            font-size: 0.95rem;
            line-height: 1.4;
            white-space: pre-wrap;
        }
        .bot-message {
            background-color: #f1f1f1;
            color: #333;
            align-self: flex-start;
            border-bottom-left-radius: 2px;
        }
        .user-message {
            background-color: ${THEME_COLOR};
            color: white;
            align-self: flex-end;
            border-bottom-right-radius: 2px;
        }
        #rag-chat-input-area {
            padding: 15px;
            border-top: 1px solid #eee;
            display: flex;
            gap: 10px;
            background: white;
        }
        #rag-chat-input {
            flex: 1;
            border: 1px solid #ddd;
            border-radius: 24px;
            padding: 10px 18px;
            outline: none;
            font-size: 0.95rem;
        }
        #rag-chat-input:focus {
            border-color: ${THEME_COLOR};
        }
        #rag-chat-send {
            background-color: ${THEME_COLOR};
            color: white;
            border: none;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .loading::after {
            content: "•";
            animation: dots 1s steps(5, end) infinite;
        }
        #rag-chat-followups {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
            padding: 0 20px 15px 20px;
        }
        .followup-btn {
            background: white;
            border: 1px solid ${THEME_COLOR};
            color: ${THEME_COLOR};
            padding: 6px 12px;
            border-radius: 16px;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.2s ease;
            white-space: normal;
            text-align: left;
            max-width: 100%;
            line-height: 1.3;
        }
        .followup-btn:hover {
            background: ${THEME_COLOR};
            color: white;
        }
        .thank-you-btn {
            border-color: #666;
            color: #666;
        }
        .thank-you-btn:hover {
            background: #666;
            color: white;
            border-color: #666;
        }
        @keyframes dots {
            0%, 20% { content: "•"; }
            40% { content: "••"; }
            60% { content: "•••"; }
            80%, 100% { content: ""; }
        }
    `;
    document.head.appendChild(style);

    // 2. HTML Structure
    const widgetHTML = `
        <div id="rag-chat-container">
            <button id="rag-chat-toggle" aria-label="Open Chat">
                <svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
            </button>
            <div id="rag-chat-window" class="hidden">
                <div id="rag-chat-header">
                    <div>
                        <h3>Peaky Blender</h3>
                        <div style="font-size: 0.8rem; opacity: 0.9;">Always here to help</div>
                    </div>
                    <button id="rag-chat-close">&times;</button>
                </div>
                <div id="rag-chat-messages">
                    <div class="message bot-message">Welcome to Nhachill. How can I assist you with your dream house today?\n\nChào mừng đến với Nhachill. Tôi có thể giúp gì cho ngôi nhà mơ ước của bạn hôm nay?</div>
                </div>
                <div id="rag-chat-followups"></div>
                <div id="rag-chat-input-area">
                    <input type="text" id="rag-chat-input" placeholder="Ask anything..." />
                    <button id="rag-chat-send">
                        <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
                    </button>
                </div>
            </div>
        </div>
    `;

    const host = document.createElement('div');
    host.innerHTML = widgetHTML;
    document.body.appendChild(host);

    // 3. Elements
    const toggleBtn = document.getElementById('rag-chat-toggle');
    const closeBtn = document.getElementById('rag-chat-close');
    const windowEl = document.getElementById('rag-chat-window');
    const inputEl = document.getElementById('rag-chat-input');
    const sendBtn = document.getElementById('rag-chat-send');
    const messagesEl = document.getElementById('rag-chat-messages');

    function toggleChat() {
        windowEl.classList.toggle('hidden');
        if (!windowEl.classList.contains('hidden')) inputEl.focus();
    }

    toggleBtn.addEventListener('click', toggleChat);
    closeBtn.addEventListener('click', toggleChat);

    function addMessage(text, sender) {
        const msgDiv = document.createElement('div');
        msgDiv.classList.add('message', `${sender}-message`);

        if (sender === 'bot') {
            let html = text
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                .replace(/^[-*•] (.*)/gm, '<div style="margin-left: 12px; margin-top: 6px; margin-bottom: 6px;">• $1</div>')
                .replace(/\n\n/g, '<div style="margin-bottom:12px;"></div>')
                .replace(/\n/g, '<div style="margin-bottom:8px;"></div>');
            msgDiv.innerHTML = html;
        } else {
            msgDiv.textContent = text;
        }

        messagesEl.appendChild(msgDiv);
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function renderFollowUps(questions, language = 'en') {
        const followUpsContainer = document.getElementById('rag-chat-followups');
        followUpsContainer.innerHTML = '';

        if (questions && questions.length > 0) {
            // Hard limit to 2 from API results
            questions.slice(0, 2).forEach(q => {
                const btn = document.createElement('button');
                btn.classList.add('followup-btn');
                btn.textContent = q;
                btn.onclick = () => sendMessage(q);
                followUpsContainer.appendChild(btn);
            });
        }

        const thankYouBtn = document.createElement('button');
        thankYouBtn.classList.add('followup-btn', 'thank-you-btn');
        const isVN = (language === 'vi');
        thankYouBtn.textContent = isVN ? "Cảm ơn vì đã hỗ trợ." : "Thank you, that will be all.";
        thankYouBtn.onclick = () => sendMessage(thankYouBtn.textContent);
        followUpsContainer.appendChild(thankYouBtn);

        setTimeout(() => {
            messagesEl.scrollTop = messagesEl.scrollHeight;
            followUpsContainer.scrollIntoView({ behavior: 'smooth', block: 'end' });
        }, 100);
    }

    async function sendMessage(overrideText = null) {
        const isFromSuggestion = (typeof overrideText === 'string');
        const text = isFromSuggestion ? overrideText : inputEl.value.trim();
        if (!text) return;

        addMessage(text, 'user');
        if (!isFromSuggestion) inputEl.value = '';

        const followUpsContainer = document.getElementById('rag-chat-followups');
        if (followUpsContainer) followUpsContainer.innerHTML = '';

        // Local "Thank you" handling
        const vnTks = "cảm ơn vì đã hỗ trợ.";
        const enTks = "thank you, that will be all.";
        const lower = text.toLowerCase();
        if (lower === vnTks || lower === enTks || lower === "cảm ơn" || lower === "thank you") {
            setTimeout(() => {
                addMessage(lower.includes("cảm ơn") ? "Không có chi, có câu hỏi gì thì cứ hỏi tôi nhé." : "No problem, let me know if there is anything else I can help you.", 'bot');
            }, 500);
            return;
        }

        const loadingDiv = document.createElement('div');
        loadingDiv.classList.add('message', 'bot-message', 'loading');
        loadingDiv.textContent = 'Typing';
        messagesEl.appendChild(loadingDiv);
        messagesEl.scrollTop = messagesEl.scrollHeight;

        try {
            // Uses centralized PEAK_API client
            const data = await PEAK_API.query(text);
            if (messagesEl.contains(loadingDiv)) messagesEl.removeChild(loadingDiv);

            if (data.answer) {
                addMessage(data.answer, 'bot');
                // Detect language from the USER query so buttons match their current choice
                const vnChars = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i;
                const userLang = vnChars.test(text.normalize('NFC').toLowerCase()) ? 'vi' : 'en';
                renderFollowUps(data.follow_up_questions, userLang);
            } else {
                addMessage("I'm sorry, I couldn't find an answer.", 'bot');
            }
        } catch (e) {
            if (messagesEl.contains(loadingDiv)) messagesEl.removeChild(loadingDiv);
            addMessage("Service unavailable.", 'bot');
        }
    }

    sendBtn.addEventListener('click', sendMessage);
    inputEl.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });

})();
