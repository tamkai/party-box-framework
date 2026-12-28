/**
 * Party Box Framework - Base Host Application
 *
 * Provides common functionality for host views.
 * Extend this in your game-specific host.js
 */

function baseHostApp() {
    return {
        // Connection
        ws: null,
        roomId: '',
        clientId: 'HOST-' + Math.random().toString(36).substr(2, 9),

        // State
        phase: 'LOBBY',
        players: {},
        config: {},
        gameState: null,

        // Derived state (see updateDerivedState)
        playerList: [],       // All players, for iteration
        playerCount: 0,       // Connected players only
        isLobby: true,
        isGameActive: false,  // Not in lobby or result

        // UI State
        joinUrl: '',
        localIp: '',

        // Init guard
        _initialized: false,

        /**
         * Initialize the host application.
         * Call this in x-init.
         */
        init() {
            // Prevent double initialization
            if (this._initialized) {
                console.log('[PartyBox] Host already initialized, skipping');
                return;
            }
            this._initialized = true;

            // Extract room ID from URL
            const parts = window.location.pathname.split('/');
            this.roomId = parts[parts.length - 1] || parts[parts.length - 2];

            // Build join URL
            this.localIp = window.PARTY_BOX_LOCAL_IP || window.location.hostname;
            const port = window.location.port ? ':' + window.location.port : '';
            this.joinUrl = `${window.location.protocol}//${this.localIp}${port}/play/${this.roomId}`;

            console.log('[PartyBox] Host init:', this.roomId);

            this.connectWebSocket();
            this.generateQRCode();
        },

        /**
         * Connect to WebSocket server.
         */
        connectWebSocket() {
            const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
            const url = `${proto}://${window.location.host}/ws/${this.roomId}/${this.clientId}`;

            console.log('[PartyBox] Connecting to:', url);
            this.ws = new WebSocket(url);

            this.ws.onopen = () => {
                console.log('[PartyBox] WebSocket connected');
            };

            this.ws.onmessage = (event) => {
                try {
                    const message = JSON.parse(event.data);
                    console.log('[PartyBox] Received:', message.type, message.data);
                    if (message.type === 'STATE_UPDATE') {
                        this.updateState(message.data);
                    } else {
                        this.handleCustomMessage(message);
                    }
                } catch (e) {
                    console.error('[PartyBox] Message parse error:', e);
                }
            };

            this.ws.onclose = () => {
                console.log('[PartyBox] WebSocket disconnected, reconnecting...');
                setTimeout(() => this.connectWebSocket(), 3000);
            };

            this.ws.onerror = (error) => {
                console.error('[PartyBox] WebSocket error:', error);
            };
        },

        /**
         * Update local state from server.
         * Override to add game-specific state handling.
         */
        updateState(data) {
            this.phase = data.phase || 'LOBBY';
            this.players = data.players || {};
            this.config = data.config || {};
            this.gameState = data.game_state || null;
            this.updateDerivedState();

            // Call game-specific update if defined
            if (typeof this.onStateUpdate === 'function') {
                this.onStateUpdate(data);
            }
        },

        /**
         * Handle custom (non-STATE_UPDATE) messages.
         * Override in game-specific code.
         */
        handleCustomMessage(message) {
            console.log('[PartyBox] Custom message:', message);
        },

        /**
         * Send a message to the server.
         */
        sendMessage(type, data = {}) {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(JSON.stringify({ type, data }));
            } else {
                console.warn('[PartyBox] WebSocket not open, cannot send:', type);
            }
        },

        /**
         * Start the game.
         */
        startGame() {
            this.sendMessage('START_GAME', {});
        },

        /**
         * Reset the game to lobby.
         */
        resetGame() {
            this.sendMessage('RESET_GAME', {});
        },

        /**
         * Update a config value.
         */
        updateConfig(key, value) {
            this.sendMessage('UPDATE_CONFIG', { key, value });
        },

        /**
         * Generate QR code for join URL.
         */
        generateQRCode() {
            setTimeout(() => {
                const container = document.getElementById('qrcode');
                if (container && typeof QRCode !== 'undefined') {
                    container.innerHTML = '';
                    new QRCode(container, {
                        text: this.joinUrl,
                        width: 180,
                        height: 180,
                        correctLevel: QRCode.CorrectLevel.M
                    });
                }
            }, 100);
        },

        /**
         * Copy join URL to clipboard.
         */
        copyJoinUrl() {
            navigator.clipboard.writeText(this.joinUrl).then(() => {
                alert('URLをコピーしました！');
            });
        },

        /**
         * Recalculate the derived values from the current state.
         *
         * These are plain data rather than getters: games extend this object
         * with spread syntax ({...baseHostApp()}), which would copy a getter as
         * the fixed value it had at page load.
         */
        updateDerivedState() {
            this.playerList = Object.values(this.players);
            this.playerCount = this.playerList.filter(p => p.is_connected).length;
            this.isLobby = this.phase === 'LOBBY';
            this.isGameActive = this.phase !== 'LOBBY' && this.phase !== 'RESULT';
        }
    };
}

// Export for use in game-specific code
window.baseHostApp = baseHostApp;
