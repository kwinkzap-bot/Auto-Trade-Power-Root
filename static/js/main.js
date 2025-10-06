// Main JavaScript for NIFTY SuperTrend Application

class NiftyApp {
    constructor() {
        this.baseUrl = window.location.origin;
        this.apiBase = `${this.baseUrl}/api`;
        this.cache = new Map();
        this.cacheTimeout = 30000; // 30 seconds
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.orders = new Map();
        this.positions = new Map();
        this.watchlist = [];
        this.riskMetrics = {
            dailyPnL: 0,
            totalTrades: 0,
            winRate: 0,
            maxDrawdown: 0
        };

        this.init();
    }

    init() {
        this.setupEventListeners();
        this.setupNotifications();
        this.setupWebSocket();
        this.setupErrorHandling();
        this.setupPerformanceMonitoring();
        this.checkForTokenInUrl(); // Check for token in current URL
        this.startSignalUpdates();
        // this.loadSignalDetails(); // Initial load - now called by startSignalUpdates
        this.setupOrderManagement();
        this.setupRiskManagement();
        this.setupPositionTracking();
        this.loadWatchlist();
        this.startTimer();
    }

    // Enhanced API calls with caching and retry logic
    async apiCall(endpoint, options = {}) {
        const cacheKey = `${endpoint}_${JSON.stringify(options)}`;
        const cached = this.cache.get(cacheKey);

        if (cached && (Date.now() - cached.dateTime) < this.cacheTimeout) {
            return cached.data;
        }

        const url = `${this.apiBase}${endpoint}`;
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };

