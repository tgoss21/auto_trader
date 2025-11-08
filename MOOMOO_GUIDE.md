# Moomoo API Integration Guide

Complete step-by-step guide to integrating Moomoo's trading API (OpenD) for automated trading.

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Moomoo OpenD Installation](#moomoo-opend-installation)
4. [API Authentication Setup](#api-authentication-setup)
5. [Python SDK Installation](#python-sdk-installation)
6. [Basic API Usage](#basic-api-usage)
7. [Implementing Auto-Trading](#implementing-auto-trading)
8. [Integration with Webhook System](#integration-with-webhook-system)
9. [Testing with Paper Trading](#testing-with-paper-trading)
10. [Going Live](#going-live)
11. [Troubleshooting](#troubleshooting)

---

## Overview

Moomoo uses **OpenD** (Open Data) as their trading gateway. Think of it as a bridge between your Python code and Moomoo's trading platform.

**Architecture:**
```
TradingView Alert → Your Webhook Server → Moomoo OpenD → Moomoo Trading Platform → Market
```

**Key Components:**
1. **OpenD Gateway**: Desktop application that must run on your computer or server
2. **API Credentials**: Keys obtained from Moomoo to authenticate your application
3. **Python SDK**: Library to communicate with OpenD from Python code
4. **Trading Account**: Moomoo account (paper or live)

---

## Prerequisites

### Required Accounts and Software

- [ ] Moomoo trading account (sign up at https://www.moomoo.com/)
- [ ] Email verification and account approval completed
- [ ] Desktop computer (Windows, macOS, or Linux) to run OpenD
- [ ] Python 3.8+ installed
- [ ] Basic understanding of order types (market, limit, stop)

### Account Requirements

**For Paper Trading (Recommended to start):**
- No minimum balance required
- Virtual money for testing
- Full access to API features
- No risk to real capital

**For Live Trading:**
- Funded Moomoo account
- Completed account verification (KYC)
- Accepted trading agreements
- Understanding of trading risks

---

## Moomoo OpenD Installation

### Step 1: Download OpenD

1. **Visit Moomoo Developer Portal:**
   - Go to: https://www.moomoo.com/us/support/topic4_645
   - Or search "Moomoo OpenD download" on their website

2. **Download for your OS:**
   - **Windows**: `FutuOpenD_x.x.x_Win.zip`
   - **macOS**: `FutuOpenD_x.x.x_Mac.dmg`
   - **Linux**: `FutuOpenD_x.x.x_Ubuntu.tar.gz`

### Step 2: Install OpenD

**Windows:**
```powershell
# Extract the ZIP file
# Run FutuOpenD.exe
# Allow through Windows Firewall if prompted
```

**macOS:**
```bash
# Open the DMG file
# Drag FutuOpenD to Applications
# Open System Preferences → Security & Privacy
# Allow the application to run
```

**Linux:**
```bash
tar -xzf FutuOpenD_x.x.x_Ubuntu.tar.gz
cd FutuOpenD
chmod +x FutuOpenD.sh
./FutuOpenD.sh
```

### Step 3: Configure OpenD

1. **Launch OpenD application**

2. **Login Configuration:**
   - Open `FutuOpenD.xml` configuration file
   - Set login credentials:
   ```xml
   <Config>
     <login_account>your_moomoo_account</login_account>
     <login_pwd>your_password</login_pwd>
     <login_region>US</login_region>
   </Config>
   ```

3. **API Port Configuration:**
   - Default port: `11111`
   - Change if needed in `FutuOpenD.xml`:
   ```xml
   <api_ip>127.0.0.1</api_ip>
   <api_port>11111</api_port>
   ```

4. **Start OpenD:**
   - Run the application
   - Wait for "OpenD started successfully" message
   - Keep the application running (minimize, don't close)

**Important:** OpenD must be running continuously for API access. If OpenD closes, your trading bot cannot execute orders.

---

## API Authentication Setup

### Step 1: Generate API Keys

1. **Login to Moomoo Web:**
   - Go to https://www.moomoo.com/
   - Login to your account

2. **Navigate to API Settings:**
   - Click your profile → Settings
   - Go to "API Access" or "Developer Tools"
   - Click "Create New API Key"

3. **Generate Credentials:**
   - **App Key**: Public identifier for your application
   - **App Secret**: Private secret key (like a password)
   - **RSA Keys**: Public/private key pair for encryption

4. **Download and Save:**
   - Download the RSA private key file (`private_key.pem`)
   - Save the App Key and App Secret securely
   - **Never commit these to Git or share them**

### Step 2: Store Credentials Securely

Create a new file `moomoo_credentials.env`:

```bash
# Moomoo API Credentials
MOOMOO_APP_KEY=your_app_key_here
MOOMOO_APP_SECRET=your_app_secret_here
MOOMOO_RSA_KEY_PATH=/path/to/private_key.pem

# OpenD Configuration
OPEND_HOST=127.0.0.1
OPEND_PORT=11111

# Trading Configuration
MOOMOO_ACCOUNT_TYPE=PAPER  # or REAL for live trading
MOOMOO_ACCOUNT_ID=your_account_id
```

Add to `.gitignore`:
```
moomoo_credentials.env
private_key.pem
*.pem
```

---

## Python SDK Installation

### Step 1: Install Futu API (Moomoo's SDK)

The official SDK is called `futu-api` (Futu is Moomoo's parent company):

```bash
pip install futu-api
```

### Step 2: Verify Installation

```python
import futu as ft
print(ft.__version__)  # Should print version number like "6.5.3"
```

### Step 3: Test Connection to OpenD

```python
from futu import *

# Create quote context (for market data)
quote_ctx = OpenQuoteContext(host='127.0.0.1', port=11111)

# Test connection
ret, data = quote_ctx.get_stock_basicinfo(market=Market.US, stock_type=SecurityType.STOCK)

if ret == RET_OK:
    print("✓ Successfully connected to OpenD!")
    print(f"Retrieved {len(data)} stocks")
else:
    print(f"✗ Connection failed: {data}")

quote_ctx.close()
```

If this prints "Successfully connected", your OpenD setup is working!

---

## Basic API Usage

### Market Data Example

```python
from futu import *

# Initialize quote context
quote_ctx = OpenQuoteContext(host='127.0.0.1', port=11111)

# Get real-time quote for AAPL
ret, data = quote_ctx.get_market_snapshot(['US.AAPL'])

if ret == RET_OK:
    print(f"AAPL Price: ${data['last_price'][0]}")
else:
    print(f"Error: {data}")

quote_ctx.close()
```

### Account Information Example

```python
from futu import *

# Initialize trading context (requires authentication)
trd_ctx = OpenUSTradeContext(host='127.0.0.1', port=11111)

# Unlock trading (paper trading doesn't need this)
# For live trading:
# trd_ctx.unlock_trade(password='your_trading_password')

# Get account information
ret, data = trd_ctx.accinfo_query()

if ret == RET_OK:
    print("Account Info:")
    print(f"  Cash: ${data['cash'][0]}")
    print(f"  Buying Power: ${data['power'][0]}")
    print(f"  Total Assets: ${data['total_assets'][0]}")
else:
    print(f"Error: {data}")

trd_ctx.close()
```

### Place Order Example

```python
from futu import *

trd_ctx = OpenUSTradeContext(host='127.0.0.1', port=11111)

# Place a market buy order for AAPL
ret, data = trd_ctx.place_order(
    price=0.0,  # 0 for market order
    qty=10,     # 10 shares
    code='US.AAPL',
    trd_side=TrdSide.BUY,
    order_type=OrderType.MARKET,
    trd_env=TrdEnv.SIMULATE  # Use SIMULATE for paper trading, REAL for live
)

if ret == RET_OK:
    print(f"✓ Order placed successfully!")
    print(f"  Order ID: {data['order_id'][0]}")
else:
    print(f"✗ Order failed: {data}")

trd_ctx.close()
```

---

## Implementing Auto-Trading

Now let's integrate Moomoo trading with your webhook system.

### Step 1: Create Moomoo Trading Module

Create `moomoo_trader.py`:

```python
"""
Moomoo trading module for automated order execution.
"""

from futu import *
import os
from dotenv import load_dotenv

load_dotenv('moomoo_credentials.env')


class MoomooTrader:
    """Handle order execution via Moomoo API."""

    def __init__(self):
        self.host = os.getenv('OPEND_HOST', '127.0.0.1')
        self.port = int(os.getenv('OPEND_PORT', 11111))
        self.account_type = os.getenv('MOOMOO_ACCOUNT_TYPE', 'PAPER')

        # Determine trading environment
        self.trd_env = TrdEnv.SIMULATE if self.account_type == 'PAPER' else TrdEnv.REAL

        # Initialize trading context
        self.trd_ctx = OpenUSTradeContext(host=self.host, port=self.port)

    def place_market_order(self, symbol: str, action: str, quantity: int) -> dict:
        """
        Place a market order.

        Args:
            symbol: Stock symbol (e.g., "AAPL")
            action: "BUY" or "SELL"
            quantity: Number of shares

        Returns:
            Dictionary with order result
        """
        # Format symbol for Moomoo (add "US." prefix)
        if not symbol.startswith('US.'):
            symbol = f'US.{symbol}'

        # Determine trade side
        trd_side = TrdSide.BUY if action == "BUY" else TrdSide.SELL

        # Place order
        ret, data = self.trd_ctx.place_order(
            price=0.0,  # Market order
            qty=quantity,
            code=symbol,
            trd_side=trd_side,
            order_type=OrderType.MARKET,
            trd_env=self.trd_env
        )

        if ret == RET_OK:
            return {
                'success': True,
                'order_id': data['order_id'][0],
                'message': f'{action} {quantity} shares of {symbol}'
            }
        else:
            return {
                'success': False,
                'error': str(data),
                'message': f'Failed to {action} {symbol}'
            }

    def get_account_info(self) -> dict:
        """Get account balance and buying power."""
        ret, data = self.trd_ctx.accinfo_query(trd_env=self.trd_env)

        if ret == RET_OK:
            return {
                'success': True,
                'cash': float(data['cash'][0]),
                'buying_power': float(data['power'][0]),
                'total_assets': float(data['total_assets'][0])
            }
        else:
            return {
                'success': False,
                'error': str(data)
            }

    def get_positions(self) -> list:
        """Get current positions."""
        ret, data = self.trd_ctx.position_list_query(trd_env=self.trd_env)

        if ret == RET_OK:
            positions = []
            for _, row in data.iterrows():
                positions.append({
                    'symbol': row['code'],
                    'quantity': int(row['qty']),
                    'avg_price': float(row['cost_price']),
                    'current_price': float(row['cur_price']),
                    'pl_ratio': float(row['pl_ratio'])
                })
            return positions
        else:
            return []

    def close(self):
        """Close the trading context."""
        self.trd_ctx.close()
```

### Step 2: Update Configuration

Add to `config.py`:

```python
# Moomoo Trading Configuration
MOOMOO_ENABLED = os.getenv('MOOMOO_ENABLED', 'False').lower() == 'true'
MOOMOO_MODE = os.getenv('MOOMOO_MODE', 'PAPER')  # PAPER or LIVE
```

### Step 3: Integrate with Webhook

Modify `app.py` to include Moomoo trading:

```python
from moomoo_trader import MoomooTrader

# Initialize Moomoo trader (only if enabled)
moomoo_trader = MoomooTrader() if Config.MOOMOO_ENABLED else None

def process_webhook(mode: str) -> tuple:
    # ... existing code ...

    # After successful validation and before recording to Excel:
    if Config.MOOMOO_ENABLED and moomoo_trader:
        # Execute trade via Moomoo
        order_result = moomoo_trader.place_market_order(
            symbol=trade.symbol,
            action=trade.action,
            quantity=trade.quantity
        )

        if not order_result['success']:
            # Record Moomoo error to Excel
            excel_handler.record_error(
                # ... error details ...
                error_message=f"Moomoo order failed: {order_result['error']}"
            )
            return {
                "status": "error",
                "message": "Failed to execute order via Moomoo",
                "error": order_result['error']
            }, 500

        # Add order ID to response
        response_data["moomoo_order_id"] = order_result['order_id']

    # ... rest of existing code ...
```

---

## Testing with Paper Trading

### Step 1: Enable Paper Trading Mode

Update `.env`:
```bash
MOOMOO_ENABLED=true
MOOMOO_ACCOUNT_TYPE=PAPER
```

### Step 2: Test Order Execution

```python
from moomoo_trader import MoomooTrader

trader = MoomooTrader()

# Test BUY order
result = trader.place_market_order('AAPL', 'BUY', 10)
print(result)

# Check account
account = trader.get_account_info()
print(account)

# Check positions
positions = trader.get_positions()
print(positions)

trader.close()
```

### Step 3: Test Full Webhook Flow

```bash
curl -X POST http://localhost:8000/webhook/test \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "your-api-key",
    "symbol": "AAPL",
    "action": "BUY",
    "price": 150.00,
    "quantity": 10,
    "strategy": "Test"
  }'
```

Verify:
1. Check Excel file for recorded trade
2. Check Moomoo app for executed order
3. Compare prices and quantities

---

## Going Live

### Before Going Live - Checklist

- [ ] Tested extensively with paper trading (minimum 30 days)
- [ ] Verified all trades execute correctly
- [ ] Profit calculations are accurate
- [ ] Error handling works properly
- [ ] No missed or duplicate orders
- [ ] TradingView alerts trigger reliably
- [ ] OpenD stays connected 24/7
- [ ] Account has sufficient funds
- [ ] Risk management rules defined
- [ ] Stop-loss mechanisms in place

### Enable Live Trading

1. **Update configuration:**
```bash
MOOMOO_ACCOUNT_TYPE=REAL
MOOMOO_ENABLED=true
```

2. **Unlock trading in code:**
```python
# In moomoo_trader.py, add unlock before trading:
def __init__(self):
    # ... existing code ...
    if self.account_type == 'REAL':
        # Unlock trading for live account
        pwd = os.getenv('MOOMOO_TRADING_PASSWORD')
        self.trd_ctx.unlock_trade(password=pwd)
```

3. **Start with small positions:**
   - Begin with 1-10 shares per trade
   - Gradually increase as confidence builds
   - Monitor closely for first week

4. **Set up monitoring:**
   - Daily Excel file review
   - Real-time order confirmations
   - Account balance checks
   - Alert for any errors

---

## Troubleshooting

### OpenD Connection Issues

**Problem:** "Cannot connect to OpenD"

**Solutions:**
- Verify OpenD is running (check system tray/menu bar)
- Check port 11111 is not blocked by firewall
- Restart OpenD application
- Verify `host` and `port` in configuration

### Authentication Errors

**Problem:** "Invalid API key" or "Authentication failed"

**Solutions:**
- Verify App Key and App Secret are correct
- Check RSA key file path
- Ensure no extra spaces in credentials
- Regenerate API keys if needed

### Orders Not Executing

**Problem:** Orders appear in Excel but not in Moomoo

**Solutions:**
- Check `MOOMOO_ENABLED=true` in `.env`
- Verify paper/live mode matches your account
- Check account has sufficient buying power
- Review Moomoo app for rejected orders
- Check for market hours (US markets: 9:30 AM - 4:00 PM ET)

### Duplicate Orders

**Problem:** Same order executed multiple times

**Solutions:**
- Implement duplicate detection
- Add order ID tracking in Excel
- Check TradingView alert isn't triggering multiple times
- Add cooldown period between orders

---

## Important Notes

1. **OpenD Must Run Continuously:**
   - Use a dedicated computer or cloud server
   - Set up auto-restart if OpenD crashes
   - Monitor uptime

2. **Market Hours:**
   - US markets: 9:30 AM - 4:00 PM EST
   - Pre-market: 4:00 AM - 9:30 AM EST
   - After-hours: 4:00 PM - 8:00 PM EST
   - Configure trading hours in your strategy

3. **Order Types:**
   - **Market**: Executes immediately at current price (use for liquid stocks)
   - **Limit**: Executes only at specified price or better (use for precise entry/exit)
   - **Stop**: Triggers when price reaches threshold

4. **Risk Management:**
   - Always use stop-losses
   - Never risk more than 1-2% per trade
   - Diversify across symbols
   - Set maximum daily loss limits
   - Have kill switch to disable trading

---

## Additional Resources

- **Moomoo OpenD Documentation**: https://openapi.moomoo.com/
- **Futu API Python Docs**: https://futunnopen.github.io/py-futu-api/
- **Moomoo Support**: support@moomoo.com
- **Trading View Webhooks**: https://www.tradingview.com/support/solutions/43000529348/

---

## Next Steps

1. Install OpenD and test connection
2. Generate API credentials
3. Test with paper trading for 30 days
4. Analyze performance in Excel
5. Refine strategy based on results
6. Gradually transition to live trading with small positions
7. Scale up as confidence grows

---

**Remember:** Trading involves risk. Never trade with money you can't afford to lose. This guide is for educational purposes only.
