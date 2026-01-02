/**
 * PEAK AI API Client
 * Centralized service for Chatbot and Knowledge Ingestion
 */
const PEAK_API = (function () {
    const API_URL = window.RAG_BOT_CONFIG?.apiUrl || "http://localhost:8000";

    /**
     * Internal language detection
     */
    function detectLanguage(text) {
        // Normalize to NFC to handle decomposed characters (like 'a' + hook)
        const normalized = text.normalize('NFC').toLowerCase();
        // Regex includes all common Vietnamese accented characters
        const vnChars = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/;
        return vnChars.test(normalized) ? 'vi' : 'en';
    }

    /**
     * Send a query to the chatbot
     * @param {string} question 
     * @returns {Promise<Object>} The bot's response
     */
    async function query(question) {
        const language = detectLanguage(question);
        const response = await fetch(`${API_URL}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question: question,
                language: language
            })
        });
        if (!response.ok) throw new Error(`Query failed: ${response.statusText}`);
        return await response.json();
    }

    /**
     * List all physical document sources
     * @returns {Promise<Object>} List of filenames
     */
    async function listDocs() {
        const response = await fetch(`${API_URL}/knowledge/docs`);
        if (!response.ok) throw new Error(`List docs failed: ${response.statusText}`);
        return await response.json();
    }

    /**
     * Ingest a PDF file
     * @param {File} file 
     * @returns {Promise<Object>} Ingestion stats
     */
    async function ingestPdf(file) {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch(`${API_URL}/ingest`, {
            method: 'POST',
            body: formData
        });
        if (!response.ok) throw new Error(`PDF Ingestion failed: ${response.statusText}`);
        return await response.json();
    }

    /**
     * Ingest one or more URLs
     * @param {string[]} urls 
     * @returns {Promise<Object>}
     */
    async function ingestUrls(urls) {
        const response = await fetch(`${API_URL}/ingest-urls`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ urls })
        });
        if (!response.ok) throw new Error(`URL Ingestion failed: ${response.statusText}`);
        return await response.json();
    }

    /**
     * Update an existing URL source
     * @param {string} url 
     * @returns {Promise<Object>}
     */
    async function updateUrl(url) {
        const response = await fetch(`${API_URL}/ingest-url-update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        if (!response.ok) throw new Error(`URL Update failed: ${response.statusText}`);
        return await response.json();
    }

    /**
     * Delete a knowledge source (URL or PDF)
     * @param {string} source 
     * @returns {Promise<Object>}
     */
    async function deleteSource(source) {
        const response = await fetch(`${API_URL}/knowledge/source`, {
            method: 'DELETE',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ source })
        });
        if (!response.ok) throw new Error(`Delete failed: ${response.statusText}`);
        return await response.json();
    }

    return {
        query,
        listDocs,
        ingestPdf,
        ingestUrls,
        updateUrl,
        deleteSource
    };
})();