        try {
            const response = await fetch(url, config);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();

            this.cache.set(cacheKey, {
                data: data,
                dateTime: Date.now()
            });

            return data;
        } catch (error) {
            console.error('API Call failed:', error);
            this.handleApiError(error, endpoint);
            throw error;
        }
    }

    // Enhanced notification system
    setupNotifications() {
        this.notifications = [];
        this.notificationContainer = this.createNotificationContainer();

        // Auto-dismiss notifications after 5 seconds
        setInterval(() => {
            this.notifications.forEach((notification, index) => {
                if (Date.now() - notification.dateTime > 5000) {
                    this.dismissNotification(index);
                }
            });
        }, 1000);
    }

    createNotificationContainer() {
        const container = document.createElement('div');
        container.id = 'notification-container';
        container.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 10000;
            max-width: 400px;
        `;
        document.body.appendChild(container);
        return container;
    }

    showNotification(message, type = 'info', duration = 5000) {
        const notification = document.createElement('div');
        notification.className = `toast-enhanced toast-${type} show`;
        notification.style.cssText = `
            margin-bottom: 10px;
            transform: translateX(100%);
            transition: transform 0.3s ease;
        `;

        const iconMap = {
            success: 'check-circle',
            error: 'times-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };

        notification.innerHTML = `
            <div style="display: flex; align-items: center;">
                <i class="fas fa-${iconMap[type]}" style="margin-right: 10px; font-size: 18px;"></i>
                <span>${message}</span>
                <button onclick="app.dismissNotification(${this.notifications.length})"
                        style="margin-left: auto; background: none; border: none; color: inherit; cursor: pointer;">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;

        this.notificationContainer.appendChild(notification);
        this.notifications.push({
            element: notification,
            dateTime: Date.now()
        });

        // Trigger animation
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
        }, 100);

        // Auto-dismiss
        if (duration > 0) {
            setTimeout(() => {
                this.dismissNotification(this.notifications.length - 1);
            }, duration);
        }

        return this.notifications.length - 1;
    }

    dismissNotification(index) {
        const notification = this.notifications[index];
        if (notification) {
            notification.element.style.transform = 'translateX(100%)';
            setTimeout(() => {
                if (notification.element.parentNode) {
                    notification.element.parentNode.removeChild(notification.element);
                }
            }, 300);
            this.notifications.splice(index, 1);
        }
    }

    // WebSocket connection for real-time updates
    setupWebSocket() {
        this.ws = null;
        this.wsReconnectTimeout = null;
        this.connectWebSocket();
    }

    connectWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws`;

            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = (event) => {
                console.log('WebSocket connected');
                this.reconnectAttempts = 0;
                this.showNotification('Real-time connection established', 'success');
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                } catch (error) {
                    console.error('WebSocket message error:', error);
                }
            };

            this.ws.onclose = (event) => {
                console.log('WebSocket disconnected');
                this.handleWebSocketClose();
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.showNotification('Connection error occurred', 'error');
            };
        } catch (error) {
            console.error('WebSocket setup failed:', error);
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'signal_update':
                this.handleSignalUpdate(data);
                break;
            case 'order_update':
                this.handleOrderUpdate(data);
                break;
            case 'system_status':
                this.handleSystemStatus(data);
                break;
            case 'notification':
                this.showNotification(data.message, data.level || 'info');
                break;
            default:
                console.log('Unknown WebSocket message type:', data.type);
        }
    }

    handleSignalUpdate(data) {
        // Update signal displays
        const signalElements = document.querySelectorAll('[data-signal-type]');
        signalElements.forEach(element => {
            if (element.dataset.signalType === data.signal) {
                this.updateElementWithAnimation(element, data);
            }
        });

        // Trigger custom event for other components
        window.dispatchEvent(new CustomEvent('signalUpdate', { detail: data }));

        // NEW: Refresh the historical signal list
        this.loadSignalDetails();
    }

    updateLiveSignalCard(latest) {
        const signalBody = document.getElementById('currentSignalBody');
        const signalCard = document.getElementById('currentSignalCard');
        const placeOrderBtn = document.getElementById('placeOrderBtn');

        if (!signalBody || !signalCard) return;

        signalCard.className = `card signal-card pulse ${latest.signal.toLowerCase()}-signal`;
        signalBody.innerHTML = `
            <div class="live-signal-container">
                <div class="signal-badge-wrapper">
                    <div class="signal-badge ${latest.signal.toLowerCase()}-badge">
                        <i class="fas fa-${latest.signal === 'BUY' ? 'arrow-trend-up' : 'arrow-trend-down'}"></i>
                        <span>${latest.signal}</span>
                    </div>
                </div>
                <div class="price-section">
                    <div class="price-label">NIFTY</div>
                    <div class="price-amount">₹${latest.price}</div>
                    <div class="price-time">${latest.dateTime}</div>
                </div>
                <div class="options-section">
                    <div class="option-box buy-box">
                        <div class="option-type">BUY OPTION</div>
                        <div class="option-strike">${latest.buyOption}</div>
                    </div>
                    <div class="option-box sell-box">
                        <div class="option-type">SELL OPTION</div>
                        <div class="option-strike">${latest.sellOption}</div>
                    </div>
                </div>
            </div>
        `;
        const lastUpdateEl = document.getElementById('lastUpdate');
        if (lastUpdateEl) {
            // lastUpdateEl.textContent = 'Updated: ' + this.formatDateTime(new Date(), { timeStyle: 'medium' });
            lastUpdateEl.textContent = 'Updated: ' + new Date();
        }

        if (placeOrderBtn) {
            const transaction_type = latest.signal === 'BUY' ? 'BUY' : 'SELL';
            const orderData = {
                symbol: document.getElementById('symbolSelector')?.value || 'NIFTY',
                transaction_type: transaction_type,
                quantity: 1, // Default quantity, can be from settings
                type: 'MARKET'
            };
            placeOrderBtn.onclick = () => this.placeOrder(orderData);
        }
    }

    async fetchSignalDetails() {
        try {
            const symbolSelector = document.getElementById('symbolSelector');
            const timeframeSelector = document.getElementById('timeframeSelector');
            const symbol = symbolSelector ? symbolSelector.value : 'NIFTY';
            const timeframe = timeframeSelector ? timeframeSelector.value : '5m';

            const data = await this.apiCall(`/signal-details?symbol=${symbol}&timeframe=${timeframe}`);
            if (data.success && data.data.signals.length > 0) {
                const latestSignal = data.data.signals[0];
                this.handleSignalUpdate({
                    signal: latestSignal.signal,
                    price: latestSignal.price,
                    buyOption: latestSignal.buyOption,
                    sellOption: latestSignal.sellOption,
                    dateTime: latestSignal.dateTime
                });
            }
        } catch (error) {
            console.error('Failed to fetch signal details:', error);
        }
    }

    loadSignalDetails(symbol = null, timeframe = null) {
        // Show loading spinner
        const signalDetailsBody = document.getElementById('signalDetailsBody');
        const symbolSelector = document.getElementById('symbolSelector');
        const timeframeSelector = document.getElementById('timeframeSelector');

        const selectedSymbol = symbol || (symbolSelector ? symbolSelector.value : 'NIFTY');
        const selectedTimeframe = timeframe || (timeframeSelector ? timeframeSelector.value : '5m');

        if (signalDetailsBody) {
            signalDetailsBody.innerHTML = `
                <div class="text-center p-4">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                </div>
            `;
        }

        fetch(`/api/signal-details?symbol=${selectedSymbol}&timeframe=${selectedTimeframe}`)
            .then(response => {
                if (!response.ok) throw new Error('Failed to fetch signal details');
                return response.json();
            })
            .then(data => {
                const signals = data.success ? data.data.signals : [];

                if (signalDetailsBody) {
                    if (signals && signals.length > 0) {
                        // The first record is the live signal
                        const liveSignal = signals[0];
                        this.updateLiveSignalCard(liveSignal);

                        // The rest of the records are the historical signals for the analysis block
                        const historyList = signals.map(signal => {
                            const signalType = signal.signal || signal.Signal || 'N/A';
                            const signalClass = signalType.toLowerCase() === 'buy' ? 'text-success' : 'text-danger';
                            const signalIcon = signalType.toLowerCase() === 'buy' ? 'fa-arrow-up' : 'fa-arrow-down';

                            return this.createSignalHistoryItem(signal, signalType, signalClass, signalIcon);
                        }).join('');
                        signalDetailsBody.innerHTML = `<ul class="list-group list-group-flush">${historyList}</ul>`;
                    } else {
                        signalDetailsBody.innerHTML = `<div class="alert alert-info">No signal details available.</div>`;
                    }
                }
            })
            .catch(error => {
                if (signalDetailsBody) {
                    signalDetailsBody.innerHTML = `<div class="alert alert-danger">Error: ${error.message}</div>`;
                }
            });
    }

    updateLiveSignalCard(latest) {
        const signalBody = document.getElementById('currentSignalBody');
        const signalCard = document.getElementById('currentSignalCard');

        if (!signalBody || !signalCard) return;

        // Store signal data in card dataset for trade execution
        signalCard.dataset.signal = latest.signal;
        signalCard.dataset.buyOption = latest.buyOption;
        signalCard.dataset.sellOption = latest.sellOption;
        signalCard.dataset.price = latest.price;

        signalCard.className = `card signal-card pulse ${latest.signal.toLowerCase()}-signal`;
        signalBody.innerHTML = `
            <div class="live-signal-container">
                <div class="signal-badge-wrapper">
                    <div class="signal-badge ${latest.signal.toLowerCase()}-badge">
                        <i class="fas fa-${latest.signal === 'BUY' ? 'arrow-trend-up' : 'arrow-trend-down'}"></i>
                        <span>${latest.signal}</span>
                    </div>
                </div>
                <div class="price-section">
                    <div class="price-label">${document.getElementById('symbolSelector')?.value || 'NIFTY'}</div>
                    <div class="price-amount">₹${latest.price}</div>
                    <div class="price-time">${new Date(latest.dateTime).toLocaleTimeString()}</div>
                </div>
                <div class="options-section">
                    <div class="option-box buy-box">
                        <div class="option-type">BUY OPTION</div>
                        <div class="option-strike">${latest.buyOption}</div>
                    </div>
                    <div class="option-box sell-box">
                        <div class="option-type">SELL OPTION</div>
                        <div class="option-strike">${latest.sellOption}</div>
                    </div>
                </div>
            </div>
        `;
        const lastUpdateEl = document.getElementById('lastUpdate');
        if (lastUpdateEl) {
            lastUpdateEl.textContent = new Date().toLocaleTimeString();
        }
    }

    createSignalHistoryItem(signal, signalType, signalClass, signalIcon) {
        return `
            <li class="list-group-item d-flex justify-content-between align-items-start">
                <div class="ms-2 me-auto" style="width:100%">
                    <div class="d-flex justify-content-between align-items-start">
                        <div class="fw-bold ${signalClass}">
                            <i class="fas ${signalIcon} me-1"></i>
                            ${signalType} at ₹${signal.price || '0.00'}
                        </div>
                        <small class="text-muted">${signal.dateTime}</small>
                    </div>
                    <div class="mt-1">
                        <span class="badge bg-success-subtle text-success-emphasis rounded-pill">BUY: ${signal.buyOption || 'N/A'}</span>
                        <span class="badge bg-danger-subtle text-danger-emphasis rounded-pill">SELL: ${signal.sellOption || 'N/A'}</span>
                    </div>
                </div>
            </li>`;
    }

    async loadDropdowns() {
        const symbolSelector = document.getElementById('symbolSelector');
        const timeframeSelector = document.getElementById('timeframeSelector');

        if (symbolSelector) {
            try {
                const response = await this.apiCall('/symbols');
                if (response.success) {
                    const { available, current } = response.data;
                    symbolSelector.innerHTML = available.map(symbol =>
                        `<option value="${symbol}" ${symbol === current ? 'selected' : ''}>${symbol}</option>`
                    ).join('');
                    document.getElementById('currentSymbolName').textContent = current;
                }

                // Add event listener for symbol change
                symbolSelector.addEventListener('change', async (event) => {
                    const newSymbol = event.target.value;
                    try {
                        document.getElementById('currentSymbolName').textContent = newSymbol;
                        this.loadSignalDetails(newSymbol, null); // Refresh data for new symbol
                    } catch (error) {
                        this.showNotification(`Failed to change symbol: ${error.message}`, 'error');
                    }
                });
            } catch (error) {
                symbolSelector.innerHTML = '<option value="">Error loading</option>';
                console.error('Failed to load symbols:', error);
            }
        }

        if (timeframeSelector) {
            try {
                const response = await this.apiCall('/timeframes');
                if (response.success) {
                    const { available, current } = response.data;
                    timeframeSelector.innerHTML = available.map(tf =>
                        `<option value="${tf}" ${tf === current ? 'selected' : ''}>${tf}</option>`
                    ).join('');
                }

                // Add event listener for timeframe change
                timeframeSelector.addEventListener('change', async (event) => {
                    const newTimeframe = event.target.value;
                    try {
                        this.loadSignalDetails(null, newTimeframe); // Refresh data for new timeframe
                    } catch (error) {
                        this.showNotification(`Failed to change timeframe: ${error.message}`, 'error');
                    }
                });
            } catch (error) {
                timeframeSelector.innerHTML = '<option value="">Error loading</option>';
                console.error('Failed to load timeframes:', error);
            }
        }
    }

    async startSignalUpdates() {
        await this.loadDropdowns();
        this.fetchSignalDetails();
        setInterval(() => {
            this.fetchSignalDetails();
        }, 60000);
    }

    handleOrderUpdate(data) {
        // Update order displays
        const orderElements = document.querySelectorAll('[data-order-id]');
        orderElements.forEach(element => {
            if (element.dataset.orderId === data.orderId) {
                this.updateElementWithAnimation(element, data);
            }
        });

        // Trigger custom event
        window.dispatchEvent(new CustomEvent('orderUpdate', { detail: data }));
    }

    handleSystemStatus(data) {
        // Update system status indicators
        const statusElements = document.querySelectorAll('[data-system-status]');
        statusElements.forEach(element => {
            this.updateElementWithAnimation(element, data);
        });

        // Trigger custom event
        window.dispatchEvent(new CustomEvent('systemStatusUpdate', { detail: data }));
    }

    // Token generation methods
    async generateToken(broker) {
        try {
            this.showNotification(`Generating ${broker} token...`, 'info');

            const response = await this.apiCall('/generate-token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ broker: broker })
            });

            console.log('Token generation response:', response);
            console.log('Response type:', typeof response);
            console.log('Response success:', response?.success);
            console.log('Response data:', response?.data);

            // Handle different response formats
            if (response && (response.success === true || response.success === 'true')) {
                const loginUrl = response.data?.loginUrl || response.loginUrl;
                if (loginUrl) {
                    this.openLoginPopup(loginUrl, broker);
                } else {
                    console.error('No login URL found in response:', response);
                    this.showNotification('No login URL received from server', 'error');
                }
            } else {
                console.error('API call failed or returned error:', response);
                const errorMsg = response?.message || response?.error || 'Failed to generate login URL';
                this.showNotification(`Error: ${errorMsg}`, 'error');
            }
        } catch (error) {
            console.error('Token generation error:', error);
            this.showNotification(`Token generation failed: ${error.message}`, 'error');
        }
    }

    openLoginPopup(loginUrl, broker) {
        this.createLoginModal(loginUrl, broker);
        this.showNotification('Login dialog opened. Complete the login process.', 'info');
    }

    createLoginModal(loginUrl, broker) {
        // Create modal backdrop
        const modal = document.createElement('div');
        modal.id = 'loginModal';
        modal.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 10000;
        `;

        // Create modal content
        const modalContent = document.createElement('div');
        modalContent.style.cssText = `
            background: white;
            border-radius: 8px;
            width: 90%;
            max-width: 800px;
            height: 80%;
            max-height: 600px;
            position: relative;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        `;

        // Create header
        const header = document.createElement('div');
        header.style.cssText = `
            padding: 15px 20px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #f8f9fa;
            border-radius: 8px 8px 0 0;
        `;
        header.innerHTML = `
            <h5 style="margin: 0; color: #333;">${broker} Login</h5>
            <button id="closeLoginModal" style="
                background: none;
                border: none;
                font-size: 20px;
                cursor: pointer;
                color: #666;
                padding: 0;
                width: 30px;
                height: 30px;
                display: flex;
                align-items: center;
                justify-content: center;
            ">&times;</button>
        `;

        // Create iframe
        const iframe = document.createElement('iframe');
        iframe.src = loginUrl;
        iframe.allow = 'autoplay; camera; microphone; geolocation';
        iframe.sandbox = 'allow-same-origin allow-scripts allow-forms allow-popups allow-top-navigation';
        iframe.style.cssText = `
            width: 100%;
            height: calc(100% - 60px);
            border: none;
            border-radius: 0 0 8px 8px;
        `;

        // Assemble modal
        modalContent.appendChild(header);
        modalContent.appendChild(iframe);
        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // Add close functionality
        const closeBtn = header.querySelector('#closeLoginModal');
        const closeModal = () => {
            document.body.removeChild(modal);
            this.showNotification('Login dialog closed', 'warning');
        };

        closeBtn.addEventListener('click', closeModal);
        modal.addEventListener('click', (e) => {
            if (e.target === modal) closeModal();
        });

        // Monitor iframe for token
        this.monitorIframeForToken(iframe, broker, modal);
    }

    monitorIframeForToken(iframe, broker, modal) {
        const checkInterval = setInterval(() => {
            try {
                // Check if iframe URL contains token parameters
                const iframeUrl = iframe.contentWindow.location.href;
                const token = this.extractTokenFromUrl(iframeUrl, broker);

                if (token) {
                    clearInterval(checkInterval);
                    document.body.removeChild(modal);
                    this.completeTokenSetup(broker, token);
                }
            } catch (error) {
                // Cross-origin error is expected until redirect happens
                // Continue monitoring
            }
        }, 1000);

        // Timeout after 5 minutes
        setTimeout(() => {
            clearInterval(checkInterval);
            if (document.body.contains(modal)) {
                document.body.removeChild(modal);
                this.showNotification('Login timeout. Please try again.', 'error');
            }
        }, 300000);
    }

    checkForTokenInUrl() {
        const currentUrl = window.location.href;
        const urlObj = new URL(currentUrl);

        // Check for Kite token
        const requestToken = urlObj.searchParams.get('request_token');
        if (requestToken && urlObj.searchParams.get('status') === 'success') {
            this.completeTokenSetup('KITE', requestToken);
            // Clean URL
            window.history.replaceState({}, document.title, window.location.pathname);
            return;
        }

        // Check for other broker tokens
        const accessToken = urlObj.searchParams.get('access_token');
        if (accessToken) {
            // Determine broker based on URL or other parameters
            this.completeTokenSetup('DHAN', accessToken);
            window.history.replaceState({}, document.title, window.location.pathname);
        }
    }

    extractTokenFromUrl(url, broker) {
        try {
            const urlObj = new URL(url);

            switch (broker.toLowerCase()) {
                case 'kite':
                    return urlObj.searchParams.get('request_token');
                case 'dhan':
                    return urlObj.searchParams.get('access_token');
                case 'angel_one':
                    return urlObj.searchParams.get('access_token');
                default:
                    return urlObj.searchParams.get('token') || urlObj.searchParams.get('access_token');
            }
        } catch (error) {
            return null;
        }
    }

    async completeTokenSetup(broker, token) {
        try {
            this.showNotification('Processing token...', 'info');

            const response = await this.apiCall('/complete-token', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ broker: broker, token: token })
            });

            if (response.success) {
                // Close modal if it exists
                const modal = document.getElementById('loginModal');
                if (modal && document.body.contains(modal)) {
                    document.body.removeChild(modal);
                }
                
                this.showNotification(`${broker} token updated successfully! Please try placing order again.`, 'success');
                // Refresh any broker-related UI elements
                this.refreshBrokerStatus();
            } else {
                this.showNotification(`Token setup failed: ${response.message}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Token setup error: ${error.message}`, 'error');
        }
    }

    async refreshBrokerStatus() {
        // Refresh broker status indicators or dropdowns if they exist
        const brokerElements = document.querySelectorAll('[data-broker-status]');
        brokerElements.forEach(element => {
            element.classList.add('text-success');
            element.textContent = 'Connected';
        });
    }

    handleWebSocketClose() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);

            this.wsReconnectTimeout = setTimeout(() => {
                this.showNotification(`Reconnecting... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`, 'warning');
                this.connectWebSocket();
            }, delay);
        } else {
            this.showNotification('Connection lost. Please refresh the page.', 'error');
        }
    }

    updateElementWithAnimation(element, data) {
        element.style.transform = 'scale(1.05)';
        element.style.transition = 'transform 0.2s ease';

        setTimeout(() => {
            // Update content based on data
            Object.keys(data).forEach(key => { // key is already camelCase from API
                const selector = `[data-${key.replace(/_/g, '-')}]`;
                const targetElement = element.querySelector(selector) || element.closest(selector);
                if (targetElement) {
                    targetElement.textContent = data[key];
                }
            });

            element.style.transform = 'scale(1)';
        }, 100);
    }

    // Enhanced error handling
    setupErrorHandling() {
        window.addEventListener('error', (event) => {
            this.logError('JavaScript Error', {
                message: event.message,
                filename: event.filename,
                lineno: event.lineno,
                colno: event.colno,
                error: event.error?.toString()
            });
        });

        window.addEventListener('unhandledrejection', (event) => {
            this.logError('Unhandled Promise Rejection', {
                reason: event.reason?.toString()
            });
        });
    }

    logError(type, details) {
        console.error(`${type}:`, details);

        // Send error to server if API is available
        // this.apiCall('/log-error', {
        //     method: 'POST',
        //     body: JSON.stringify({
        //         type: type,
        //         details: details,
        //         dateTime: new Date().toISOString(),
        //         url: window.location.href,
        //         userAgent: navigator.userAgent
        //     })
        // }).catch(() => {
        //     // Ignore error logging errors
        // });
    }

    handleApiError(error, endpoint) {
        const errorMessage = `API Error on ${endpoint}: ${error.message}`;

        if (error.message.includes('401')) {
            this.showNotification('Authentication expired. Please refresh the page.', 'warning');
        } else if (error.message.includes('403')) {
            this.showNotification('Access denied. Please check your permissions.', 'error');
        } else if (error.message.includes('500')) {
            this.showNotification('Server error. Please try again later.', 'error');
        } else if (error.message.includes('NetworkError') || error.message.includes('fetch')) {
            this.showNotification('Network error. Please check your connection.', 'error');
        } else {
            this.showNotification(errorMessage, 'error');
        }

        this.logError('API Error', {
            endpoint: endpoint,
            error: error.message,
            stack: error.stack
        });
    }

    // Performance monitoring
    setupPerformanceMonitoring() {
        if ('performance' in window) {
            // Monitor page load performance
            window.addEventListener('load', () => {
                setTimeout(() => {
                    const perfData = performance.getEntriesByType('navigation')[0];
                    if (perfData) {
                        this.logPerformance('pageLoad', {
                            domContentLoaded: perfData.domContentLoadedEventEnd - perfData.domContentLoadedEventStart,
                            loadComplete: perfData.loadEventEnd - perfData.loadEventStart,
                            totalTime: perfData.loadEventEnd - perfData.navigationStart
                        });
                    }
                }, 1000);
            });

            // Monitor API call performance
            this.apiCall = this.monitorApiCall(this.apiCall.bind(this));
        }
    }

    monitorApiCall(originalApiCall) {
        return async function (endpoint, options = {}) {
            const startTime = performance.now();

            try {
                const result = await originalApiCall(endpoint, options);
                const duration = performance.now() - startTime;

                if (duration > 1000) {
                    this.logPerformance('slowApiCall', {
                        endpoint: endpoint,
                        duration: duration,
                        options: options
                    });
                }

                return result;
            } catch (error) {
                const duration = performance.now() - startTime;
                this.logPerformance('failedApiCall', {
                    endpoint: endpoint,
                    duration: duration,
                    error: error.message
                });
                throw error;
            }
        }.bind(this);
    }

    logPerformance(type, metrics) {
        console.log(`Performance: ${type}`, metrics);

        // Send to server if API is available
        // this.apiCall('/log-performance', {
        //     method: 'POST',
        //     body: JSON.stringify({
        //         type: type,
        //         metrics: metrics,
        //         dateTime: new Date().toISOString()
        //     })
        // }).catch(() => {
        //     // Ignore performance logging errors
        // });
    }

    // Utility functions
    formatCurrency(amount) {
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
            minimumFractionDigits: 2
        }).format(amount);
    }

    formatNumber(num, decimals = 2) {
        return new Intl.NumberFormat('en-IN', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        }).format(num);
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    throttle(func, limit) {
        let inThrottle;
        return function () {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }

    // Setup global event listeners
    setupEventListeners() {
        // Handle form submissions with enhanced validation
        document.addEventListener('submit', (event) => {
            const form = event.target;
            if (form.matches('form[data-validate]')) {
                if (!this.validateForm(form)) {
                    event.preventDefault();
                }
            }
        });

        // Handle button clicks with loading states
        document.addEventListener('click', (event) => {
            const button = event.target.closest('button[data-loading]');
            if (button) {
                this.handleButtonLoading(button);
            }
        });

        // Watchlist event delegation
        const watchlistDisplay = document.getElementById('watchlistDisplay');
        if (watchlistDisplay) {
            watchlistDisplay.addEventListener('click', this.handleWatchlistActions.bind(this));
            watchlistDisplay.addEventListener('submit', this.handleWatchlistActions.bind(this));
        }


        // Handle keyboard shortcuts
        document.addEventListener('keydown', (event) => {
            if (event.ctrlKey || event.metaKey) {
                switch (event.key) {
                    case 'r':
                        event.preventDefault();
                        this.refreshCurrentPage();
                        break;
                    case 'h':
                        event.preventDefault();
                        this.showHelp();
                        break;
                    case 's':
                        event.preventDefault();
                        this.showSettings();
                        break;
                }
            }
        });
    }

    validateForm(form) {
        const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
        let isValid = true;

        inputs.forEach(input => {
            if (!input.value.trim()) {
                this.showFieldError(input, 'This field is required');
                isValid = false;
            } else {
                this.clearFieldError(input);
            }

            // Email validation
            if (input.type === 'email' && input.value) {
                const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
                if (!emailRegex.test(input.value)) {
                    this.showFieldError(input, 'Please enter a valid email address');
                    isValid = false;
                }
            }

            // Number validation
            if (input.type === 'number' && input.value) {
                const num = parseFloat(input.value);
                if (isNaN(num)) {
                    this.showFieldError(input, 'Please enter a valid number');
                    isValid = false;
                } else if (input.hasAttribute('min') && num < parseFloat(input.getAttribute('min'))) {
                    this.showFieldError(input, `Value must be at least ${input.getAttribute('min')}`);
                    isValid = false;
                } else if (input.hasAttribute('max') && num > parseFloat(input.getAttribute('max'))) {
                    this.showFieldError(input, `Value must be at most ${input.getAttribute('max')}`);
                    isValid = false;
                }
            }
        });

        return isValid;
    }

    showFieldError(input, message) {
        this.clearFieldError(input);

        const errorDiv = document.createElement('div');
        errorDiv.className = 'field-error';
        errorDiv.style.cssText = `
            color: #dc3545;
            font-size: 0.875rem;
            margin-top: 4px;
        `;
        errorDiv.textContent = message;

        input.style.borderColor = '#dc3545';
        input.parentNode.appendChild(errorDiv);
    }

    clearFieldError(input) {
        const existingError = input.parentNode.querySelector('.field-error');
        if (existingError) {
            existingError.remove();
        }
        input.style.borderColor = '';
    }

    handleButtonLoading(button) {
        const originalText = button.textContent;
        button.disabled = true;
        button.innerHTML = '<span class="spinner-enhanced" style="margin-right: 8px;"></span>Loading...';

        // Re-enable after 10 seconds as fallback
        setTimeout(() => {
            button.disabled = false;
            button.textContent = originalText;
        }, 10000);
    }

    refreshCurrentPage() {
        window.location.reload();
    }

    showHelp() {
        window.open('/help', '_blank');
    }

    showSettings() {
        window.location.href = '/settings';
    }

    // Enhanced order placement
    async placeOrder(orderData) {
        if (typeof orderData === 'string') {
            orderData = JSON.parse(orderData);
        }
        try {
            this.showLoading('Placing order...');

            const order = {
                symbol: orderData.symbol,
                type: orderData.type || 'MARKET',
                transaction_type: orderData.transaction_type,
                quantity: orderData.quantity,
                price: orderData.price || 0,
                trigger_price: orderData.trigger_price || 0,
                order_tag: orderData.order_tag || 'NIFTY_SUPERTREND',
                dateTime: new Date().toISOString()
            };

            const response = await this.apiCall('/place-order', {
                method: 'POST',
                body: JSON.stringify(order)
            });

            if (response.success) {
                this.addOrderToHistory(response.order);
                this.updateRiskMetrics(response.order);
                this.showNotification(`Order placed successfully: ${response.order.order_id}`, 'success');
                this.refreshOrderBook();
                return response.order;
            } else {
                throw new Error(response.message || 'Order placement failed');
            }
        } catch (error) {
            let errorMessage = error.message;
            // Check for authentication-related errors, which the backend now returns with a 401.
            // The apiCall wrapper will throw an error with the status text.
            if (errorMessage.includes('401') || errorMessage.toLowerCase().includes('authentication failed')) {
                errorMessage = 'Authentication failed. Please regenerate your broker token.';
            } else if (errorMessage.includes('503') || errorMessage.toLowerCase().includes('not responding')) {
                errorMessage = 'Broker API is not responding. Please check your connection and try again.';
            }
            this.showNotification(errorMessage, 'error');
            throw error;
        } finally {
            this.hideLoading();
        }
    }

    // Setup order management
    setupOrderManagement() {
        // Add order placement functionality
        document.addEventListener('click', (event) => {
            const button = event.target.closest('button[data-order]');
            if (button) {
                this.handleOrderPlacement(button);
            }
        });
    }

    handleOrderPlacement(button) {
        const orderData = this.getOrderDataFromButton(button);
        if (orderData) {
            this.placeOrder(orderData);
        }
    }

    getOrderDataFromButton(button) {
        const orderType = button.dataset.orderType;
        const quantity = parseFloat(button.dataset.quantity);
        const price = parseFloat(button.dataset.price);
        const symbol = button.dataset.symbol || 'NIFTY';
        const transactionType = button.dataset.transactionType || 'BUY';

        if (!orderType || !quantity) {
            return null;
        }

        return {
            symbol: symbol,
            type: orderType,
            transaction_type: transactionType,
            quantity: quantity,
            price: price,
            trigger_price: price,
            order_tag: `Order_${Date.now()}`
        };
    }

    // Setup risk management
    setupRiskManagement() {
        // Add risk metrics display
        this.updateRiskMetricsDisplay();
    }

    updateRiskMetricsDisplay() {
        const riskDisplay = document.getElementById('riskMetrics');
        if (riskDisplay) {
            riskDisplay.innerHTML = `
                <div class="risk-metrics">
                    <div class="metric-item">
                        <div class="metric-label">Daily PnL</div>
                        <div class="metric-value">${this.formatCurrency(this.riskMetrics.dailyPnL)}</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-label">Total Trades</div>
                        <div class="metric-value">${this.riskMetrics.totalTrades}</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-label">Win Rate</div>
                        <div class="metric-value">${this.riskMetrics.winRate}%</div>
                    </div>
                    <div class="metric-item">
                        <div class="metric-label">Max Drawdown</div>
                        <div class="metric-value">${this.formatCurrency(this.riskMetrics.maxDrawdown)}</div>
                    </div>
                </div>
            `;
        }
    }

    updateRiskMetrics(order) {
        this.riskMetrics.totalTrades++;
        this.riskMetrics.dailyPnL += order.pnL || 0;
        this.riskMetrics.winRate = this.riskMetrics.totalTrades > 0 ?
            (this.riskMetrics.totalTrades * 100) / this.riskMetrics.totalTrades : 0;
    }

    // Setup position tracking
    setupPositionTracking() {
        // Add position tracking functionality
        this.setupPositionUpdates();
    }

    setupPositionUpdates() {
        // Add position updates
        this.setupPositionManagement();
    }

    setupPositionManagement() {
        // Add position management
        this.setupPositionDisplay();
    }

    setupPositionDisplay() {
        // Add position display
        this.updatePositionDisplay();
    }

    updatePositionDisplay() {
        const positionDisplay = document.getElementById('positionDisplay');
        if (positionDisplay) {
            positionDisplay.innerHTML = `
                <div class="position-metrics">
                    <div class="position-item">
                        <div class="position-label">Total Positions</div>
                        <div class="position-value">${this.positions.size}</div>
                    </div>
                    <div class="position-item">
                        <div class="position-label">Total Value</div>
                        <div class="position-value">${this.formatCurrency(this.calculateTotalPositionValue())}</div>
                    </div>
                </div>
            `;
        }
    }

    calculateTotalPositionValue() {
        let total = 0;
        this.positions.forEach(position => {
            total += position.value;
        });
        return total;
    }

    // Load watchlist
    loadWatchlist() {
        this.loadWatchlistData();
    }

    loadWatchlistData() {
        this.apiCall('/watchlist')
            .then(data => {
                if (data.success && data.data) {
                    this.watchlist = data.data;
                    this.updateWatchlistDisplay();
                }
            })
            .catch(error => {
                console.error('Failed to load watchlist:', error);
            });
    }

    updateWatchlistDisplay() {
        const watchlistDisplay = document.getElementById('watchlistDisplay');
        if (watchlistDisplay) {
            watchlistDisplay.innerHTML = `
                <div class="watchlist-metrics">
                    <div class="watchlist-item">
                        <div class="watchlist-label">Total Watchlist Items</div>
                        <div class="watchlist-value">${this.watchlist.length}</div>
                    </div>
                </div>
            `;
        }
    }

    // Add order to history
    addOrderToHistory(order) {
        this.orders.set(order.orderId, order);
        this.updateOrderHistoryDisplay();
    }

    updateOrderHistoryDisplay() {
        const orderHistory = document.getElementById('orderHistory');
        if (orderHistory) {
            orderHistory.innerHTML = `
                <div class="order-history">
                    <div class="order-item">
                        <div class="order-id">Order ID: ${this.orders.size}</div>
                        <div class="order-status">Placed</div>
                    </div>
                </div>
            `;
        }
    }

    // Show loading
    showLoading(message) {
        const loading = document.getElementById('loading');
        if (loading) {
            loading.textContent = message;
        }
    }

    // Hide loading
    hideLoading() {
        const loading = document.getElementById('loading');
        if (loading) {
            loading.textContent = '';
        }
    }

    // Refresh order book
    refreshOrderBook() {
        this.apiCall('/order-book')
            .then(data => {
                if (data.success && data.data) {
                    this.updateOrderBookDisplay(data.data);
                }
            })
            .catch(error => {
                console.error('Failed to refresh order book:', error);
            });
    }

    updateOrderBookDisplay(orderBook) {
        const orderBookDisplay = document.getElementById('orderBook');
        if (orderBookDisplay) {
            orderBookDisplay.innerHTML = `
                <div class="order-book">
                    <div class="order-book-item">
                        <div class="order-book-label">Current Order Book</div>
                        <div class="order-book-value">${orderBook.length} orders</div>
                    </div>
                </div>
            `;
        }
    }

    generateKiteToken() {
        this.generateToken('KITE');
    }

    generateDhanToken() {
        this.generateToken('DHAN');
    }

    generateKotakToken() {
        this.showNotification('Kotak Neo integration is coming soon.', 'info');
    }

    async testOrderPlace() {
        const broker = document.getElementById('brokerSelector')?.value || 'KITE';
        const selectedSymbol = document.getElementById('symbolSelector')?.value || 'NIFTY';
        
        const orderData = {
            broker: broker,
            symbol: selectedSymbol,
            transaction_type: 'BUY',
            option_type: 'PE', // Using PE for test
            strike: null, // ATM - let system calculate
            order_type: 'MARKET'
        };

        this.showNotification(`Placing test order via ${broker}...`, 'info');
        try {
            const response = await this.apiCall('/place-order', {
                method: 'POST',
                body: JSON.stringify(orderData)
            });

            if (response.success) {
                this.showNotification(`Test order placed successfully! ID: ${response.data.order_id}`, 'success');
            } else {
                throw new Error(response.error.message || 'Test order failed.');
            }
        } catch (error) {
            let errorMessage = error.message;
            if (errorMessage.includes('api_key') || errorMessage.includes('access_token')) {
                errorMessage = 'Authentication failed. Please regenerate your broker token.';
            }
            this.showNotification(errorMessage, 'error');
        }
    }

    async testOrderClose() {
        const broker = document.getElementById('brokerSelector')?.value || 'KITE';
        this.showNotification(`Closing last test order for ${broker}...`, 'info');
        try {
            await this.apiCall('/close-order', { method: 'POST', body: JSON.stringify({ broker }) });
            this.showNotification('Test close order request sent successfully.', 'success');
        } catch (error) {
            this.showNotification(error.message, 'error');
        }
    }

    async executeTradeFromSignal() {
        const signalCard = document.getElementById('currentSignalCard');
        const broker = document.getElementById('brokerSelector')?.value || 'KITE';
        
        if (!signalCard || !signalCard.dataset.signal) {
            this.showNotification('No signal available to execute', 'warning');
            return;
        }

        const signal = signalCard.dataset.signal;
        const buyOption = signalCard.dataset.buyOption;
        const sellOption = signalCard.dataset.sellOption;

        if (!buyOption || !sellOption) {
            this.showNotification('Signal data incomplete', 'warning');
            return;
        }

        // Extract numeric strike prices from option strings
        const buyStrike = parseInt(buyOption.replace(/[^0-9]/g, ''));
        const sellStrike = parseInt(sellOption.replace(/[^0-9]/g, ''));

        // Get selected symbol from dropdown
        const selectedSymbol = document.getElementById('symbolSelector')?.value || 'NIFTY';

        // Prepare both orders
        const buyOrderData = {
            broker: broker,
            symbol: selectedSymbol,
            transaction_type: 'BUY',
            option_type: 'CE',
            strike: buyStrike,
            order_type: 'MARKET'
        };

        const sellOrderData = {
            broker: broker,
            symbol: selectedSymbol,
            transaction_type: 'SELL',
            option_type: 'PE',
            strike: sellStrike,
            order_type: 'MARKET'
        };

        this.showNotification(`Executing both BUY and SELL trades via ${broker}...`, 'info');
        
        let successCount = 0;
        let errors = [];

        try {
            // Place BUY order
            const buyResponse = await this.apiCall('/place-order', {
                method: 'POST',
                body: JSON.stringify(buyOrderData)
            });

            if (buyResponse.success) {
                successCount++;
            } else {
                errors.push(`BUY: ${buyResponse.message}`);
            }
        } catch (error) {
            errors.push(`BUY: ${error.message}`);
        }

        try {
            // Place SELL order
            const sellResponse = await this.apiCall('/place-order', {
                method: 'POST',
                body: JSON.stringify(sellOrderData)
            });

            if (sellResponse.success) {
                successCount++;
            } else {
                errors.push(`SELL: ${sellResponse.message}`);
            }
        } catch (error) {
            errors.push(`SELL: ${error.message}`);
        }

        // Show results
        if (successCount === 2) {
            this.showNotification('Both BUY and SELL orders placed successfully!', 'success');
        } else if (successCount === 1) {
            this.showNotification(`1 order placed, 1 failed: ${errors.join(', ')}`, 'warning');
        } else {
            this.showNotification(`Both orders failed: ${errors.join(', ')}`, 'error');
        }
    }

    // Timer functionality
    startTimer() {
        this.apiCountdown = 30;
        this.updateTimer();
        
        setInterval(() => {
            this.updateTimer();
        }, 1000); // Update every second
        
        // API refresh every 30 seconds
        setInterval(() => {
            this.fetchSignalDetails();
            this.apiCountdown = 30;
        }, 30000);
    }

    updateTimer() {
        const lastUpdateEl = document.getElementById('lastUpdate');
        if (lastUpdateEl) {
            const now = new Date();
            this.apiCountdown--;
            if (this.apiCountdown < 0) this.apiCountdown = 30;
            lastUpdateEl.innerHTML = `${now.toLocaleTimeString()} <span style="margin-left:10px;font-weight:bold;color:green;">${this.apiCountdown}</span>`;
        }
    }
}

// Initialize the application when DOM is loaded
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new NiftyApp();

    // Make app globally available for debugging
    window.app = app;

    // Add version info to console
    console.log('NIFTY SuperTrend v2.0.0 - Enhanced UI Loaded');
    console.log('Type "app" in console for API access');
});

// Global functions for HTML access
window.generateBrokerToken = function (broker) {
    if (window.app) {
        window.app.generateToken(broker);
    }
};

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = NiftyApp;
}