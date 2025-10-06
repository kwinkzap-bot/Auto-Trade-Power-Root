// Trading utilities for NIFTY SuperTrend Application

class TradingUtils {
    constructor(appInstance) {
        // This class is now mostly for handling UI events on the trading page.
        // State is managed by the main NiftyApp instance.
        this.app = appInstance;
        this.init();
    }

    init() {
        this.setupOrderManagement();
    }

    // Enhanced order placement
    async placeOrder(orderData) {
        try {
            this.app.showLoading('Placing order...');

            // Delegate to the main app instance
            const result = await this.app.placeOrder(orderData);
            this.app.showNotification(`Order placed successfully: ${result.order_id}`, 'success');
            return result;
        } catch (error) {
            console.error('Order placement error:', error);
            // The main app's placeOrder method already shows a notification
            throw error;
        } finally {
            this.app.hideLoading();
        }
    }
    
    async cancelOrder(orderId) {
        // Delegate to main app instance if it exists
        return window.app.cancelOrder(orderId);
    }

    async modifyOrder(orderId, modifications) {
        // Delegate to main app instance if it exists
        return window.app.modifyOrder(orderId, modifications);
    }

    // Setup order management
    setupOrderManagement() {
        // Auto-refresh order book every 30 seconds
        setInterval(() => {
            this.refreshOrderBook();
        }, 30000);

        // Handle order form submissions
        document.addEventListener('submit', (event) => {
            const form = event.target;
            if (form.matches('.order-form')) {
                event.preventDefault(); // Ensure we prevent default submission
                this.handleOrderFormSubmission(form);
            }
        });

        // Handle quick order buttons
        document.addEventListener('click', (event) => {
            const button = event.target.closest('[data-quick-order]');
            if (button) {
                event.preventDefault();
                this.handleQuickOrder(button.dataset);
            }
        });
    }

    async handleOrderFormSubmission(form) {
        const btn = form.querySelector('button[type="submit"]');
        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Placing Order...';

        try {
            const orderData = {
                broker: document.getElementById('brokerSelect').value,
                transaction_type: document.getElementById('transactionType').value,
                option_type: document.getElementById('optionType').value,
                quantity: parseInt(document.getElementById('quantity').value),
                strike: document.getElementById('strikePrice').value || null,
                order_type: document.getElementById('orderType').value
            };

            await this.placeOrder(orderData);
            
            btn.innerHTML = '<i class="fas fa-check me-2"></i>Order Placed!';
            btn.classList.remove('btn-buy', 'btn-danger');
            btn.classList.add('btn-success');
            form.reset();
            // Assuming a function to reload recent orders exists
            if (typeof loadRecentOrders === 'function') {
                loadRecentOrders();
            }
        } catch (error) {
            // Error notification is handled by the placeOrder method
            btn.innerHTML = '<i class="fas fa-times me-2"></i>Failed';
            btn.classList.remove('btn-buy', 'btn-success');
            btn.classList.add('btn-danger');
        } finally {
            setTimeout(() => {
                btn.disabled = false;
                btn.classList.remove('btn-danger', 'btn-success');
                btn.classList.add('btn-buy');
                btn.innerHTML = originalText;
            }, 3000);
        }
    }

    handleQuickOrder(data) {
        const orderData = {
            symbol: data.quickOrderSymbol || 'NIFTY',
            transaction_type: data.quickOrderType,
            quantity: parseInt(data.quickOrderQuantity) || 1,
            type: data.quickOrderOrderType || 'MARKET'
        };

        this.placeOrder(orderData);
    }

    addToWatchlist(symbol) {
        if (!this.watchlist.includes(symbol)) {
            this.watchlist.push(symbol);
            this.saveWatchlist();
            this.updateWatchlistDisplay();
            this.showNotification(`${symbol} added to watchlist`, 'success');
        }
    }

    removeFromWatchlist(symbol) {
        const index = this.watchlist.indexOf(symbol);
        if (index > -1) {
            this.watchlist.splice(index, 1);
            this.saveWatchlist();
            this.updateWatchlistDisplay();
            this.showNotification(`${symbol} removed from watchlist`, 'info');
        }
    }

    saveWatchlist() {
        try {
            localStorage.setItem('nifty_watchlist', JSON.stringify(this.watchlist));
        } catch (error) {
            console.error('Error saving watchlist:', error);
        }
    }

    updateWatchlistDisplay() {
        const container = document.getElementById('watchlist-container');
        if (!container) return;

        container.innerHTML = '';

        this.watchlist.forEach(symbol => {
            const item = document.createElement('div');
            item.className = 'watchlist-item';
            item.innerHTML = `
                <span>${symbol}</span>
                <button onclick="tradingUtils.removeFromWatchlist('${symbol}')" class="btn btn-sm btn-outline-danger">
                    <i class="fas fa-times"></i>
                </button>
            `;
            container.appendChild(item);
        });
    }

    // Utility functions
    formatCurrency(amount) { // Delegate
        return window.app ? window.app.formatCurrency(amount) : amount;
    }

    formatPrice(price) {
        return new Intl.NumberFormat('en-IN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }).format(price);
    }

    showLoading(message = 'Loading...') {
        const loader = document.createElement('div');
        loader.id = 'trading-loader';
        loader.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
        `;
        loader.innerHTML = `
            <div style="background: white; padding: 20px; border-radius: 10px; text-align: center;">
                <div class="spinner-enhanced" style="margin-bottom: 10px;"></div>
                <div>${message}</div>
            </div>
        `;
        document.body.appendChild(loader);
    }

    hideLoading() {
        const loader = document.getElementById('trading-loader');
        if (loader) {
            loader.remove();
        }
    }

    showNotification(message, type = 'info') {
        if (this.app) {
            this.app.showNotification(message, type);
        } else {
            alert(message);
        }
    }

    refreshOrderBook() {
        // Delegate to main app instance
        this.app.refreshOrderBook();
    }

    updateOrderBookDisplay(orders) {
        const container = document.getElementById('order-book-container');
        if (!container) return;

        container.innerHTML = '';

        orders.forEach(order => {
            this.addOrderToDisplay(order, container);
        });
    }

    addOrderToDisplay(order, container) {
        const orderElement = document.createElement('div');
        orderElement.className = `order-item order-${order.status.toLowerCase()}`;
        orderElement.dataset.orderId = order.order_id;

        orderElement.innerHTML = `
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <strong>${order.symbol}</strong>
                    <span class="badge bg-${this.getStatusColor(order.status)} ms-2">${order.status}</span>
                </div>
                <div class="text-end">
                    <div>${order.transaction_type} ${order.quantity}</div>
                    <small class="text-muted">${this.formatPrice(order.price)}</small>
                </div>
            </div>
        `;

        container.appendChild(orderElement);
    }

    getStatusColor(status) {
        const colors = {
            'COMPLETE': 'success',
            'OPEN': 'primary',
            'PENDING': 'warning',
            'CANCELLED': 'secondary',
            'REJECTED': 'danger'
        };
        return colors[status] || 'secondary';
    }
}

// Initialize trading utilities
let tradingUtils;
document.addEventListener('DOMContentLoaded', () => {
    // Ensure the main app instance is available
    if (window.app) {
        tradingUtils = new TradingUtils(window.app);
        window.tradingUtils = tradingUtils;
    }
});