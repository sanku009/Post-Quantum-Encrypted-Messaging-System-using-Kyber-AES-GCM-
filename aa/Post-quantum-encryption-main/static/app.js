/**
 * PCQ Messenger - WebSocket Client
 *
 * Browser Crypto Note:
 * ─────────────────────────────────────────────────────────────────────────
 * The server uses X25519 ECDH + Kyber-512 KEM. Browsers do not natively
 * support X25519 or Kyber via the WebCrypto API.
 *
 * As a browser-side demonstration substitute:
 *   - classical_pub: a real ECDH P-256 public key (exported as raw hex)
 *   - pq_pub: a placeholder string (Kyber requires liboqs / WASM, not yet
 *     available in standard browsers)
 *
 * For true end-to-end post-quantum encryption in the browser, a Kyber WASM
 * build (e.g. from liboqs-js) would be integrated here.
 * ─────────────────────────────────────────────────────────────────────────
 */

'use strict';

let ws = null;
let currentUser = username;   // injected by Flask template
let encryptionMode = 'hybrid';
let users = new Set();

// Holds the generated WebCrypto ECDH keypair (P-256, browser substitute for X25519)
let browserKeyPair = null;

// DOM Elements
const messagesContainer = document.getElementById('messagesContainer');
const messageForm = document.getElementById('messageForm');
const messageInput = document.getElementById('messageInput');
const userList = document.getElementById('userList');
const userCount = document.getElementById('userCount');
const connectionStatus = document.getElementById('connectionStatus');
const statusText = document.getElementById('statusText');
const encryptionModeSelect = document.getElementById('encryptionModeSelect');
const encryptionBadge = document.getElementById('encryptionMode');

/**
 * Generate a real ECDH P-256 keypair via the WebCrypto API.
 * Returns the public key as a lowercase hex string (uncompressed, 65 bytes → 130 hex chars).
 *
 * @returns {Promise<string>} Hex-encoded public key
 */
async function generateBrowserKeyPair() {
    browserKeyPair = await window.crypto.subtle.generateKey(
        { name: 'ECDH', namedCurve: 'P-256' },
        true,        // extractable
        ['deriveKey', 'deriveBits']
    );

    const rawPub = await window.crypto.subtle.exportKey('raw', browserKeyPair.publicKey);
    return Array.from(new Uint8Array(rawPub))
        .map(b => b.toString(16).padStart(2, '0'))
        .join('');
}

// ─── WebSocket Connection ──────────────────────────────────────────────────

async function connect() {
    // Generate real ECDH keypair before connecting so we can send it immediately
    let classicalPubHex;
    try {
        classicalPubHex = await generateBrowserKeyPair();
    } catch (e) {
        console.warn('WebCrypto ECDH not available, using placeholder:', e);
        classicalPubHex = 'browser_no_webcrypto';
    }

    ws = new WebSocket(serverUrl);  // serverUrl injected by Flask template

    ws.onopen = () => {
        console.log('Connected to server');
        updateConnectionStatus(true);

        // Register
        ws.send(JSON.stringify({ type: 'register', username: currentUser }));

        // Send real P-256 public key as classical_pub substitute.
        // pq_pub is a placeholder — Kyber requires WASM unavailable in standard browsers.
        ws.send(JSON.stringify({
            type: 'key_exchange',
            classical_pub: classicalPubHex,
            pq_pub: 'browser_placeholder_kyber_not_available'
        }));
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleMessage(data);
    };

    ws.onclose = () => {
        console.log('Disconnected from server');
        updateConnectionStatus(false);
        // Reconnect after 3 seconds
        setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
    };
}

// ─── Message Handling ─────────────────────────────────────────────────────

function handleMessage(data) {
    switch (data.type) {
        case 'welcome':      handleWelcome(data);    break;
        case 'user_joined':  handleUserJoined(data); break;
        case 'user_left':    handleUserLeft(data);   break;
        case 'message':      displayMessage(data);   break;
    }
}

function handleWelcome(data) {
    users = new Set(data.users);
    updateUserList();

    if (data.history && data.history.length > 0) {
        messagesContainer.innerHTML = '';
        data.history.forEach(msg => displayMessage(msg, false));
    }
}

function handleUserJoined(data) {
    users.add(data.username);
    updateUserList();
    displaySystemMessage(`${data.username} joined the chat`);
}

function handleUserLeft(data) {
    users.delete(data.username);
    updateUserList();
    displaySystemMessage(`${data.username} left the chat`);
}

// ─── Display Helpers ──────────────────────────────────────────────────────

function displayMessage(data, scroll = true) {
    const isOwn = data.from === currentUser;

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isOwn ? 'own' : ''}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = data.from[0].toUpperCase();

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    const headerDiv = document.createElement('div');
    headerDiv.className = 'message-header';

    const sender = document.createElement('span');
    sender.className = 'message-sender';
    sender.textContent = data.from;

    const mode = document.createElement('span');
    mode.className = 'message-mode';
    mode.textContent = getModeIcon(data.encryption_mode);

    headerDiv.appendChild(sender);
    headerDiv.appendChild(mode);

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = data.message;

    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(data.timestamp);

    contentDiv.appendChild(headerDiv);
    contentDiv.appendChild(bubble);
    contentDiv.appendChild(time);

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    messagesContainer.appendChild(messageDiv);

    if (scroll) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

function displaySystemMessage(text) {
    const div = document.createElement('div');
    div.className = 'system-message';
    div.textContent = text;
    messagesContainer.appendChild(div);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function updateUserList() {
    userList.innerHTML = '';
    userCount.textContent = users.size;

    users.forEach(user => {
        if (user === currentUser) return;

        const userItem = document.createElement('div');
        userItem.className = 'user-item';

        const avatar = document.createElement('div');
        avatar.className = 'user-avatar';
        avatar.textContent = user[0].toUpperCase();

        const name = document.createElement('div');
        name.className = 'user-name';
        name.textContent = user;

        userItem.appendChild(avatar);
        userItem.appendChild(name);
        userList.appendChild(userItem);
    });
}

function updateConnectionStatus(connected) {
    const statusDot = connectionStatus.querySelector('.status-dot');
    if (connected) {
        statusDot.classList.remove('disconnected');
        statusText.textContent = 'Connected';
    } else {
        statusDot.classList.add('disconnected');
        statusText.textContent = 'Disconnected';
    }
}

// ─── Message Input ────────────────────────────────────────────────────────

messageForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const message = messageInput.value.trim();
    if (!message || !ws || ws.readyState !== WebSocket.OPEN) return;

    ws.send(JSON.stringify({
        type: 'message',
        message: message,
        encryption_mode: encryptionMode
    }));

    displayMessage({
        from: currentUser,
        message: message,
        encryption_mode: encryptionMode,
        timestamp: new Date().toISOString()
    });

    messageInput.value = '';
});

encryptionModeSelect.addEventListener('change', (e) => {
    encryptionMode = e.target.value;
    encryptionBadge.textContent = getModeLabel(encryptionMode);
});

// ─── Utilities ────────────────────────────────────────────────────────────

function getModeIcon(mode) {
    const icons = { hybrid: '🛡️ Hybrid', pq: '🔐 PQ', classical: '🔑 Classical' };
    return icons[mode] || icons['hybrid'];
}

function getModeLabel(mode) {
    const labels = { hybrid: 'Hybrid', pq: 'Post-Quantum', classical: 'Classical' };
    return labels[mode] || labels['hybrid'];
}

function formatTime(timestamp) {
    return new Date(timestamp).toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

// ─── Bootstrap ────────────────────────────────────────────────────────────

connect();
