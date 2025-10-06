// Chart utilities for NIFTY SuperTrend Application

class ChartUtils {
    constructor() {
        this.charts = new Map();
        this.colors = {
            primary: '#667eea',
            success: '#28a745',
            danger: '#dc3545',
            warning: '#ffc107',
            info: '#17a2b8',
            secondary: '#6c757d',
            buy: '#28a745',
            sell: '#dc3545',
            neutral: '#6c757d'
        };
    }

    // Create a simple line chart
    createLineChart(canvasId, data, options = {}) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return null;

        const ctx = canvas.getContext('2d');
        const chart = new LineChart(ctx, data, options);
        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create a candlestick chart
    createCandlestickChart(canvasId, data, options = {}) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return null;

        const ctx = canvas.getContext('2d');
        const chart = new CandlestickChart(ctx, data, options);
        this.charts.set(canvasId, chart);
        return chart;
    }

    // Create a performance chart
    createPerformanceChart(canvasId, data, options = {}) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return null;

        const ctx = canvas.getContext('2d');
        const chart = new PerformanceChart(ctx, data, options);
        this.charts.set(canvasId, chart);
        return chart;
    }

    // Update chart data
    updateChart(chartId, newData) {
        const chart = this.charts.get(chartId);
        if (chart && chart.update) {
            chart.update(newData);
        }
    }

    // Destroy a chart
    destroyChart(chartId) {
        const chart = this.charts.get(chartId);
        if (chart && chart.destroy) {
            chart.destroy();
        }
        this.charts.delete(chartId);
    }

    // Resize all charts
    resizeAllCharts() {
        this.charts.forEach(chart => {
            if (chart.resize) {
                chart.resize();
            }
        });
    }
}

// Base Chart Class
class BaseChart {
    constructor(ctx, data, options = {}) {
        this.ctx = ctx;
        this.data = data;
        this.options = {
            width: 800,
            height: 400,
            padding: { top: 20, right: 20, bottom: 40, left: 60 },
            colors: {
                background: 'rgba(255, 255, 255, 0.9)',
                grid: 'rgba(0, 0, 0, 0.1)',
                text: '#333'
            },
            animation: true,
            ...options
        };

        this.width = this.options.width;
        this.height = this.options.height;
        this.canvasWidth = this.ctx.canvas.width = this.width;
        this.canvasHeight = this.ctx.canvas.height = this.height;

        this.init();
    }

    init() {
        this.setupCanvas();
        this.calculateDimensions();
        this.draw();
    }

    setupCanvas() {
        this.ctx.fillStyle = this.options.colors.background;
        this.ctx.fillRect(0, 0, this.width, this.height);
    }

    calculateDimensions() {
        this.plotWidth = this.width - this.options.padding.left - this.options.padding.right;
        this.plotHeight = this.height - this.options.padding.top - this.options.padding.bottom;
        this.plotX = this.options.padding.left;
        this.plotY = this.options.padding.top;
    }

    drawGrid() {
        this.ctx.strokeStyle = this.options.colors.grid;
        this.ctx.lineWidth = 1;

        // Vertical grid lines
        for (let i = 0; i <= 10; i++) {
            const x = this.plotX + (i * this.plotWidth) / 10;
            this.ctx.beginPath();
            this.ctx.moveTo(x, this.plotY);
            this.ctx.lineTo(x, this.plotY + this.plotHeight);
            this.ctx.stroke();
        }

        // Horizontal grid lines
        for (let i = 0; i <= 5; i++) {
            const y = this.plotY + (i * this.plotHeight) / 5;
            this.ctx.beginPath();
            this.ctx.moveTo(this.plotX, y);
            this.ctx.lineTo(this.plotX + this.plotWidth, y);
            this.ctx.stroke();
        }
    }

    drawAxes() {
        this.ctx.strokeStyle = '#333';
        this.ctx.lineWidth = 2;

        // Y-axis
        this.ctx.beginPath();
        this.ctx.moveTo(this.plotX, this.plotY);
        this.ctx.lineTo(this.plotX, this.plotY + this.plotHeight);
        this.ctx.stroke();

        // X-axis
        this.ctx.beginPath();
        this.ctx.moveTo(this.plotX, this.plotY + this.plotHeight);
        this.ctx.lineTo(this.plotX + this.plotWidth, this.plotY + this.plotHeight);
        this.ctx.stroke();
    }

    drawText(text, x, y, options = {}) {
        this.ctx.fillStyle = options.color || this.options.colors.text;
        this.ctx.font = options.font || '12px Arial';
        this.ctx.textAlign = options.align || 'left';
        this.ctx.textBaseline = options.baseline || 'middle';
        this.ctx.fillText(text, x, y);
    }

    resize() {
        this.canvasWidth = this.ctx.canvas.width = this.width;
        this.canvasHeight = this.ctx.canvas.height = this.height;
        this.draw();
    }

