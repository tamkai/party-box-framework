/**
 * Party Box Framework - Base Player Application
 *
 * Provides common functionality for player views.
 * Extend this in your game-specific player.js
 */

function basePlayerApp() {
    return {
        // Connection
        ws: null,
        roomId: '',
        clientId: localStorage.getItem('party_box_client_id') || 'P-' + Math.random().toString(36).substr(2, 9),

        // Join state
        hasJoined: false,
        nameInput: localStorage.getItem('party_box_player_name') || '',
        playerName: '',

        // Game state
        phase: 'LOBBY',
        players: {},
        config: {},
        gameState: null,

        // My state
        myScore: 0,
        hasAnswered: false,

        // Derived state (see updateDerivedState)
        myPlayer: null,
        otherPlayers: [],
        myRank: 0,        // 1-based, 0 if not in the players list
        isLobby: true,
        isWaiting: true,

        // Init guard
        _initialized: false,

        /**
         * Initialize the player application.
         * Call this in x-init.
         */
        init() {
            // Prevent double initialization
            if (this._initialized) {
                console.log('[PartyBox] Player already initialized, skipping');
                return;
            }
            this._initialized = true;

            // Extract room ID from URL
            const parts = window.location.pathname.split('/');
            this.roomId = parts[parts.length - 1] || parts[parts.length - 2];

            // Persist client ID
            if (!localStorage.getItem('party_box_client_id')) {
                localStorage.setItem('party_box_client_id', this.clientId);
            }

            console.log('[PartyBox] Player init:', this.roomId, this.clientId);

            this.connectWebSocket();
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
            const oldPhase = this.phase;

            this.phase = data.phase || 'LOBBY';
            this.players = data.players || {};
            this.config = data.config || {};
            this.gameState = data.game_state || null;

            // Check if I'm in the players list
            const me = this.players[this.clientId];
            if (me) {
                this.hasJoined = true;
                this.playerName = me.name;
                this.myScore = me.score || 0;
                this.hasAnswered = me.has_answered || false;
            } else if (this.hasJoined) {
                // Was joined but now not in list - game was reset
                this.hasJoined = false;
                this.hasAnswered = false;
            }

            this.updateDerivedState();

            // Phase change haptics
            if (this.phase !== oldPhase) {
                this.onPhaseChange(oldPhase, this.phase);
            }

            // Call game-specific update if defined
            if (typeof this.onStateUpdate === 'function') {
                this.onStateUpdate(data);
            }
        },

        /**
         * Handle phase changes.
         * Override for game-specific behavior.
         */
        onPhaseChange(oldPhase, newPhase) {
            if (newPhase === 'ANSWERING' || newPhase === 'INSTRUCTION') {
                this.vibrate(200);
            } else if (newPhase === 'RESULT') {
                this.vibrate([100, 50, 100]);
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
            console.log('[PartyBox] Sending:', type, data);
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(JSON.stringify({ type, data }));
            } else {
                console.warn('[PartyBox] WebSocket not open, cannot send:', type);
            }
        },

        /**
         * Join the game with a name.
         */
        joinGame() {
            if (!this.nameInput.trim()) return;

            localStorage.setItem('party_box_player_name', this.nameInput);
            this.sendMessage('JOIN', { name: this.nameInput });
            this.playerName = this.nameInput;
        },

        /**
         * Trigger device vibration.
         */
        vibrate(pattern) {
            if (navigator.vibrate) {
                navigator.vibrate(pattern);
            }
        },

        /**
         * Recalculate the derived values from the current state.
         *
         * These are plain data rather than getters: games extend this object
         * with spread syntax ({...basePlayerApp()}), which would copy a getter as
         * the fixed value it had at page load.
         */
        updateDerivedState() {
            const all = Object.values(this.players);

            this.myPlayer = this.players[this.clientId] || null;
            this.otherPlayers = all.filter(p => p.player_id !== this.clientId);
            this.myRank = all
                .sort((a, b) => (b.score || 0) - (a.score || 0))
                .findIndex(p => p.player_id === this.clientId) + 1;
            this.isLobby = this.phase === 'LOBBY';
            this.isWaiting = this.phase === 'LOBBY' ||
                (this.phase === 'ANSWERING' && this.hasAnswered) ||
                this.phase === 'JUDGING';
        }
    };
}

// Export for use in game-specific code
window.basePlayerApp = basePlayerApp;
