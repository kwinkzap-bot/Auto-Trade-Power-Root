"""
Database models for NiftyAutoTrader.

This module defines the SQLAlchemy models for storing trading signals,
trade logs, and other application data with optimized indexing.
"""

from datetime import datetime, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
import logging

Base = declarative_base()

class Signal(Base):
    """
    Trading signal model with optimized indexing.

    Stores SuperTrend signals with all relevant market data and indicators.
    """
    __tablename__ = 'signals'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    dateTime = Column(DateTime, nullable=False, index=True)
    signal_type = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    price = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    supertrend_value = Column(Float)
    supertrend_direction = Column(String(10))
    atr_value = Column(Float)
    rms_value = Column(Float)
    volume = Column(Integer)
    timeframe = Column(String(10), nullable=False, default='5m')
    broker = Column(String(20), default='KITE')

    # Composite indexes for common queries
    __table_args__ = (
        Index('idx_symbol_dateTime', 'symbol', 'dateTime'),
        Index('idx_signal_type_dateTime', 'signal_type', 'dateTime'),
        Index('idx_symbol_type_time', 'symbol', 'signal_type', 'dateTime'),
    )

    def __repr__(self):
        return f"<Signal(symbol={self.symbol}, type={self.signal_type}, price={self.price})>"

class Trade(Base):
    """
    Trade execution model with comprehensive logging.

    Stores all trade executions with P&L tracking and broker information.
    """
    __tablename__ = 'trades'

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(50), unique=True, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    dateTime = Column(DateTime, nullable=False, index=True, default=datetime.utcnow)
    order_type = Column(String(10), nullable=False)  # BUY, SELL
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    status = Column(String(20), nullable=False, default='PENDING')  # PENDING, COMPLETE, CANCELLED, FAILED
    pnl = Column(Float)
    broker = Column(String(20), nullable=False, default='KITE')
    strategy = Column(String(50))
    notes = Column(Text)

    # Indexes for performance
    __table_args__ = (
        Index('idx_symbol_dateTime', 'symbol', 'dateTime'),
        Index('idx_status_dateTime', 'status', 'dateTime'),
        Index('idx_broker_dateTime', 'broker', 'dateTime'),
    )

    def __repr__(self):
        return f"<Trade(order_id={self.order_id}, symbol={self.symbol}, type={self.order_type})>"

class MarketData(Base):
    """
    Market data cache model for performance optimization.

    Stores frequently accessed market data with TTL support.
    """
    __tablename__ = 'market_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, index=True)
    dateTime = Column(DateTime, nullable=False, index=True)
    timeframe = Column(String(10), nullable=False, default='5m')
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    volume = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Composite indexes for data retrieval
    __table_args__ = (
        Index('idx_symbol_timeframe_dateTime', 'symbol', 'timeframe', 'dateTime'),
        Index('idx_dateTime_desc', 'dateTime'),
    )

    def __repr__(self):
        return f"<MarketData(symbol={self.symbol}, price={self.close_price})>"

class SystemHealth(Base):
    """
    System health monitoring model.

    Tracks system performance and health metrics.
    """
    __tablename__ = 'system_health'

    id = Column(Integer, primary_key=True, autoincrement=True)
    dateTime = Column(DateTime, nullable=False, index=True, default=datetime.utcnow)
    component = Column(String(50), nullable=False, index=True)  # signal_processor, trader, database, etc.
    status = Column(String(20), nullable=False)  # HEALTHY, WARNING, ERROR, CRITICAL
    response_time = Column(Float)  # Response time in seconds
    error_message = Column(Text)
    metadata_json = Column(Text)  # JSON metadata

    __table_args__ = (
        Index('idx_component_dateTime', 'component', 'dateTime'),
        Index('idx_status_dateTime', 'status', 'dateTime'),
    )

    def __repr__(self):
        return f"<SystemHealth(component={self.component}, status={self.status})>"