    destroy() {
        // Cleanup if needed
    }
}

// Line Chart Implementation
class LineChart extends BaseChart {
    constructor(ctx, data, options = {}) {
        super(ctx, data, options);
    }

    draw() {
        this.setupCanvas();
        this.drawGrid();
        this.drawAxes();
        this.drawLine();
        this.drawPoints();
        this.drawLabels();
    }

    drawLine() {
        if (this.data.length === 0) return;

        this.ctx.strokeStyle = this.options.lineColor || this.colors.primary;
        this.ctx.lineWidth = 2;
        this.ctx.beginPath();

        const stepX = this.plotWidth / (this.data.length - 1);

        this.data.forEach((point, index) => {
            const x = this.plotX + index * stepX;
            const y = this.plotY + this.plotHeight - (point.value * this.plotHeight / this.getMaxValue());

            if (index === 0) {
                this.ctx.moveTo(x, y);
            } else {
                this.ctx.lineTo(x, y);
            }
        });

        this.ctx.stroke();
    }

    drawPoints() {
        if (this.data.length === 0) return;

        this.ctx.fillStyle = this.options.pointColor || this.colors.primary;
        const stepX = this.plotWidth / (this.data.length - 1);

        this.data.forEach((point, index) => {
            const x = this.plotX + index * stepX;
            const y = this.plotY + this.plotHeight - (point.value * this.plotHeight / this.getMaxValue());

            this.ctx.beginPath();
            this.ctx.arc(x, y, 4, 0, 2 * Math.PI);
            this.ctx.fill();
        });
    }

    drawLabels() {
        // Y-axis labels
        const maxValue = this.getMaxValue();
        for (let i = 0; i <= 5; i++) {
            const value = (maxValue * i) / 5;
            const y = this.plotY + this.plotHeight - (i * this.plotHeight) / 5;
            this.drawText(value.toFixed(2), this.plotX - 10, y, { align: 'right' });
        }

        // X-axis labels
        const stepX = this.plotWidth / (this.data.length - 1);
        this.data.forEach((point, index) => {
            if (index % Math.ceil(this.data.length / 5) === 0) {
                const x = this.plotX + index * stepX;
                this.drawText(point.label || index.toString(), x, this.plotY + this.plotHeight + 20, { align: 'center' });
            }
        });
    }

    getMaxValue() {
        return Math.max(...this.data.map(d => d.value));
    }

    update(newData) {
        this.data = newData;
        this.draw();
    }
}

// Candlestick Chart Implementation
class CandlestickChart extends BaseChart {
    constructor(ctx, data, options = {}) {
        super(ctx, data, options);
    }

    draw() {
        this.setupCanvas();
        this.drawGrid();
        this.drawAxes();
        this.drawCandlesticks();
        this.drawLabels();
    }

    drawCandlesticks() {
        if (this.data.length === 0) return;

        const candleWidth = Math.max(2, this.plotWidth / this.data.length * 0.8);
        const stepX = this.plotWidth / (this.data.length - 1);

        this.data.forEach((candle, index) => {
            const x = this.plotX + index * stepX;
            const openY = this.plotY + this.plotHeight - (candle.open * this.plotHeight / this.getMaxValue());
            const highY = this.plotY + this.plotHeight - (candle.high * this.plotHeight / this.getMaxValue());
            const lowY = this.plotY + this.plotHeight - (candle.low * this.plotHeight / this.getMaxValue());
            const closeY = this.plotY + this.plotHeight - (candle.close * this.plotHeight / this.getMaxValue());

            const isGreen = candle.close > candle.open;

            // Draw high-low line
            this.ctx.strokeStyle = isGreen ? this.colors.success : this.colors.danger;
            this.ctx.lineWidth = 1;
            this.ctx.beginPath();
            this.ctx.moveTo(x + candleWidth / 2, highY);
            this.ctx.lineTo(x + candleWidth / 2, lowY);
            this.ctx.stroke();

            // Draw candle body
            this.ctx.fillStyle = isGreen ? this.colors.success : this.colors.danger;
            const bodyTop = Math.min(openY, closeY);
            const bodyHeight = Math.abs(openY - closeY);
            this.ctx.fillRect(x, bodyTop, candleWidth, bodyHeight);
        });
    }

    drawLabels() {
        // Y-axis labels
        const maxValue = this.getMaxValue();
        for (let i = 0; i <= 5; i++) {
            const value = (maxValue * i) / 5;
            const y = this.plotY + this.plotHeight - (i * this.plotHeight) / 5;
            this.drawText(value.toFixed(2), this.plotX - 10, y, { align: 'right' });
        }

        // X-axis labels (time labels)
        const stepX = this.plotWidth / (this.data.length - 1);
        this.data.forEach((candle, index) => {
            if (index % Math.ceil(this.data.length / 5) === 0) {
                const x = this.plotX + index * stepX;
                const time = new Date(candle.time).toLocaleTimeString();
                this.drawText(time, x, this.plotY + this.plotHeight + 20, { align: 'center' });
            }
        });
    }

