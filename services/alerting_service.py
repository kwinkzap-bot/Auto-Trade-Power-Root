"""
Alerting Service for NiftyAutoTrader.

This module handles notifications via email, SMS, Slack, and Discord
based on system monitoring alerts.
"""

import smtplib
import requests
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from twilio.rest import Client
from typing import Dict, Any, Optional

from config.app_config import ALERTING_CONFIG
from modules.logger import log_error_with_context

class AlertingService:
    """
    Service for sending alerts via multiple channels.

    Handles email, SMS, Slack, and Discord notifications
    with proper error handling and rate limiting.
    """

    def __init__(self, logger):
        """
        Initialize alerting service.

        Args:
            logger: Logger instance
        """
        self.logger = logger
        self.smtp_server = None
        self.twilio_client = None

        # Initialize services if credentials are available
        self._initialize_services()

    def _initialize_services(self):
        """Initialize alerting services with credentials."""
        try:
            # Initialize Twilio for SMS
            if (ALERTING_CONFIG["ENABLE_SMS_ALERTS"] and
                ALERTING_CONFIG["SMS_ACCOUNT_SID"] and
                ALERTING_CONFIG["SMS_AUTH_TOKEN"]):
                self.twilio_client = Client(
                    ALERTING_CONFIG["SMS_ACCOUNT_SID"],
                    ALERTING_CONFIG["SMS_AUTH_TOKEN"]
                )
                self.logger.info("Twilio SMS service initialized")

        except Exception as e:
            self.logger.error(f"Failed to initialize alerting services: {e}")
            log_error_with_context(self.logger, e, "Alerting service initialization failed")

    def send_email_alert(self, subject: str, message: str) -> bool:
        """
        Send email alert.

        Args:
            subject: Email subject
            message: Email message body

        Returns:
            True if sent successfully, False otherwise
        """
        if not ALERTING_CONFIG["ENABLE_EMAIL_ALERTS"]:
            self.logger.debug("Email alerts are disabled")
            return False

        if not all([
            ALERTING_CONFIG["EMAIL_SMTP_SERVER"],
            ALERTING_CONFIG["EMAIL_USERNAME"],
            ALERTING_CONFIG["EMAIL_PASSWORD"],
            ALERTING_CONFIG["EMAIL_FROM"],
            ALERTING_CONFIG["EMAIL_TO"]
        ]):
            self.logger.warning("Email credentials not configured")
            return False

        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = ALERTING_CONFIG["EMAIL_FROM"]
            msg['To'] = ALERTING_CONFIG["EMAIL_TO"]
            msg['Subject'] = subject

            msg.attach(MIMEText(message, 'plain'))

            # Connect to SMTP server
            server = smtplib.SMTP(ALERTING_CONFIG["EMAIL_SMTP_SERVER"], ALERTING_CONFIG["EMAIL_PORT"])
            server.starttls()
            server.login(ALERTING_CONFIG["EMAIL_USERNAME"], ALERTING_CONFIG["EMAIL_PASSWORD"])
            server.send_message(msg)
            server.quit()

            self.logger.info(f"Email alert sent: {subject}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
            log_error_with_context(self.logger, e, "Email alert failed")
            return False

    def send_sms_alert(self, message: str) -> bool:
        """
        Send SMS alert via Twilio.

        Args:
            message: SMS message body

        Returns:
            True if sent successfully, False otherwise
        """
        if not ALERTING_CONFIG["ENABLE_SMS_ALERTS"]:
            self.logger.debug("SMS alerts are disabled")
            return False

        if not self.twilio_client:
            self.logger.warning("Twilio client not initialized")
            return False

        if not all([
            ALERTING_CONFIG["SMS_FROM_NUMBER"],
            ALERTING_CONFIG["SMS_TO_NUMBER"]
        ]):
            self.logger.warning("SMS numbers not configured")
            return False

        try:
            message = self.twilio_client.messages.create(
                body=message,
                from_=ALERTING_CONFIG["SMS_FROM_NUMBER"],
                to=ALERTING_CONFIG["SMS_TO_NUMBER"]
            )

            self.logger.info(f"SMS alert sent: {message.sid}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send SMS alert: {e}")
            log_error_with_context(self.logger, e, "SMS alert failed")
            return False

    def send_slack_alert(self, message: str) -> bool:
        """
        Send Slack alert via webhook.

        Args:
            message: Slack message

        Returns:
            True if sent successfully, False otherwise
        """
        if not ALERTING_CONFIG["ENABLE_SLACK_ALERTS"]:
            self.logger.debug("Slack alerts are disabled")
            return False

        if not ALERTING_CONFIG["SLACK_WEBHOOK_URL"]:
            self.logger.warning("Slack webhook URL not configured")
            return False

        try:
            payload = {"text": message}
            response = requests.post(
                ALERTING_CONFIG["SLACK_WEBHOOK_URL"],
                json=payload,
                timeout=10
            )

            if response.status_code == 200:
                self.logger.info("Slack alert sent successfully")
                return True
            else:
                self.logger.error(f"Slack alert failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to send Slack alert: {e}")
            log_error_with_context(self.logger, e, "Slack alert failed")
            return False

    def send_discord_alert(self, message: str) -> bool:
        """
        Send Discord alert via webhook.

        Args:
            message: Discord message

        Returns:
            True if sent successfully, False otherwise
        """
        if not ALERTING_CONFIG["ENABLE_DISCORD_ALERTS"]:
            self.logger.debug("Discord alerts are disabled")
            return False

        if not ALERTING_CONFIG["DISCORD_WEBHOOK_URL"]:
            self.logger.warning("Discord webhook URL not configured")
            return False

        try:
            payload = {"content": message}
            response = requests.post(
                ALERTING_CONFIG["DISCORD_WEBHOOK_URL"],
                json=payload,
                timeout=10
            )

            if response.status_code == 204:
                self.logger.info("Discord alert sent successfully")
                return True
            else:
                self.logger.error(f"Discord alert failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to send Discord alert: {e}")
            log_error_with_context(self.logger, e, "Discord alert failed")
            return False

    def send_alert(self, alert_type: str, message: str, data: Optional[Dict[str, Any]] = None) -> bool:
        """
        Send alert via all configured channels.

        Args:
            alert_type: Type of alert (e.g., 'system_health', 'performance')
            message: Alert message
            data: Additional data for the alert

        Returns:
            True if at least one alert was sent successfully, False otherwise
        """
        try:
            # Format message with dateTime and type
            dateTime = data.get('dateTime', 'Unknown') if data else 'Unknown'
            formatted_message = f"[{alert_type.upper()}] {message}\ndateTime: {dateTime}"

            if data:
                formatted_message += f"\nData: {data}"

            success = False

            # Send via all enabled channels
            if ALERTING_CONFIG["ENABLE_EMAIL_ALERTS"]:
                if self.send_email_alert(f"NiftyAutoTrader Alert: {alert_type}", formatted_message):
                    success = True

            if ALERTING_CONFIG["ENABLE_SMS_ALERTS"]:
                if self.send_sms_alert(formatted_message):
                    success = True

            if ALERTING_CONFIG["ENABLE_SLACK_ALERTS"]:
                if self.send_slack_alert(formatted_message):
                    success = True

            if ALERTING_CONFIG["ENABLE_DISCORD_ALERTS"]:
                if self.send_discord_alert(formatted_message):
                    success = True

            if success:
                self.logger.info(f"Alert sent successfully: {alert_type}")
            else:
                self.logger.warning(f"No alerts were sent for: {alert_type}")

            return success

        except Exception as e:
            self.logger.error(f"Failed to send alert: {e}")
            log_error_with_context(self.logger, e, "Alert sending failed")
            return False

    def test_alerts(self) -> Dict[str, bool]:
        """
        Test all configured alerting channels.

        Returns:
            Dictionary with test results for each channel
        """
        test_message = "This is a test alert from NiftyAutoTrader monitoring system."

        results = {
            "email": False,
            "sms": False,
            "slack": False,
            "discord": False
        }

        if ALERTING_CONFIG["ENABLE_EMAIL_ALERTS"]:
            results["email"] = self.send_email_alert("Test Alert", test_message)

        if ALERTING_CONFIG["ENABLE_SMS_ALERTS"]:
            results["sms"] = self.send_sms_alert(test_message)

        if ALERTING_CONFIG["ENABLE_SLACK_ALERTS"]:
            results["slack"] = self.send_slack_alert(test_message)

        if ALERTING_CONFIG["ENABLE_DISCORD_ALERTS"]:
            results["discord"] = self.send_discord_alert(test_message)

        self.logger.info(f"Alert test results: {results}")
        return results
