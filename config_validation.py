#!/usr/bin/env python3
"""
Configuration Validation Script for NiftyAutoTrader.

This script validates all configuration files for consistency and tests
configuration loading in different environments.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List
import json

def validate_app_config() -> Dict[str, Any]:
    """Validate app_config.py for consistency."""
    print("🔍 Validating app_config.py...")

    issues = []

    # Check AVAILABLE_SYMBOLS structure
    from config.app_config import AVAILABLE_SYMBOLS, AVAILABLE_TIMEFRAMES, APP_CONFIG

    for symbol, config in AVAILABLE_SYMBOLS.items():
        required_keys = ['yfinance', 'trading', 'strike_gap']
        for key in required_keys:
            if key not in config:
                issues.append(f"Missing key '{key}' in symbol '{symbol}' configuration")

    # Check timeframe consistency
    if APP_CONFIG['CURRENT_TIMEFRAME'] not in AVAILABLE_TIMEFRAMES:
        issues.append(f"Current timeframe '{APP_CONFIG['CURRENT_TIMEFRAME']}' not in available timeframes")

    # Check symbol consistency
    if APP_CONFIG['CURRENT_SYMBOL'] not in AVAILABLE_SYMBOLS:
        issues.append(f"Current symbol '{APP_CONFIG.current_symbol}' not in available symbols")

    # Validate numeric parameters
    if APP_CONFIG['ATR_PERIOD'] <= 0:
        issues.append("ATR_PERIOD must be positive")
    if APP_CONFIG['ATR_MULTIPLIER'] <= 0:
        issues.append("ATR_MULTIPLIER must be positive")
    if APP_CONFIG['RMS_LENGTH'] <= 0:
        issues.append("RMS_LENGTH must be positive")
    if APP_CONFIG['PORT'] <= 0 or APP_CONFIG['PORT'] > 65535:
        issues.append("PORT must be between 1 and 65535")

    if issues:
        print(f"❌ Found {len(issues)} issues in app_config.py:")
        for issue in issues:
            print(f"  - {issue}")
        return {'valid': False, 'issues': issues}
    else:
        print("✅ app_config.py validation passed")
        return {'valid': True, 'issues': []}

def validate_broker_configs() -> Dict[str, Any]:
    """Validate all broker configuration files."""
    print("🔍 Validating broker configurations...")

    broker_configs = {
        'kite': 'config.kite_config',
        'dhan': 'config.dhan_config',
        'kotak_neo': 'config.kotak_neo_config'
    }

    all_issues = []
    valid_configs = {}

    for broker, module in broker_configs.items():
        try:
            print(f"  Checking {broker} configuration...")

            # Import the config module
            config_module = __import__(module, fromlist=[''])

            # Check if config is properly loaded
            if broker == 'kite':
                config = getattr(config_module, 'ZERODHA_CONFIG', None)
                trading_config = getattr(config_module, 'TRADING_CONFIG', None)
                risk_config = getattr(config_module, 'RISK_CONFIG', None)
            elif broker == 'dhan':
                config = getattr(config_module, 'DHAN_CONFIG', None)
                trading_config = getattr(config_module, 'DHAN_TRADING_CONFIG', None)
                risk_config = getattr(config_module, 'DHAN_RISK_CONFIG', None)
            elif broker == 'kotak_neo':
                config = getattr(config_module, 'KOTAK_NEO_CONFIG', None)
                trading_config = getattr(config_module, 'KOTAK_TRADING_CONFIG', None)

            # Validate config structure
            if not config:
                all_issues.append(f"{broker}: Configuration not loaded")
                continue

            if not trading_config:
                all_issues.append(f"{broker}: Trading configuration missing")
                continue

            # Check for placeholder values
            for key, value in config.items():
                if isinstance(value, str) and ('your_' in value or 'here' in value):
                    all_issues.append(f"{broker}: Contains placeholder value for {key}")

            # Validate trading config
            required_trading_keys = ['QUANTITY', 'ORDER_TYPE', 'EXCHANGE']
            for key in required_trading_keys:
                if key not in trading_config:
                    all_issues.append(f"{broker}: Missing trading config key '{key}'")

            # Validate risk config if exists
            if risk_config:
                required_risk_keys = ['MAX_TRADES_PER_DAY', 'MAX_LOSS_PER_DAY']
                for key in required_risk_keys:
                    if key not in risk_config:
                        all_issues.append(f"{broker}: Missing risk config key '{key}'")

            valid_configs[broker] = True
            print(f"  ✅ {broker} configuration valid")

        except Exception as e:
            all_issues.append(f"{broker}: Error loading configuration - {str(e)}")
            print(f"  ❌ {broker} configuration error: {e}")

    if all_issues:
        print(f"❌ Found {len(all_issues)} issues in broker configurations:")
        for issue in all_issues:
            print(f"  - {issue}")
        return {'valid': False, 'issues': all_issues, 'valid_configs': valid_configs}
    else:
        print("✅ All broker configurations valid")
        return {'valid': True, 'issues': [], 'valid_configs': valid_configs}

def test_environment_loading() -> Dict[str, Any]:
    """Test configuration loading in different environments."""
    print("🔍 Testing environment-based configuration loading...")

    issues = []

    # Test with minimal environment variables
    print("  Testing with minimal environment variables...")
    try:
        # Clear any existing environment variables that might interfere
        env_vars_to_clear = [
            'ZERODHA_API_KEY', 'ZERODHA_API_SECRET', 'ZERODHA_ACCESS_TOKEN',
            'DHAN_CLIENT_ID', 'DHAN_ACCESS_TOKEN',
            'KOTAK_API_KEY', 'KOTAK_API_SECRET', 'KOTAK_ACCESS_TOKEN',
            'KOTAK_CONSUMER_KEY', 'KOTAK_CONSUMER_SECRET'
        ]

        original_values = {}
        for var in env_vars_to_clear:
            if var in os.environ:
                original_values[var] = os.environ[var]
                del os.environ[var]

        # Try to import configurations - should show warnings but not fail
        try:
            from config import kite_config, dhan_config, kotak_neo_config
            print("    ✅ Configurations loaded with warnings (expected)")
        except Exception as e:
            issues.append(f"Configuration loading failed: {str(e)}")

        # Restore original values
        for var, value in original_values.items():
            os.environ[var] = value

    except Exception as e:
        issues.append(f"Environment testing failed: {str(e)}")

    # Test with proper environment variables (if available)
    print("  Testing with proper environment variables...")
    required_vars = {
        'ZERODHA_API_KEY': 'test_api_key',
        'ZERODHA_API_SECRET': 'test_api_secret',
        'ZERODHA_ACCESS_TOKEN': 'test_access_token',
        'DHAN_CLIENT_ID': 'test_client_id',
        'DHAN_ACCESS_TOKEN': 'test_dhan_token',
        'KOTAK_API_KEY': 'test_kotak_key',
        'KOTAK_API_SECRET': 'test_kotak_secret',
        'KOTAK_ACCESS_TOKEN': 'test_kotak_access',
        'KOTAK_CONSUMER_KEY': 'test_consumer_key',
        'KOTAK_CONSUMER_SECRET': 'test_consumer_secret'
    }

    # Set test environment variables
    for var, value in required_vars.items():
        os.environ[var] = value

    try:
        # Force reload of modules to pick up new environment variables
        import importlib
        import config.kite_config
        import config.dhan_config
        import config.kotak_neo_config

        importlib.reload(config.kite_config)
        importlib.reload(config.dhan_config)
        importlib.reload(config.kotak_neo_config)

        print("    ✅ Configurations reloaded with environment variables")

    except Exception as e:
        issues.append(f"Environment variable testing failed: {str(e)}")

    # Clean up test environment variables
    for var in required_vars:
        if var in os.environ:
            del os.environ[var]

    if issues:
        print(f"❌ Found {len(issues)} issues in environment testing:")
        for issue in issues:
            print(f"  - {issue}")
        return {'valid': False, 'issues': issues}
    else:
        print("✅ Environment testing passed")
        return {'valid': True, 'issues': []}

def check_config_consistency() -> Dict[str, Any]:
    """Check consistency between different configuration files."""
    print("🔍 Checking configuration consistency...")

    issues = []

    try:
        from config.app_config import APP_CONFIG, AVAILABLE_SYMBOLS
        from config.kite_config import TRADING_CONFIG as KITE_TRADING, RISK_CONFIG as KITE_RISK
        from config.dhan_config import DHAN_TRADING_CONFIG, DHAN_RISK_CONFIG
        from config.kotak_neo_config import KOTAK_TRADING_CONFIG

        # Check quantity consistency
        quantities = [
            KITE_TRADING.get('QUANTITY', 0),
            DHAN_TRADING_CONFIG.get('QUANTITY', 0),
            KOTAK_TRADING_CONFIG.get('QUANTITY', 0)
        ]

        if len(set(quantities)) > 1:
            issues.append(f"Inconsistent quantities across brokers: {quantities}")

        # Check order type consistency
        order_types = [
            KITE_TRADING.get('ORDER_TYPE', ''),
            DHAN_TRADING_CONFIG.get('ORDER_TYPE', ''),
            KOTAK_TRADING_CONFIG.get('ORDER_TYPE', '')
        ]

        if len(set(order_types)) > 1:
            issues.append(f"Inconsistent order types across brokers: {order_types}")

        # Check risk limits consistency
        max_trades = [
            KITE_RISK.get('MAX_TRADES_PER_DAY', 0),
            DHAN_RISK_CONFIG.get('MAX_TRADES_PER_DAY', 0)
        ]

        if len(set(max_trades)) > 1:
            issues.append(f"Inconsistent max trades per day: {max_trades}")

        # Check symbol configuration consistency
        for symbol, config in AVAILABLE_SYMBOLS.items():
            if 'strike_gap' in config:
                strike_gap = config['strike_gap']
                if strike_gap <= 0:
                    issues.append(f"Invalid strike_gap for {symbol}: {strike_gap}")

    except Exception as e:
        issues.append(f"Consistency check failed: {str(e)}")

    if issues:
        print(f"❌ Found {len(issues)} consistency issues:")
        for issue in issues:
            print(f"  - {issue}")
        return {'valid': False, 'issues': issues}
    else:
        print("✅ Configuration consistency check passed")
        return {'valid': True, 'issues': []}

def generate_config_report(results: Dict[str, Any]) -> None:
    """Generate a comprehensive configuration validation report."""
    print("\n" + "="*60)
    print("📊 CONFIGURATION VALIDATION REPORT")
    print("="*60)

    total_issues = 0
    for section, result in results.items():
        if section != 'summary':
            issues = result.get('issues', [])
            total_issues += len(issues)
            status = "✅ PASS" if result.get('valid', False) else "❌ FAIL"
            print(f"\n{section.upper()}: {status}")
            if issues:
                print(f"  Issues found: {len(issues)}")
                for issue in issues[:5]:  # Show first 5 issues
                    print(f"    - {issue}")
                if len(issues) > 5:
                    print(f"    ... and {len(issues) - 5} more issues")

    print(f"\n{'='*60}")
    print(f"📈 OVERALL STATUS: {'✅ ALL CONFIGURATIONS VALID' if total_issues == 0 else f'❌ {total_issues} ISSUES FOUND'}")
    print("="*60)

def main():
    """Main validation function."""
    print("🚀 Starting NiftyAutoTrader Configuration Validation")
    print("="*60)

    results = {}

    # Run all validation checks
    results['app_config'] = validate_app_config()
    results['broker_configs'] = validate_broker_configs()
    results['environment_loading'] = test_environment_loading()
    results['consistency'] = check_config_consistency()

    # Generate report
    generate_config_report(results)

    # Exit with appropriate code
    total_issues = sum(len(result.get('issues', [])) for result in results.values())
    if total_issues > 0:
        print(f"\n⚠️  Configuration validation completed with {total_issues} issues.")
        print("Please review and fix the issues before running the application.")
        sys.exit(1)
    else:
        print("\n🎉 Configuration validation completed successfully!")
        print("All configurations are valid and consistent.")
        sys.exit(0)

if __name__ == "__main__":
    main()