    getMaxValue() {
        return Math.max(...this.data.map(d => d.high));
    }

    update(newData) {
        this.data = newData;
        this.draw();
    }
}

// Performance Chart Implementation
class PerformanceChart extends BaseChart {
    constructor(ctx, data, options = {}) {
        super(ctx, data, options);
    }

    draw() {
        this.setupCanvas();
        this.drawGrid();
        this.drawAxes();
        this.drawPerformanceLine();
        this.drawBenchmark();
        this.drawLabels();
    }

    drawPerformanceLine() {
        if (this.data.length === 0) return;

        this.ctx.strokeStyle = this.colors.primary;
        this.ctx.lineWidth = 3;
        this.ctx.beginPath();

        const stepX = this.plotWidth / (this.data.length - 1);

        this.data.forEach((point, index) => {
            const x = this.plotX + index * stepX;
            const y = this.plotY + this.plotHeight - (point.pnl * this.plotHeight / this.getMaxValue());

            if (index === 0) {
                this.ctx.moveTo(x, y);
            } else {
                this.ctx.lineTo(x, y);
            }
        });

        this.ctx.stroke();

        // Fill area under curve
        this.ctx.lineTo(this.plotX + this.plotWidth, this.plotY + this.plotHeight);
        this.ctx.lineTo(this.plotX, this.plotY + this.plotHeight);
        this.ctx.closePath();

        this.ctx.fillStyle = 'rgba(102, 126, 234, 0.1)';
        this.ctx.fill();
    }

    drawBenchmark() {
        if (this.data.length === 0) return;

        this.ctx.strokeStyle = this.colors.secondary;
        this.ctx.lineWidth = 2;
        this.ctx.setLineDash([5, 5]);
        this.ctx.beginPath();

        const stepX = this.plotWidth / (this.data.length - 1);
        const benchmarkValue = this.data[0].benchmark || 0;

        this.data.forEach((point, index) => {
            const x = this.plotX + index * stepX;
            const y = this.plotY + this.plotHeight - (benchmarkValue * this.plotHeight / this.getMaxValue());

            if (index === 0) {
                this.ctx.moveTo(x, y);
            } else {
                this.ctx.lineTo(x, y);
            }
        });

        this.ctx.stroke();
        this.ctx.setLineDash([]);
    }

    drawLabels() {
        // Y-axis labels
        const maxValue = this.getMaxValue();
        for (let i = 0; i <= 5; i++) {
            const value = (maxValue * i) / 5;
            const y = this.plotY + this.plotHeight - (i * this.plotHeight) / 5;
            this.drawText(this.formatCurrency(value), this.plotX - 10, y, { align: 'right' });
        }

        // X-axis labels
        const stepX = this.plotWidth / (this.data.length - 1);
        this.data.forEach((point, index) => {
            if (index % Math.ceil(this.data.length / 5) === 0) {
                const x = this.plotX + index * stepX;
                const date = new Date(point.date).toLocaleDateString();
                this.drawText(date, x, this.plotY + this.plotHeight + 20, { align: 'center' });
            }
        });
    }

    getMaxValue() {
        return Math.max(...this.data.map(d => d.pnl));
    }

    formatCurrency(amount) {
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        }).format(amount);
    }

    update(newData) {
        this.data = newData;
        this.draw();
    }
}

// Utility functions for chart data formatting
class ChartDataUtils {
    static formatPriceData(rawData) {
        return rawData.map(item => ({
            time: item.dateTime,
            open: item.open,
            high: item.high,
            low: item.low,
            close: item.close,
            volume: item.volume
        }));
    }

    static formatSignalData(rawData) {
        return rawData.map(item => ({
            label: item.time,
            value: item.strength,
            type: item.type
        }));
    }

    static formatPerformanceData(rawData) {
        return rawData.map(item => ({
            date: item.date,
            pnl: item.pnl,
            benchmark: item.benchmark
        }));
    }

    static generateSampleData(points = 50) {
        const data = [];
        let baseValue = 100;

        for (let i = 0; i < points; i++) {
            const change = (Math.random() - 0.5) * 10;
            baseValue += change;

            data.push({
                time: new Date(Date.now() - (points - i) * 60000).toISOString(),
                open: baseValue - Math.random() * 5,
                high: baseValue + Math.random() * 5,
                low: baseValue - Math.random() * 5,
                close: baseValue,
                volume: Math.floor(Math.random() * 1000) + 100
            });
        }

        return data;
    }
}

// Initialize chart utilities
let chartUtils;
document.addEventListener('DOMContentLoaded', () => {
    chartUtils = new ChartUtils();
    window.chartUtils = chartUtils;
    window.ChartDataUtils = ChartDataUtils;
});
