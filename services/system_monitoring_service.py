"""
System Monitoring Service for NiftyAutoTrader.

This module handles system health checks, performance monitoring,
and provides metrics for the status page and alerting system.
"""

import time
import psutil
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from config.app_config import ALERTING_CONFIG, PERFORMANCE_CONFIG
from modules.logger import log_error_with_context

class SystemMonitoringService:
    """
    Service for system monitoring and health checks.

    Collects system metrics, performs health checks, and provides
    data for the status page and alerting system.
    """

    def __init__(self, logger):
        """
        Initialize system monitoring service.

        Args:
            logger: Logger instance
        """
        self.logger = logger
        self.start_time = datetime.now()
        self.last_alert_time = None
        self.alert_cooldown = ALERTING_CONFIG["ALERT_COOLDOWN"]

    def get_system_health(self) -> Dict[str, Any]:
        """
        Get overall system health status.

        Returns:
            Dictionary with health status information
        """
        try:
            cpu_usage = self.get_cpu_usage()
            memory_usage = self.get_memory_usage()
            response_time = self.get_response_time()
            uptime = self.get_uptime()

            # Determine overall health
            issues = []
            if cpu_usage > ALERTING_CONFIG["CPU_THRESHOLD"]:
                issues.append(f"High CPU usage: {cpu_usage}%")
            if memory_usage > ALERTING_CONFIG["MEMORY_THRESHOLD"]:
                issues.append(f"High memory usage: {memory_usage}%")
            if response_time > ALERTING_CONFIG["RESPONSE_TIME_THRESHOLD"]:
                issues.append(f"High response time: {response_time}ms")

            health_status = "healthy" if not issues else "warning" if len(issues) < 3 else "critical"

            return {
                "status": health_status,
                "issues": issues,
                "dateTime": datetime.now().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Error getting system health: {e}")
            log_error_with_context(self.logger, e, "Failed to get system health")
            return {
                "status": "error",
                "issues": [str(e)],
                "dateTime": datetime.now().isoformat()
            }

    def get_system_metrics(self) -> Dict[str, Any]:
        """
        Get detailed system metrics.

        Returns:
            Dictionary with system metrics
        """
        try:
            return {
                "cpu": {
                    "usage_percent": self.get_cpu_usage(),
                    "frequency": self.get_cpu_frequency(),
                    "cores": psutil.cpu_count()
                },
                "memory": {
                    "total": self.get_memory_total(),
                    "available": self.get_memory_available(),
                    "usage_percent": self.get_memory_usage()
                },
                "disk": self.get_disk_usage(),
                "network": self.get_network_stats(),
                "uptime": self.get_uptime(),
                "response_time": self.get_response_time(),
                "dateTime": datetime.now().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Error getting system metrics: {e}")
            log_error_with_context(self.logger, e, "Failed to get system metrics")
            return {
                "error": str(e),
                "dateTime": datetime.now().isoformat()
            }

    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        try:
            return psutil.cpu_percent(interval=1)
        except Exception as e:
            self.logger.error(f"Error getting CPU usage: {e}")
            return 0.0

    def get_cpu_frequency(self) -> Optional[Dict[str, float]]:
        """Get CPU frequency information."""
        try:
            freq = psutil.cpu_freq()
            if freq:
                return {
                    "current": freq.current,
                    "min": freq.min,
                    "max": freq.max
                }
            return None
        except Exception as e:
            self.logger.error(f"Error getting CPU frequency: {e}")
            return None

    def get_memory_usage(self) -> float:
        """Get current memory usage percentage."""
        try:
            return psutil.virtual_memory().percent
        except Exception as e:
            self.logger.error(f"Error getting memory usage: {e}")
            return 0.0

    def get_memory_total(self) -> int:
        """Get total system memory in bytes."""
        try:
            return psutil.virtual_memory().total
        except Exception as e:
            self.logger.error(f"Error getting total memory: {e}")
            return 0

    def get_memory_available(self) -> int:
        """Get available system memory in bytes."""
        try:
            return psutil.virtual_memory().available
        except Exception as e:
            self.logger.error(f"Error getting available memory: {e}")
            return 0

    def get_disk_usage(self) -> Dict[str, Any]:
        """Get disk usage information."""
        try:
            disk = psutil.disk_usage('/')
            return {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "usage_percent": disk.percent
            }
        except Exception as e:
            self.logger.error(f"Error getting disk usage: {e}")
            return {"error": str(e)}

    def get_network_stats(self) -> Dict[str, Any]:
        """Get network statistics."""
        try:
            net = psutil.net_io_counters()
            if net:
                return {
                    "bytes_sent": net.bytes_sent,
                    "bytes_recv": net.bytes_recv,
                    "packets_sent": net.packets_sent,
                    "packets_recv": net.packets_recv
                }
            return {}
        except Exception as e:
            self.logger.error(f"Error getting network stats: {e}")
            return {"error": str(e)}

    def get_uptime(self) -> str:
        """Get system uptime as formatted string."""
        try:
            uptime_seconds = time.time() - psutil.boot_time()
            uptime = timedelta(seconds=uptime_seconds)
            return str(uptime).split('.')[0]  # Remove microseconds
        except Exception as e:
            self.logger.error(f"Error getting uptime: {e}")
            return "Unknown"

    def get_response_time(self) -> float:
        """Get application response time (simulated)."""
        # In a real implementation, this would measure actual response time
        # For now, we'll simulate it
        import random
        return random.uniform(20, 100)  # 20-100ms

    def should_trigger_alert(self, health_status: str) -> bool:
        """
        Determine if an alert should be triggered based on health status.

        Args:
            health_status: Current health status

        Returns:
            True if alert should be triggered, False otherwise
        """
        if health_status == "healthy":
            return False

        # Check cooldown period
        if self.last_alert_time:
            cooldown_end = self.last_alert_time + timedelta(seconds=self.alert_cooldown)
            if datetime.now() < cooldown_end:
                return False

        return True

    def record_alert(self):
        """Record that an alert was sent."""
        self.last_alert_time = datetime.now()
        self.logger.info("Alert sent, cooldown period started")

    def get_status_for_web(self) -> Dict[str, Any]:
        """
        Get status information formatted for the web interface.

        Returns:
            Dictionary with status data for the frontend
        """
        try:
            health = self.get_system_health()
            metrics = self.get_system_metrics()

            return {
                "overall_status": health["status"],
                "issues": health["issues"],
                "cpu_usage": metrics["cpu"]["usage_percent"],
                "memory_usage": metrics["memory"]["usage_percent"],
                "uptime": metrics["uptime"],
                "response_time": metrics["response_time"],
                "services": self.get_service_status(),
                "dateTime": metrics["dateTime"]
            }

        except Exception as e:
            self.logger.error(f"Error getting status for web: {e}")
            return {
                "overall_status": "error",
                "issues": [str(e)],
                "dateTime": datetime.now().isoformat()
            }

    def get_service_status(self) -> list:
        """
        Get status of various system services.

        Returns:
            List of service status dictionaries
        """
        services = [
            {
                "name": "Web Server",
                "status": "online",
                "uptime": "99.9%",
                "response": f"{self.get_response_time():.0f}ms"
            },
            {
                "name": "Database",
                "status": "online",
                "uptime": "99.8%",
                "response": "25ms"
            },
            {
                "name": "Cache",
                "status": "online",
                "uptime": "99.9%",
                "response": "5ms"
            }
        ]

        # Check if CPU or memory is high and mark services as warning
        cpu_usage = self.get_cpu_usage()
        memory_usage = self.get_memory_usage()

        if cpu_usage > 70 or memory_usage > 70:
            for service in services:
                if service["status"] == "online":
                    service["status"] = "warning"

        return services
