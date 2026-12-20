(() => {
  // node_modules/@unicitylabs/sphere-sdk/dist/connect/chunks/chunk-RRU3EU2B.js
  var STORAGE_KEYS_ADDRESS = {
    /** Transfer outbox for this address (pre-flip key name; kept as the network-scoping witness) */
    OUTBOX: "outbox",
    /** Conversations for this address */
    CONVERSATIONS: "conversations",
    /** Messages for this address */
    MESSAGES: "messages",
    /** Group chat: joined groups for this address */
    GROUP_CHAT_GROUPS: "group_chat_groups",
    /** Group chat: messages for this address */
    GROUP_CHAT_MESSAGES: "group_chat_messages",
    /** Group chat: members for this address */
    GROUP_CHAT_MEMBERS: "group_chat_members",
    /** Group chat: processed event IDs for deduplication */
    GROUP_CHAT_PROCESSED_EVENTS: "group_chat_processed_events",
    /** Auto-return settings (pre-flip key name; kept as the network-scoping witness) */
    AUTO_RETURN: "auto_return",
    /** Auto-return dedup ledger (pre-flip key name; kept as the network-scoping witness) */
    AUTO_RETURN_LEDGER: "auto_return_ledger",
    /** Per-swap key prefix (pre-flip key name; kept as the network-scoping witness) */
    SWAP_RECORD_PREFIX: "swap:"
  };
  var NETWORK_SCOPED_ADDRESS_KEYS = [
    STORAGE_KEYS_ADDRESS.OUTBOX,
    STORAGE_KEYS_ADDRESS.AUTO_RETURN,
    STORAGE_KEYS_ADDRESS.AUTO_RETURN_LEDGER
  ];
  var NETWORK_SCOPED_ADDRESS_PREFIXES = [
    STORAGE_KEYS_ADDRESS.SWAP_RECORD_PREFIX,
    // 'swap:'
    "inv_ledger:"
    // the removed accounting module's invoice-ledger prefix (a network-scoping witness)
  ];
  var DEFAULT_BASE_PATH = "m/44'/0'/0'";
  var DEFAULT_DERIVATION_PATH = `${DEFAULT_BASE_PATH}/0/0`;
  var TEST_NOSTR_RELAYS = [
    "wss://nostr-relay.testnet.unicity.network"
  ];
  var DEFAULT_GROUP_RELAYS = [
    "wss://sphere-relay.unicity.network"
  ];
  var TESTNET2_UCT_COIN_ID = "f581d30f593e4b369d684a4563b5246f07b1d265f7178a2c0a82b81f39c24dc0";
  var NETWORKS = {
    mainnet: {
      name: "Mainnet",
      networkId: 1,
      // v3 state-transition gateway (networkId 1 comes from the trust base). apiKey is env-injected;
      // unlike testnet2's, a mainnet gateway key is a SECRET — never commit one.
      aggregatorUrl: "https://gateway.mainnet.unicity.network",
      // Mainnet has no relay of its own yet — it shares the testnet relay until one is stood up.
      // Consequence while shared: nametag bindings for both networks live in ONE namespace, and
      // since bindings carry no network the cross-network recipient guard can only signal (#734).
      nostrRelays: TEST_NOSTR_RELAYS,
      groupRelays: DEFAULT_GROUP_RELAYS,
      // Published, but currently only the non-fungible base token type — no fungible
      // coins yet, so those still miss the registry (decimals 0, symbol falls back to
      // six hex chars). Presentation only: the money path treats coinId as opaque bytes.
      tokenRegistryUrl: "https://raw.githubusercontent.com/unicitynetwork/unicity-ids/refs/heads/main/unicity-ids.mainnet.json",
      nftTokenType: "9f190eea6c8d7e1e564c35feb4c289add78be4bedb81bb77fe265e926e5493f4",
      // No UCT coin id is published for mainnet yet (its registry lists no fungible coin).
      nativeCoinIds: []
    },
    // v1 cutover: 'testnet' now POINTS AT TESTNET2 (the v2 gateway network). The
    // old goggregator testnet spoke the removed v1 protocol — a v2 engine cannot
    // run against it. 'testnet2' stays as an alias of the same configuration.
    testnet: {
      name: "Testnet",
      networkId: 4,
      // v2 state-transition gateway (networkId 4 comes from the trust base). apiKey is env-injected.
      aggregatorUrl: "https://gateway.testnet2.unicity.network",
      nostrRelays: TEST_NOSTR_RELAYS,
      // reuse testnet infra (shared relays/ipfs)
      groupRelays: DEFAULT_GROUP_RELAYS,
      tokenRegistryUrl: "https://raw.githubusercontent.com/unicitynetwork/unicity-ids/refs/heads/main/unicity-ids.testnet2.json",
      nftTokenType: "971a26eef0e3aeb22bd3e7d44c47ce963400037e8df42b50d4d44e1589f83826",
      nativeCoinIds: [TESTNET2_UCT_COIN_ID]
    },
    testnet2: {
      name: "Testnet",
      networkId: 4,
      // v2 state-transition gateway (networkId 4 comes from the trust base). apiKey is env-injected.
      aggregatorUrl: "https://gateway.testnet2.unicity.network",
      nostrRelays: TEST_NOSTR_RELAYS,
      // reuse testnet infra (shared relays/ipfs)
      groupRelays: DEFAULT_GROUP_RELAYS,
      tokenRegistryUrl: "https://raw.githubusercontent.com/unicitynetwork/unicity-ids/refs/heads/main/unicity-ids.testnet2.json",
      nftTokenType: "971a26eef0e3aeb22bd3e7d44c47ce963400037e8df42b50d4d44e1589f83826",
      nativeCoinIds: [TESTNET2_UCT_COIN_ID]
    }
  };
  var SPHERE_NETWORKS = {
    mainnet: { id: NETWORKS.mainnet.networkId, name: "mainnet" },
    testnet2: { id: NETWORKS.testnet2.networkId, name: "testnet2" }
  };
  var HOST_READY_TYPE = "sphere-connect:host-ready";
  var HOST_READY_TIMEOUT = 3e4;
  function majorOf(v) {
    return parseInt(String(v).split(".")[0], 10);
  }
  var SPHERE_CONNECT_NAMESPACE = "sphere-connect";
  var SPHERE_CONNECT_VERSION = "2.3";
  var RPC_METHODS = {
    GET_IDENTITY: "sphere_getIdentity",
    GET_BALANCE: "sphere_getBalance",
    GET_ASSETS: "sphere_getAssets",
    GET_FIAT_BALANCE: "sphere_getFiatBalance",
    GET_TOKENS: "sphere_getTokens",
    GET_HISTORY: "sphere_getHistory",
    RESOLVE: "sphere_resolve",
    SUBSCRIBE: "sphere_subscribe",
    UNSUBSCRIBE: "sphere_unsubscribe",
    DISCONNECT: "sphere_disconnect",
    GET_CONVERSATIONS: "sphere_getConversations",
    GET_MESSAGES: "sphere_getMessages",
    GET_DM_UNREAD_COUNT: "sphere_getDMUnreadCount",
    MARK_AS_READ: "sphere_markAsRead"
  };
  var INTENT_ACTIONS = {
    SEND: "send",
    DM: "dm",
    PAYMENT_REQUEST: "payment_request",
    RECEIVE: "receive",
    SIGN_MESSAGE: "sign_message",
    MINT: "mint",
    // #777: params { to, tokenId, memo? }. Named NFT rather than 'send_token':
    // coins are tokens too, so 'token' does not say which kind moves.
    SEND_NFT: "send_nft",
    // Connect 2.3: params MintNftIntentParams, result MintNftIntentResult (connect/nft-wire.ts).
    MINT_NFT: "mint_nft"
  };
  var ERROR_CODES = {
    // Standard JSON-RPC
    PARSE_ERROR: -32700,
    INVALID_REQUEST: -32600,
    METHOD_NOT_FOUND: -32601,
    INVALID_PARAMS: -32602,
    INTERNAL_ERROR: -32603,
    // Sphere Connect (4xxx)
    NOT_CONNECTED: 4001,
    PERMISSION_DENIED: 4002,
    USER_REJECTED: 4003,
    SESSION_EXPIRED: 4004,
    ORIGIN_BLOCKED: 4005,
    RATE_LIMITED: 4006,
    UNSUPPORTED_PROTOCOL_VERSION: 4007,
    // Connect MAJOR mismatch (incompatible era)
    INCOMPATIBLE_NETWORK: 4008,
    // dApp targets a different network than the wallet
    // Wallet locked; THE SESSION IS STILL ALIVE. A QUERY may be retried after wallet:unlocked.
    // An INTENT already delegated to the wallet is NEVER answered with this code — it gets
    // INTENT_OUTCOME_UNKNOWN (4201) instead, because a retry could double-spend.
    WALLET_LOCKED: 4009,
    INSUFFICIENT_BALANCE: 4100,
    INVALID_RECIPIENT: 4101,
    TRANSFER_FAILED: 4102,
    INTENT_CANCELLED: 4200,
    /**
     * The intent was DELEGATED to the wallet and the host lost track of the answer — a host
     * deadline fired, or the wallet locked / logged out mid-flight. **The outcome is UNKNOWN:
     * the money may or may not have moved.**
     *
     * A dApp MUST NOT retry on this code. Reconcile out of band (poll the recipient, the
     * aggregator, or your own backend) and only then decide.
     *
     * This code exists because every other answer would be a lie. `INTENT_CANCELLED` (4200)
     * asserts the user declined and nothing happened; `WALLET_LOCKED` (4009) invites a retry
     * after the unlock. Sending either for an intent the wallet had already submitted is how a
     * paid-but-not-credited order — and then a double spend on retry — happens.
     */
    INTENT_OUTCOME_UNKNOWN: 4201
  };
  var WALLET_EVENTS = {
    /** Wallet is LOCKED — the session is STILL ALIVE. Requests are answered
     *  WALLET_LOCKED (4009) until `wallet:unlocked`. The dApp must NOT disconnect,
     *  must NOT clear its sessionId, and must NOT re-handshake.
     *  Payload: {@link WalletLockedPayload}. Pushed by ConnectHost.setLocked() and
     *  immediately after a handshake response carrying `locked: true`. */
    LOCKED: "wallet:locked",
    /** Wallet was unlocked — the SAME session continues: no re-handshake, no re-approval,
     *  no re-subscribe (the host re-arms the dApp's subscriptions before pushing this).
     *  Payload: {@link WalletUnlockedPayload} — carries the CURRENT identity, which may
     *  differ from the one the dApp connected with. Pushed by ConnectHost.updateSphere()
     *  on the locked -> live edge only. */
    UNLOCKED: "wallet:unlocked",
    /** The session is GONE (logout, wallet deleted, dApp sphere_disconnect, expiry seen at
     *  unlock, a different seed behind the lock screen, host destroy).
     *  The dApp must clear its session and re-handshake to continue. Unlocking does not cure it.
     *  Payload: {@link WalletDisconnectedPayload}. Pushed by ConnectHost.revokeSession(). */
    DISCONNECTED: "wallet:disconnected",
    /** Active wallet address changed. dApp should update displayed identity.
     *  Pushed automatically by ConnectHost — no sphere_subscribe needed. */
    IDENTITY_CHANGED: "identity:changed"
  };
  var AUTO_PUSHED_EVENTS = [
    WALLET_EVENTS.LOCKED,
    WALLET_EVENTS.UNLOCKED,
    WALLET_EVENTS.DISCONNECTED,
    WALLET_EVENTS.IDENTITY_CHANGED
  ];
  function isAutoPushedEvent(event) {
    return AUTO_PUSHED_EVENTS.includes(event);
  }
  function isSphereConnectMessage(msg) {
    if (!msg || typeof msg !== "object") return false;
    const m = msg;
    if (m.ns !== SPHERE_CONNECT_NAMESPACE) return false;
    if (m.type === "handshake") return true;
    if (typeof m.v !== "string") return false;
    return majorOf(m.v) === majorOf(SPHERE_CONNECT_VERSION);
  }
  function createRequestId() {
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
      return crypto.randomUUID();
    }
    return `${Date.now()}-${Math.random().toString(36).slice(2, 11)}`;
  }
  var LOGGER_KEY = "__sphere_sdk_logger__";
  function getState() {
    const g = globalThis;
    if (!g[LOGGER_KEY]) {
      g[LOGGER_KEY] = { debug: false, tags: {}, handler: null };
    }
    return g[LOGGER_KEY];
  }
  function isEnabled(tag) {
    const state = getState();
    if (tag in state.tags) return state.tags[tag];
    return state.debug;
  }
  var logger = {
    /**
     * Configure the logger. Can be called multiple times (last write wins).
     * Typically called by createBrowserProviders(), createNodeProviders(), or Sphere.init().
     */
    configure(config) {
      const state = getState();
      if (config.debug !== void 0) state.debug = config.debug;
      if (config.handler !== void 0) state.handler = config.handler;
    },
    /**
     * Enable/disable debug logging for a specific tag.
     * Per-tag setting overrides the global debug flag.
     *
     * @example
     * ```ts
     * logger.setTagDebug('Nostr', true);  // enable only Nostr logs
     * logger.setTagDebug('Nostr', false); // disable Nostr logs even if global debug=true
     * ```
     */
    setTagDebug(tag, enabled) {
      getState().tags[tag] = enabled;
    },
    /**
     * Clear per-tag override, falling back to global debug flag.
     */
    clearTagDebug(tag) {
      delete getState().tags[tag];
    },
    /** Returns true if debug mode is enabled for the given tag (or globally). */
    isDebugEnabled(tag) {
      if (tag) return isEnabled(tag);
      return getState().debug;
    },
    /**
     * Debug-level log. Only shown when debug is enabled (globally or for this tag).
     * Use for detailed operational information.
     */
    debug(tag, message, ...args) {
      if (!isEnabled(tag)) return;
      const state = getState();
      if (state.handler) {
        state.handler("debug", tag, message, ...args);
      } else {
        console.log(`[${tag}]`, message, ...args);
      }
    },
    /**
     * Warning-level log. ALWAYS shown regardless of debug flag.
     * Use for important but non-critical issues (timeouts, retries, degraded state).
     */
    warn(tag, message, ...args) {
      const state = getState();
      if (state.handler) {
        state.handler("warn", tag, message, ...args);
      } else {
        console.warn(`[${tag}]`, message, ...args);
      }
    },
    /**
     * Error-level log. ALWAYS shown regardless of debug flag.
     * Use for critical failures that should never be silenced.
     */
    error(tag, message, ...args) {
      const state = getState();
      if (state.handler) {
        state.handler("error", tag, message, ...args);
      } else {
        console.error(`[${tag}]`, message, ...args);
      }
    },
    /** Reset all logger state (debug flag, tags, handler). Primarily for tests. */
    reset() {
      const g = globalThis;
      delete g[LOGGER_KEY];
    }
  };

  // node_modules/@unicitylabs/sphere-sdk/dist/connect/chunks/chunk-ZNIQ5244.js
  var PERMISSION_SCOPES = {
    IDENTITY_READ: "identity:read",
    BALANCE_READ: "balance:read",
    TOKENS_READ: "tokens:read",
    HISTORY_READ: "history:read",
    EVENTS_SUBSCRIBE: "events:subscribe",
    RESOLVE_PEER: "resolve:peer",
    TRANSFER_REQUEST: "transfer:request",
    DM_REQUEST: "dm:request",
    DM_READ: "dm:read",
    DM_MANAGE: "dm:manage",
    PAYMENT_REQUEST: "payment:request",
    SIGN_REQUEST: "sign:request",
    MINT_REQUEST: "mint:request",
    /** #777: moving a coinless token (an NFT). Distinct from transfer:request. */
    NFT_TRANSFER: "nft:transfer",
    /** Minting an NFT signs dApp-chosen content as the user; mint:request and nft:transfer do not imply it. */
    NFT_MINT: "nft:mint"
  };
  var ALL_PERMISSIONS = Object.values(PERMISSION_SCOPES);
  var DEFAULT_PERMISSIONS = [
    PERMISSION_SCOPES.IDENTITY_READ
  ];
  var METHOD_PERMISSIONS = {
    [RPC_METHODS.GET_IDENTITY]: PERMISSION_SCOPES.IDENTITY_READ,
    [RPC_METHODS.GET_BALANCE]: PERMISSION_SCOPES.BALANCE_READ,
    [RPC_METHODS.GET_ASSETS]: PERMISSION_SCOPES.BALANCE_READ,
    [RPC_METHODS.GET_FIAT_BALANCE]: PERMISSION_SCOPES.BALANCE_READ,
    [RPC_METHODS.GET_TOKENS]: PERMISSION_SCOPES.TOKENS_READ,
    [RPC_METHODS.GET_HISTORY]: PERMISSION_SCOPES.HISTORY_READ,
    [RPC_METHODS.RESOLVE]: PERMISSION_SCOPES.RESOLVE_PEER,
    [RPC_METHODS.SUBSCRIBE]: PERMISSION_SCOPES.EVENTS_SUBSCRIBE,
    [RPC_METHODS.UNSUBSCRIBE]: PERMISSION_SCOPES.EVENTS_SUBSCRIBE,
    [RPC_METHODS.GET_CONVERSATIONS]: PERMISSION_SCOPES.DM_READ,
    [RPC_METHODS.GET_MESSAGES]: PERMISSION_SCOPES.DM_READ,
    [RPC_METHODS.GET_DM_UNREAD_COUNT]: PERMISSION_SCOPES.DM_READ,
    [RPC_METHODS.MARK_AS_READ]: PERMISSION_SCOPES.DM_MANAGE
  };
  var INTENT_PERMISSIONS = {
    [INTENT_ACTIONS.SEND]: PERMISSION_SCOPES.TRANSFER_REQUEST,
    [INTENT_ACTIONS.DM]: PERMISSION_SCOPES.DM_REQUEST,
    [INTENT_ACTIONS.PAYMENT_REQUEST]: PERMISSION_SCOPES.PAYMENT_REQUEST,
    [INTENT_ACTIONS.RECEIVE]: PERMISSION_SCOPES.IDENTITY_READ,
    [INTENT_ACTIONS.SIGN_MESSAGE]: PERMISSION_SCOPES.SIGN_REQUEST,
    [INTENT_ACTIONS.MINT]: PERMISSION_SCOPES.MINT_REQUEST,
    [INTENT_ACTIONS.SEND_NFT]: PERMISSION_SCOPES.NFT_TRANSFER,
    [INTENT_ACTIONS.MINT_NFT]: PERMISSION_SCOPES.NFT_MINT
  };
  var SDK_VERSION = "0.19.2";

  // node_modules/@unicitylabs/sphere-sdk/dist/connect/chunks/chunk-DGIU7T7H.js
  var ConnectError = class extends Error {
    constructor(message, code, data) {
      super(message);
      this.code = code;
      this.data = data;
      this.name = "ConnectError";
    }
  };
  var DEFAULT_TIMEOUT = 3e4;
  var DEFAULT_INTENT_TIMEOUT = 12e4;
  var ConnectClient = class {
    transport;
    dapp;
    requestedPermissions;
    timeout;
    intentTimeout;
    resumeSessionId;
    silent;
    network;
    sessionId = null;
    grantedPermissions = [];
    identity = null;
    walletNet = null;
    walletProto = null;
    locked = false;
    connected = false;
    pendingRequests = /* @__PURE__ */ new Map();
    eventHandlers = /* @__PURE__ */ new Map();
    unsubscribeTransport = null;
    // Handshake resolver (one-shot)
    handshakeResolver = null;
    constructor(config) {
      this.transport = config.transport;
      this.dapp = config.dapp;
      this.requestedPermissions = config.permissions ?? [...ALL_PERMISSIONS];
      this.timeout = config.timeout ?? DEFAULT_TIMEOUT;
      this.intentTimeout = config.intentTimeout ?? DEFAULT_INTENT_TIMEOUT;
      this.resumeSessionId = config.resumeSessionId ?? null;
      this.silent = config.silent ?? false;
      this.network = config.network;
    }
    // ===========================================================================
    // Connection
    // ===========================================================================
    /** Connect to the wallet. Returns session info and public identity. */
    async connect() {
      this.unsubscribeTransport = this.transport.onMessage(this.handleMessage.bind(this));
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          this.handshakeResolver = null;
          reject(new Error("Connection timeout"));
        }, this.timeout);
        this.handshakeResolver = { resolve, reject, timer };
        this.transport.send({
          ns: SPHERE_CONNECT_NAMESPACE,
          v: SPHERE_CONNECT_VERSION,
          type: "handshake",
          direction: "request",
          permissions: this.requestedPermissions,
          dapp: this.dapp,
          sdkVersion: SDK_VERSION,
          ...this.network ? { network: this.network } : {},
          ...this.resumeSessionId ? { sessionId: this.resumeSessionId } : {},
          ...this.silent ? { silent: true } : {}
        });
      });
    }
    /** Disconnect from the wallet */
    async disconnect() {
      if (this.connected) {
        try {
          await this.query(RPC_METHODS.DISCONNECT);
        } catch {
        }
      }
      this.cleanup();
    }
    /** Whether currently connected */
    get isConnected() {
      return this.connected;
    }
    /** Granted permission scopes */
    get permissions() {
      return this.grantedPermissions;
    }
    /** Current session ID */
    get session() {
      return this.sessionId;
    }
    /** Public identity received during handshake */
    get walletIdentity() {
      return this.identity;
    }
    /** Wallet's active network, received during handshake. */
    get walletNetwork() {
      return this.walletNet;
    }
    /**
     * The wallet's Connect protocol version, captured from the handshake response `v`.
     * Null before the first handshake response and after a disconnect.
     *
     * Feature-detect with it: compare against '2.1' to decide whether the wallet can be
     * trusted to send wallet:unlocked / wallet:disconnected. A Connect 2.0 wallet destroys
     * the session on lock and never emits either, so a dApp waiting for them against one
     * waits forever.
     *
     * CAVEAT: on an ERROR response the host echoes the dApp's own `v` back
     * (ConnectHost.sendHandshakeResponse), so after a refused connection this may be the
     * dApp's version rather than the wallet's. Only trust it after a successful handshake.
     */
    get walletProtocol() {
      return this.walletProto;
    }
    /**
     * Whether the wallet was locked at the last handshake or lifecycle event.
     * A locked client is still CONNECTED: `isConnected` stays true and `session` stays valid.
     * Requests answer WALLET_LOCKED (4009) until `wallet:unlocked` arrives on the SAME
     * session — do not disconnect, do not clear the session, do not re-handshake.
     */
    get walletLocked() {
      return this.locked;
    }
    // ===========================================================================
    // Query (read data)
    // ===========================================================================
    /** Send a query request and return the result */
    async query(method, params) {
      if (!this.connected) throw new ConnectError("Not connected", ERROR_CODES.NOT_CONNECTED);
      const id = createRequestId();
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          this.pendingRequests.delete(id);
          reject(new Error(`Query timeout: ${method}`));
        }, this.timeout);
        this.pendingRequests.set(id, {
          resolve,
          reject,
          timer,
          kind: "query"
        });
        this.transport.send({
          ns: SPHERE_CONNECT_NAMESPACE,
          v: SPHERE_CONNECT_VERSION,
          type: "request",
          id,
          method,
          params
        });
      });
    }
    // ===========================================================================
    // Intent (trigger wallet UI)
    // ===========================================================================
    /** Send an intent request. The wallet will open its UI for user confirmation. */
    async intent(action, params) {
      if (!this.connected) throw new ConnectError("Not connected", ERROR_CODES.NOT_CONNECTED);
      const id = createRequestId();
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          this.pendingRequests.delete(id);
          reject(
            new ConnectError(
              `Intent outcome unknown \u2014 do not retry; reconcile before acting: ${action}`,
              ERROR_CODES.INTENT_OUTCOME_UNKNOWN
            )
          );
        }, this.intentTimeout);
        this.pendingRequests.set(id, {
          resolve,
          reject,
          timer,
          kind: "intent"
        });
        this.transport.send({
          ns: SPHERE_CONNECT_NAMESPACE,
          v: SPHERE_CONNECT_VERSION,
          type: "intent",
          id,
          action,
          params
        });
      });
    }
    // ===========================================================================
    // Events
    // ===========================================================================
    /** Subscribe to a wallet event. Returns unsubscribe function. */
    on(event, handler) {
      if (!this.eventHandlers.has(event)) {
        this.eventHandlers.set(event, /* @__PURE__ */ new Set());
        if (this.connected && !isAutoPushedEvent(event)) {
          this.query(RPC_METHODS.SUBSCRIBE, { event }).catch((err) => logger.debug("Connect", "Event subscription failed", err));
        }
      }
      this.eventHandlers.get(event).add(handler);
      return () => {
        const handlers = this.eventHandlers.get(event);
        if (handlers) {
          handlers.delete(handler);
          if (handlers.size === 0) {
            this.eventHandlers.delete(event);
            if (this.connected && !isAutoPushedEvent(event)) {
              this.query(RPC_METHODS.UNSUBSCRIBE, { event }).catch((err) => logger.debug("Connect", "Event unsubscription failed", err));
            }
          }
        }
      };
    }
    // ===========================================================================
    // Message Handling
    // ===========================================================================
    handleMessage(msg) {
      if (msg.type === "handshake" && msg.direction === "response") {
        this.handleHandshakeResponse(msg);
        return;
      }
      if (msg.type === "response") {
        this.handlePendingResponse(msg.id, msg.result, msg.error);
        return;
      }
      if (msg.type === "intent_result") {
        this.handlePendingResponse(msg.id, msg.result, msg.error);
        return;
      }
      if (msg.type === "event") {
        if (!this.connected || !this.sessionId) {
          logger.warn("Connect", `Ignoring wallet event before a session exists: ${msg.event}`);
          return;
        }
        if (msg.event === WALLET_EVENTS.LOCKED) {
          this.locked = true;
        } else if (msg.event === WALLET_EVENTS.UNLOCKED) {
          this.locked = false;
          const identity2 = msg.data?.identity;
          if (identity2) this.identity = identity2;
        } else if (msg.event === WALLET_EVENTS.DISCONNECTED) {
          this.connected = false;
        } else if (msg.event === WALLET_EVENTS.IDENTITY_CHANGED) {
          const data = msg.data;
          if (data && typeof data.chainPubkey === "string") this.identity = data;
        }
        this.dispatchEvent(msg.event, msg.data);
        if (msg.event === WALLET_EVENTS.DISCONNECTED) {
          this.cleanup();
        }
      }
    }
    dispatchEvent(event, data) {
      const handlers = this.eventHandlers.get(event);
      if (!handlers) return;
      for (const handler of handlers) {
        try {
          handler(data);
        } catch (err) {
          logger.debug("Connect", "Event handler error", err);
        }
      }
    }
    handleHandshakeResponse(msg) {
      if (!this.handshakeResolver) return;
      clearTimeout(this.handshakeResolver.timer);
      const m = msg;
      this.walletProto = msg.v ?? null;
      if (m.error) {
        this.handshakeResolver.reject(new ConnectError(m.error.message, m.error.code, m.error.data));
        this.handshakeResolver = null;
        return;
      }
      if (msg.sessionId && msg.identity) {
        this.sessionId = msg.sessionId;
        this.grantedPermissions = msg.permissions;
        this.identity = msg.identity;
        this.walletNet = m.network ?? null;
        this.locked = m.locked === true;
        this.connected = true;
        if (m.warning) logger.warn("Connect", "Wallet deprecation notice", m.warning.message);
        this.handshakeResolver.resolve({
          sessionId: msg.sessionId,
          permissions: this.grantedPermissions,
          identity: msg.identity,
          // A resume DURING a lock succeeds: the dApp is connected on the same session and
          // must not re-handshake. It will get wallet:unlocked when the user unlocks.
          ...this.locked ? { locked: true } : {}
        });
      } else {
        this.handshakeResolver.reject(new Error("Connection rejected by wallet"));
      }
      this.handshakeResolver = null;
    }
    handlePendingResponse(id, result, error) {
      const pending = this.pendingRequests.get(id);
      if (!pending) return;
      clearTimeout(pending.timer);
      this.pendingRequests.delete(id);
      if (error) {
        pending.reject(new ConnectError(error.message, error.code, error.data));
      } else {
        pending.resolve(result);
      }
    }
    // ===========================================================================
    // Cleanup
    // ===========================================================================
    cleanup() {
      if (this.unsubscribeTransport) {
        this.unsubscribeTransport();
        this.unsubscribeTransport = null;
      }
      if (this.handshakeResolver) {
        clearTimeout(this.handshakeResolver.timer);
        this.handshakeResolver.reject(new ConnectError("Disconnected", ERROR_CODES.NOT_CONNECTED));
        this.handshakeResolver = null;
      }
      for (const [, pending] of this.pendingRequests) {
        clearTimeout(pending.timer);
        pending.reject(
          pending.kind === "intent" ? new ConnectError(
            "Intent outcome unknown \u2014 do not retry; reconcile before acting",
            ERROR_CODES.INTENT_OUTCOME_UNKNOWN
          ) : new ConnectError("Disconnected", ERROR_CODES.NOT_CONNECTED)
        );
      }
      this.pendingRequests.clear();
      this.eventHandlers.clear();
      this.connected = false;
      this.sessionId = null;
      this.grantedPermissions = [];
      this.identity = null;
      this.walletNet = null;
      this.walletProto = null;
      this.locked = false;
    }
  };

  // node_modules/@unicitylabs/sphere-sdk/dist/impl/browser/connect/index.js
  var POPUP_CLOSE_CHECK_INTERVAL = 1e3;
  function originOf(targetOrigin) {
    if (targetOrigin === "*") return null;
    try {
      return [new URL(targetOrigin).origin];
    } catch {
      return null;
    }
  }
  var PostMessageTransport = class _PostMessageTransport {
    targetWindow;
    targetOrigin;
    allowedOrigins;
    handlers = /* @__PURE__ */ new Set();
    listener = null;
    popupCheckInterval = null;
    onPopupClosed = null;
    constructor(targetWindow, targetOrigin, allowedOrigins) {
      this.targetWindow = targetWindow;
      this.targetOrigin = targetOrigin;
      this.allowedOrigins = allowedOrigins ? new Set(allowedOrigins) : null;
      this.listener = (event) => {
        if (event.source && event.source !== this.targetWindow) {
          return;
        }
        if (this.allowedOrigins && !this.allowedOrigins.has("*") && !this.allowedOrigins.has(event.origin)) {
          return;
        }
        if (!isSphereConnectMessage(event.data)) {
          return;
        }
        for (const handler of this.handlers) {
          try {
            handler(event.data);
          } catch {
          }
        }
      };
      window.addEventListener("message", this.listener);
    }
    // ===========================================================================
    // Factory Methods
    // ===========================================================================
    /**
     * Create transport for the HOST side (wallet).
     *
     * iframe mode: target = iframe.contentWindow
     * popup mode:  target = window.opener
     */
    static forHost(target, options) {
      const targetWindow = target instanceof HTMLIFrameElement ? target.contentWindow : target;
      const targetOrigin = options.allowedOrigins[0] === "*" ? "*" : options.allowedOrigins[0];
      return new _PostMessageTransport(targetWindow, targetOrigin, options.allowedOrigins);
    }
    /**
     * Create transport for the CLIENT side (dApp).
     *
     * iframe mode: target defaults to window.parent
     * popup mode:  target = popup window (from window.open())
     */
    static forClient(options) {
      const target = options?.target ?? window.parent;
      const targetOrigin = options?.targetOrigin ?? "*";
      const allowedOrigins = originOf(targetOrigin);
      const transport = new _PostMessageTransport(target, targetOrigin, allowedOrigins);
      if (options?.target && options.target !== window.parent) {
        transport.startPopupCloseDetection(options.target);
      }
      return transport;
    }
    // ===========================================================================
    // ConnectTransport Interface
    // ===========================================================================
    send(message) {
      try {
        this.targetWindow.postMessage(message, this.targetOrigin);
      } catch {
      }
    }
    onMessage(handler) {
      this.handlers.add(handler);
      return () => {
        this.handlers.delete(handler);
      };
    }
    destroy() {
      if (this.listener) {
        window.removeEventListener("message", this.listener);
        this.listener = null;
      }
      if (this.popupCheckInterval) {
        clearInterval(this.popupCheckInterval);
        this.popupCheckInterval = null;
      }
      this.handlers.clear();
    }
    // ===========================================================================
    // Popup Close Detection
    // ===========================================================================
    /** Register a callback for when the popup window closes */
    onClose(callback) {
      this.onPopupClosed = callback;
    }
    startPopupCloseDetection(popup) {
      this.popupCheckInterval = setInterval(() => {
        if (popup.closed) {
          if (this.popupCheckInterval) {
            clearInterval(this.popupCheckInterval);
            this.popupCheckInterval = null;
          }
          if (this.onPopupClosed) {
            this.onPopupClosed();
          }
        }
      }, POPUP_CLOSE_CHECK_INTERVAL);
    }
  };
  var EXT_MSG_TO_HOST = "sphere-connect-ext:tohost";
  var EXT_MSG_TO_CLIENT = "sphere-connect-ext:toclient";
  function isExtensionConnectEnvelope(data) {
    return typeof data === "object" && data !== null && "type" in data && (data.type === EXT_MSG_TO_HOST || data.type === EXT_MSG_TO_CLIENT) && "payload" in data && isSphereConnectMessage(data.payload);
  }
  var ExtensionClientTransport = class {
    handlers = /* @__PURE__ */ new Set();
    listener = null;
    constructor() {
      this.listener = (event) => {
        if (!isExtensionConnectEnvelope(event.data)) return;
        if (event.data.type !== EXT_MSG_TO_CLIENT) return;
        for (const handler of this.handlers) {
          try {
            handler(event.data.payload);
          } catch {
          }
        }
      };
      window.addEventListener("message", this.listener);
    }
    send(message) {
      const envelope = {
        type: EXT_MSG_TO_HOST,
        payload: message
      };
      window.postMessage(envelope, "*");
    }
    onMessage(handler) {
      this.handlers.add(handler);
      return () => {
        this.handlers.delete(handler);
      };
    }
    destroy() {
      if (this.listener) {
        window.removeEventListener("message", this.listener);
        this.listener = null;
      }
      this.handlers.clear();
    }
  };
  var ExtensionHostTransport = class {
    handlers = /* @__PURE__ */ new Set();
    // tabId of the currently connected dApp tab (used to send responses back)
    activeTabId = null;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    chromeListener = null;
    chromeApi;
    constructor(chromeApi) {
      this.chromeApi = chromeApi;
      this.chromeListener = (message, sender) => {
        if (!isExtensionConnectEnvelope(message)) return;
        if (message.type !== EXT_MSG_TO_HOST) return;
        if (sender.tab?.id !== void 0) {
          this.activeTabId = sender.tab.id;
        }
        const payload = message.payload;
        for (const handler of this.handlers) {
          try {
            handler(payload);
          } catch {
          }
        }
      };
      this.chromeApi.onMessage.addListener(this.chromeListener);
    }
    send(message) {
      if (this.activeTabId === null) return;
      const envelope = {
        type: EXT_MSG_TO_CLIENT,
        payload: message
      };
      try {
        this.chromeApi.tabs.sendMessage(this.activeTabId, envelope);
      } catch {
      }
    }
    onMessage(handler) {
      this.handlers.add(handler);
      return () => {
        this.handlers.delete(handler);
      };
    }
    destroy() {
      if (this.chromeListener) {
        this.chromeApi.onMessage.removeListener(this.chromeListener);
        this.chromeListener = null;
      }
      this.handlers.clear();
      this.activeTabId = null;
    }
  };
  var ExtensionTransport = {
    /**
     * Create transport for the CLIENT side (dApp page / inject script).
     * Sends via window.postMessage; receives via window.postMessage from content script.
     */
    forClient() {
      return new ExtensionClientTransport();
    },
    /**
     * Create transport for the HOST side (extension background service worker).
     * Receives via chrome.runtime.onMessage; sends via chrome.tabs.sendMessage.
     *
     * @param chromeApi - Pass `chrome` from the extension background context,
     *   or a mock for unit tests.
     */
    forHost(chromeApi) {
      return new ExtensionHostTransport(chromeApi);
    }
  };
  function isInIframe() {
    try {
      return window.parent !== window && window.self !== window.top;
    } catch {
      return true;
    }
  }
  function hasExtension() {
    try {
      const sphere = window.sphere;
      if (!sphere || typeof sphere !== "object") return false;
      const isInstalled = sphere.isInstalled;
      if (typeof isInstalled !== "function") return false;
      return isInstalled() === true;
    } catch {
      return false;
    }
  }
  function detectTransport() {
    if (isInIframe()) return "iframe";
    if (hasExtension()) return "extension";
    return "popup";
  }
  var DEFAULT_POPUP_FEATURES = "width=420,height=720,scrollbars=yes,resizable=yes";
  async function autoConnect(config) {
    const transportType = config.forceTransport ?? detectTransport();
    switch (transportType) {
      case "iframe":
        return connectViaIframe(config);
      case "extension":
        return connectViaExtension(config);
      case "popup":
        return connectViaPopup(config);
    }
  }
  async function connectViaIframe(config) {
    const transport = PostMessageTransport.forClient();
    const { client: client2, connection, cleanup } = await createAndConnect(transport, config);
    return {
      client: client2,
      connection,
      transport: "iframe",
      disconnect: async () => {
        await client2.disconnect();
        cleanup();
      }
    };
  }
  async function connectViaExtension(config) {
    const transport = ExtensionTransport.forClient();
    const { client: client2, connection, cleanup } = await createAndConnect(transport, config);
    return {
      client: client2,
      connection,
      transport: "extension",
      disconnect: async () => {
        await client2.disconnect();
        cleanup();
      }
    };
  }
  async function connectViaPopup(config) {
    if (!config.walletUrl) {
      throw new Error("autoConnect: walletUrl is required when no extension or iframe is available");
    }
    const origin = encodeURIComponent(window.location.origin);
    const popupUrl = `${config.walletUrl}/connect?origin=${origin}`;
    const features = config.popupFeatures ?? DEFAULT_POPUP_FEATURES;
    const popup = window.open(popupUrl, "sphere-wallet", features);
    if (!popup) {
      throw new Error("autoConnect: Failed to open wallet popup \u2014 check popup blocker settings");
    }
    await waitForHostReady(popup, config.walletUrl);
    const transport = PostMessageTransport.forClient({
      target: popup,
      targetOrigin: config.walletUrl
    });
    const { client: client2, connection, cleanup } = await createAndConnect(transport, config);
    const closeCheckInterval = setInterval(() => {
      if (popup.closed) {
        clearInterval(closeCheckInterval);
        cleanup();
      }
    }, 1e3);
    return {
      client: client2,
      connection,
      transport: "popup",
      disconnect: async () => {
        clearInterval(closeCheckInterval);
        await client2.disconnect();
        cleanup();
        if (!popup.closed) popup.close();
      }
    };
  }
  function waitForHostReady(popup, _walletOrigin) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        window.removeEventListener("message", listener);
        reject(new Error("autoConnect: Wallet popup did not respond in time"));
      }, HOST_READY_TIMEOUT);
      function listener(event) {
        if (event.data?.type === HOST_READY_TYPE) {
          clearTimeout(timer);
          window.removeEventListener("message", listener);
          resolve();
        }
      }
      window.addEventListener("message", listener);
      const closeCheck = setInterval(() => {
        if (popup.closed) {
          clearInterval(closeCheck);
          clearTimeout(timer);
          window.removeEventListener("message", listener);
          reject(new Error("autoConnect: Wallet popup was closed before connecting"));
        }
      }, 500);
    });
  }
  async function createAndConnect(transport, config) {
    const clientConfig = {
      transport,
      dapp: config.dapp,
      permissions: config.permissions,
      timeout: config.timeout,
      intentTimeout: config.intentTimeout,
      resumeSessionId: config.resumeSessionId,
      silent: config.silent,
      network: config.network
    };
    const client2 = new ConnectClient(clientConfig);
    try {
      const connection = await client2.connect();
      return {
        client: client2,
        connection,
        cleanup: () => transport.destroy()
      };
    } catch (err) {
      transport.destroy();
      throw err;
    }
  }

  // src/curve.mjs
  var Launch = class {
    constructor({ name, symbol, creator, supply = 1e9, virtualUct = 30, realUct = 0, graduationUct = 85 }) {
      Object.assign(this, { name, symbol, creator, supply, virtualUct, realUct, graduationUct, sold: 0, graduated: false, createdAt: (/* @__PURE__ */ new Date()).toISOString() });
    }
    get vToken() {
      return this.supply - this.sold;
    }
    get price() {
      return (this.virtualUct + this.realUct) / this.vToken;
    }
    quoteBuy(uct) {
      if (!isFinite(uct) || uct <= 0) throw Error("buy amount must be > 0 UCT");
      const k = (this.virtualUct + this.realUct) * this.vToken;
      const out = this.vToken - k / (this.virtualUct + this.realUct + uct);
      return { tokens: out, priceAfter: (this.virtualUct + this.realUct + uct) / (this.vToken - out) };
    }
    buy(uct) {
      if (this.graduated) throw Error("graduated");
      const q = this.quoteBuy(uct);
      this.sold += q.tokens;
      this.realUct += uct;
      if (this.realUct >= this.graduationUct) this.graduated = true;
      return { ...q, graduated: this.graduated, progress: Math.min(100, this.realUct / this.graduationUct * 100) };
    }
    quoteSell(tokens) {
      if (!isFinite(tokens) || tokens <= 0) throw Error("sell amount must be > 0");
      if (tokens > this.sold) throw Error("sell exceeds curve balance");
      const k = (this.virtualUct + this.realUct) * this.vToken;
      const uct = this.virtualUct + this.realUct - k / (this.vToken + tokens);
      if (uct > this.realUct) throw Error("insufficient real reserve");
      return { uct };
    }
    sell(tokens) {
      const q = this.quoteSell(tokens);
      this.sold -= tokens;
      this.realUct -= q.uct;
      return q;
    }
  };

  // src/app.js
  var GENESIS = "a8706de47c050435bf1f3b728069c9bd22e6bbff8d759c89089e938e66d30f20";
  var client = null;
  var identity = null;
  var mode = "buy";
  var inIframe = (() => {
    try {
      return window.parent !== window;
    } catch (e) {
      return true;
    }
  })();
  var $ = (id) => document.getElementById(id);
  var log = (m) => {
    $("log").textContent += m + "\n";
    $("log").scrollTop = 1e9;
  };
  var launch = new Launch({ name: "Samb Lobster", symbol: "SAMB", creator: "public" });
  var myTokens = 0;
  var fmt = (n) => Number(n).toLocaleString(void 0, { maximumFractionDigits: Math.abs(n) >= 1e3 ? 0 : 6 });
  function humanPrice(p) {
    return p < 1e-3 ? (p * 1e9).toFixed(1) + " nano-UCT" : fmt(p) + " UCT";
  }
  function step(n) {
    document.querySelectorAll("#stepper span").forEach((s) => {
      const i = +s.dataset.s;
      s.className = i < n ? "done" : i === n ? "on" : "";
    });
  }
  function render() {
    $("price").textContent = humanPrice(launch.price);
    $("price").title = launch.price.toExponential(3) + " UCT";
    $("rawPrice").textContent = launch.price.toExponential(3) + " UCT";
    const pct = Math.min(100, launch.realUct / 85 * 100);
    $("progress").textContent = pct.toFixed(1) + "% to graduation (" + launch.realUct.toFixed(2) + "/85 UCT)";
    $("barFill").style.width = pct + "%";
    $("mine").textContent = fmt(myTokens) + " SAMB";
    $("mine2").textContent = fmt(myTokens) + " SAMB";
    $("modeBuy").setAttribute("aria-pressed", mode === "buy");
    $("modeSell").setAttribute("aria-pressed", mode === "sell");
    $("amtUnit").textContent = mode === "buy" ? "UCT" : "SAMB";
    $("trade").textContent = mode === "buy" ? "Buy SAMB (Sphere sign)" : "Sell SAMB (Sphere sign)";
    $("trade").disabled = mode === "sell" && myTokens <= 0;
    const chips = mode === "buy" ? [0.5, 1, 5] : [25, 50, "MAX"];
    $("chips").innerHTML = chips.map((c) => '<button type="button" data-chip="' + c + '">' + (mode === "buy" ? c + " UCT" : c + (c === "MAX" ? "" : "%")) + "</button>").join("");
    document.querySelectorAll("[data-chip]").forEach((b) => b.onclick = () => {
      const c = b.dataset.chip;
      $("amt").value = mode === "buy" ? c : c === "MAX" ? myTokens : myTokens * Number(c) / 100;
      estimate();
    });
    estimate();
  }
  function estimate() {
    const a = parseFloat($("amt").value);
    const el = $("estimate");
    if (!isFinite(a) || a <= 0) {
      el.textContent = "Enter an amount to see the estimate.";
      return;
    }
    try {
      el.textContent = mode === "buy" ? "Est. out: ~" + fmt(launch.quoteBuy(a).tokens) + " SAMB" : "Est. out: ~" + fmt(launch.quoteSell(a).uct) + " UCT";
    } catch (e) {
      el.textContent = "Estimate unavailable: " + e.message;
    }
  }
  async function connect() {
    log(inIframe ? "Connecting via Sphere iframe\u2026" : "Opening Sphere wallet tab\u2026 approve there, then approve the action in that same tab");
    const r = await autoConnect({ dapp: { name: "SambFun + SambSea", url: location.origin, description: "Public Unicity Sphere launchpad + NFT marketplace" }, network: SPHERE_NETWORKS.testnet2, permissions: ["identity:read", "balance:read", "tokens:read", "sign:request", "transfer:request", "mint:request", "payment:request", "nft:mint", "nft:transfer"], walletUrl: "https://sphere.unicity.network", timeout: 12e4, intentTimeout: 12e4 });
    client = r.client;
    identity = r.connection.identity;
    const who = identity.nametag ? "@" + identity.nametag : identity.directAddress || identity.chainPubkey || "connected";
    $("who").textContent = "Connected: " + who;
    $("who2").textContent = "Connected: " + who;
    $("whoChip").textContent = who;
    log("Connected testnet2 via " + r.transport);
  }
  var friendly = (e) => {
    const m = String(e && e.message || e);
    if (/popup|blocked/i.test(m)) return "Sphere popup was blocked \u2014 allow pop-ups for this site, or tap Open inside Sphere. Nothing was sent.";
    if (/timeout/i.test(m)) return "Sphere approval timed out \u2014 tap again and approve in the Sphere tab. Nothing was sent.";
    if ((e && e.code) === -32601 || m.includes("-32601") || /not implemented|method not found/i.test(m)) return "Sphere wallet does not implement send_nft yet (-32601) \u2014 NFT settlement pending: use Make offer/payment request, seller transfers when supported. Nothing was sent.";
    return m;
  };
  async function intent(a, p) {
    step(1);
    log("Wallet approval requested: " + a + (inIframe ? "" : " \u2014 Sphere tab opening, approve there"));
    if (!inIframe || !client) await connect();
    step(2);
    const r = await client.intent(a, p);
    step(3);
    log(a + " result: " + JSON.stringify(r));
    return r;
  }
  var guard = (fn) => async () => {
    try {
      await fn();
    } catch (e) {
      step(0);
      log("Error: " + friendly(e));
    }
  };
  $("connect").onclick = guard(connect);
  $("whoChip").onclick = () => {
    if (!identity) guard(connect)();
    else switchTab("portfolio");
  };
  $("sign").onclick = guard(() => intent("sign_message", { message: "SambFun/SambSea public testnet2 session " + (/* @__PURE__ */ new Date()).toISOString() }));
  $("launchBtn").onclick = guard(async () => {
    if (!$("lname").value.trim() || !$("lsym").value.trim()) return log("Enter token name + symbol");
    await intent("sign_message", { message: "Launch " + $("lname").value + " (" + $("lsym").value + ") on SambFun testnet2" });
    log("Launch signed by your wallet \u2714");
    closeModals();
  });
  $("modeBuy").onclick = () => {
    mode = "buy";
    $("amt").value = 1;
    render();
  };
  $("modeSell").onclick = () => {
    mode = "sell";
    $("amt").value = myTokens / 2 || 0;
    render();
  };
  $("amt").oninput = estimate;
  $("trade").onclick = guard(async () => {
    const a = parseFloat($("amt").value);
    if (!isFinite(a) || a <= 0) return log("Enter amount > 0");
    if (mode === "buy") {
      await intent("sign_message", { message: `Buy SAMB with ${a} UCT on SambFun curve (testnet2)` });
      const q = launch.buy(a);
      myTokens += q.tokens;
      log("Curve buy recorded: " + fmt(q.tokens) + " SAMB");
    } else {
      if (a > myTokens) return log("Sell amount exceeds your curve balance");
      await intent("sign_message", { message: `Sell ${a} SAMB on SambFun curve (testnet2)` });
      const q = launch.sell(a);
      myTokens -= a;
      log("Curve sell: " + fmt(q.uct) + " UCT");
    }
    render();
  });
  $("mintNft").onclick = guard(async () => {
    if (!$("nftName").value.trim()) return log("Enter NFT name");
    await intent("mint_nft", { content: { kind: "metadata", name: $("nftName").value, description: "Minted via SambSea on Unicity Sphere testnet2", image: null, animation_url: null, external_url: location.href, attributes: [{ trait_type: "Marketplace", value: "SambSea" }], collection: "SambSea Genesis", collection_id: null }, sign: true });
    log("Mint submitted \u2714 Indexing may take a moment.");
    closeModals();
  });
  $("listNft").onclick = guard(async () => {
    if (!$("nftId").value.trim()) return log("Enter NFT tokenId to list");
    if (!(parseFloat($("nftPrice").value) > 0)) return log("Enter list price > 0 UCT");
    await intent("sign_message", { message: "List NFT " + $("nftId").value + " for " + $("nftPrice").value + " UCT on SambSea testnet2" });
    log("Listing signed \u2714 (signed intent; market post needs market module)");
  });
  $("offer").onclick = guard(async () => {
    if (!$("seller").value.trim()) return log("Enter seller @nametag");
    if (!(parseFloat($("nftPrice").value) > 0)) return log("Enter price > 0");
    await intent("payment_request", { to: $("seller").value, amount: String(Math.round(parseFloat($("nftPrice").value) * 1e18)), coinId: "f581d30f593e4b369d684a4563b5246f07b1d265f7178a2c0a82b81f39c24dc0", message: "SambSea offer for NFT " + $("nftId").value });
  });
  $("buyNft").onclick = guard(async () => {
    if (!$("nftId").value.trim()) return log("Enter NFT tokenId to buy");
    if (!$("seller").value.trim()) return log("Enter seller @nametag");
    await intent("send_nft", { tokenId: $("nftId").value.trim(), to: $("seller").value.trim() });
    log("send_nft accepted \u2714");
  });
  function switchTab(name) {
    document.querySelectorAll("nav.tabs button").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === name));
    ["launchpad", "nfts", "portfolio"].forEach((t) => $("tab-" + t).hidden = t !== name);
  }
  document.querySelectorAll("nav.tabs button").forEach((b) => b.onclick = () => switchTab(b.dataset.tab));
  var open = (id) => $(id).classList.add("open");
  function closeModals() {
    document.querySelectorAll(".modal").forEach((m) => m.classList.remove("open"));
  }
  $("openLaunch").onclick = () => open("launchModal");
  $("openMint").onclick = $("openMint2").onclick = () => open("mintModal");
  document.querySelectorAll("[data-close]").forEach((b) => b.onclick = closeModals);
  document.querySelectorAll(".modal").forEach((m) => m.addEventListener("click", (e) => {
    if (e.target === m) closeModals();
  }));
  document.querySelectorAll("[data-sheet]").forEach((b) => b.onclick = () => {
    $("sheetTitle").textContent = { buy: "Buy NFT \u2014 checkout", offer: "Make offer", list: "List / Transfer NFT" }[b.dataset.sheet];
    if (b.dataset.sheet !== "list") $("nftId").value = GENESIS;
    open("nftSheet");
  });
  $("dismissBanner").onclick = () => $("nftBanner").hidden = true;
  var copy = async (t, label) => {
    try {
      await navigator.clipboard.writeText(t);
      log(label + " copied \u2714");
    } catch (e) {
      log(label + ": " + t);
    }
  };
  $("copyGenesis").onclick = () => copy(GENESIS, "Genesis NFT ID");
  $("copyWho").onclick = () => copy(identity ? identity.nametag ? "@" + identity.nametag : identity.directAddress || identity.chainPubkey || "" : "not connected", "Wallet id");
  var os = $("openSphere");
  if (inIframe) os.style.display = "none";
  else os.href = "https://sphere.unicity.network/agents/custom?url=" + encodeURIComponent(location.href);
  render();
  step(0);
  log(inIframe ? "Running inside Sphere iframe \u2014 approvals appear in Sphere." : "Standalone mode \u2014 each action opens a fresh Sphere tab for approval. Or tap Open inside Sphere (recommended).");
})();