class DatabaseManager:
    """
    Database connection manager with connection pooling and optimization.

    Provides thread-safe database operations with proper connection management.
    """

    def __init__(self, database_url: str, pool_size: int = 10, max_overflow: int = 20):
        """
        Initialize database manager.

        Args:
            database_url: Database connection URL
            pool_size: Number of persistent connections
            max_overflow: Additional connections beyond pool_size
        """
        self.database_url = database_url
        self.engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_pre_ping=True,  # Verify connections before use
            pool_recycle=3600,   # Recycle connections after 1 hour
            echo=False  # Set to True for SQL debugging
        )

        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        # Create tables
        Base.metadata.create_all(bind=self.engine)

        self.logger = logging.getLogger(__name__)

    def get_session(self) -> Session:
        """
        Get database session.

        Returns:
            SQLAlchemy session
        """
        return self.SessionLocal()

    def save_signal(self, signal_data: dict) -> bool:
        """
        Save trading signal to database.

        Args:
            signal_data: Signal data dictionary

        Returns:
            True if successful, False otherwise
        """
        try:
            session = self.get_session()
            signal = Signal(**signal_data)
            session.add(signal)
            session.commit()
            session.close()
            return True
        except Exception as e:
            self.logger.error(f"Error saving signal: {e}")
            return False

    def save_trade(self, trade_data: dict) -> bool:
        """
        Save trade execution to database.

        Args:
            trade_data: Trade data dictionary

        Returns:
            True if successful, False otherwise
        """
        try:
            session = self.get_session()
            trade = Trade(**trade_data)
            session.add(trade)
            session.commit()
            session.close()
            return True
        except Exception as e:
            self.logger.error(f"Error saving trade: {e}")
            return False

    def get_recent_signals(self, symbol: str, limit: int = 100) -> list:
        """
        Get recent signals for a symbol.

        Args:
            symbol: Trading symbol
            limit: Maximum number of signals to return

        Returns:
            List of signal dictionaries
        """
        try:
            session = self.get_session()
            signals = (
                session.query(Signal)
                .filter(Signal.symbol == symbol)
                .order_by(Signal.dateTime.desc())
                .limit(limit)
                .all()
            )
            session.close()
            return [signal.__dict__ for signal in signals]
        except Exception as e:
            self.logger.error(f"Error fetching signals: {e}")
            return []

    def get_trades_by_date_range(self, start_date: datetime, end_date: datetime) -> list:
        """
        Get trades within date range.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of trade dictionaries
        """
        try:
            session = self.get_session()
            trades = (
                session.query(Trade)
                .filter(Trade.dateTime.between(start_date, end_date))
                .order_by(Trade.dateTime.desc())
                .all()
            )
            session.close()
            return [trade.__dict__ for trade in trades]
        except Exception as e:
            self.logger.error(f"Error fetching trades: {e}")
            return []

    def log_system_health(self, component: str, status: str, response_time: float = None,
                         error_message: str = None, metadata: dict = None) -> bool:
        """
        Log system health metrics.

        Args:
            component: System component name
            status: Health status
            response_time: Response time in seconds
            error_message: Error message if any
            metadata: Additional metadata

        Returns:
            True if successful, False otherwise
        """
        try:
            session = self.get_session()
            health = SystemHealth(
                component=component,
                status=status,
                response_time=response_time,
                error_message=error_message,
                metadata_json=str(metadata) if metadata else None
            )
            session.add(health)
            session.commit()
            session.close()
            return True
        except Exception as e:
            self.logger.error(f"Error logging system health: {e}")
            return False

    def get_health_metrics(self, component: str = None, hours: int = 24) -> list:
        """
        Get health metrics for analysis.

        Args:
            component: Optional component filter
            hours: Hours to look back

        Returns:
            List of health records
        """
        try:
            session = self.get_session()
            query = session.query(SystemHealth)

            if component:
                query = query.filter(SystemHealth.component == component)

            since_time = datetime.utcnow() - timedelta(hours=hours)
            query = query.filter(SystemHealth.dateTime >= since_time)

            health_records = query.order_by(SystemHealth.dateTime.desc()).all()
            session.close()
            return [record.__dict__ for record in health_records]
        except Exception as e:
            self.logger.error(f"Error fetching health metrics: {e}")
            return []

    def close(self):
        """Close database connections."""
        self.engine.dispose()
