# TradingView Webhook Trade Recorder

A minimalistic Python webhook server that receives automated trading alerts from TradingView and records them to an Excel spreadsheet for testing before live trading with Moomoo brokerage.

## Features

- **Dual Mode Operation**: Separate endpoints for production and test trading
- **Profit/Loss Tracking**: Automatically calculates profit when SELL signals match BUY orders
- **Error Logging**: All errors recorded in Excel with detailed messages
- **API Key Security**: Webhook authentication via secret token
- **Excel Output**: All trades stored in `trades_log.xlsx` with two sheets
- **Cloud Deployment Ready**: Designed for Render, Heroku, or similar platforms

## Quick Start

### 1. Local Setup

```bash
# Clone or create the project directory
cd auto_trader

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env

# Generate a secure API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Edit .env and add your generated API key
nano .env  # or use your preferred editor
```

### 2. Configure Environment Variables

Edit `.env` file:

```bash
WEBHOOK_API_KEY=your-generated-api-key-here
TIMEZONE=America/Los_Angeles
EXCEL_FILE_PATH=trades_log.xlsx
PORT=8000
HOST=0.0.0.0
DEBUG=False
```

### 3. Run Locally

```bash
python app.py
```

The server will start at `http://localhost:8000`

### 4. Test with curl

**Test Endpoint (BUY order):**
```bash
curl -X POST http://localhost:8000/webhook/test \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "your-api-key-here",
    "symbol": "AAPL",
    "action": "BUY",
    "price": 150.25,
    "quantity": 10,
    "strategy": "RSI_MACD_Crossover"
  }'
```

**Test Endpoint (SELL order):**
```bash
curl -X POST http://localhost:8000/webhook/test \
  -H "Content-Type: application/json" \
  -d '{
    "api_key": "your-api-key-here",
    "symbol": "AAPL",
    "action": "SELL",
    "price": 155.50,
    "quantity": 10,
    "strategy": "RSI_MACD_Crossover"
  }'
```

**Health Check:**
```bash
curl http://localhost:8000/health
```

## Deployment to Render

### Step 1: Prepare Repository

1. Initialize git repository (if not already):
```bash
git init
git add .
git commit -m "Initial commit"
```

2. Push to GitHub:
```bash
# Create a new repository on GitHub first, then:
git remote add origin https://github.com/yourusername/auto_trader.git
git branch -M main
git push -u origin main
```

### Step 2: Create Web Service on Render

1. Go to https://render.com and sign up/login
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Configure the service:
   - **Name**: `tradingview-webhook-recorder` (or your choice)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance Type**: `Free` (for testing)

### Step 3: Add Environment Variables

In Render dashboard, go to **Environment** and add:

- `WEBHOOK_API_KEY`: Your generated secret key
- `TIMEZONE`: `America/Los_Angeles`
- `EXCEL_FILE_PATH`: `trades_log.xlsx`
- `DEBUG`: `False`

### Step 4: Deploy

1. Click **"Create Web Service"**
2. Wait for deployment to complete
3. Note your public URL: `https://your-app-name.onrender.com`

### Step 5: Download Excel File

Render doesn't provide direct file access, so you'll need to:

**Option A: Add a download endpoint (recommended)**

Add this to `app.py`:

```python
from flask import send_file

@app.route('/download', methods=['GET'])
def download():
    """Download the Excel file."""
    api_key = request.args.get('api_key')
    if api_key != Config.WEBHOOK_API_KEY:
        return jsonify({"error": "Unauthorized"}), 401
    return send_file(Config.EXCEL_FILE_PATH, as_attachment=True)
```

Then download via:
```bash
curl -o trades_log.xlsx "https://your-app-name.onrender.com/download?api_key=your-api-key"
```

**Option B: Use Render Shell**

Access Render's web shell and use `cat` or download via SSH.

## TradingView Configuration

### Create Alert

1. Open TradingView chart
2. Create alert based on your custom indicator
3. Configure alert:
   - **Condition**: Your indicator condition
   - **Alert actions**: Check "Webhook URL"
   - **Webhook URL**:
     - For testing: `https://your-app.onrender.com/webhook/test`
     - For production: `https://your-app.onrender.com/webhook/production`

### Alert Message Format

For **BUY** alerts:
```json
{
  "api_key": "your-api-key-here",
  "symbol": "{{ticker}}",
  "action": "BUY",
  "price": "{{close}}",
  "quantity": 10,
  "strategy": "Your_Strategy_Name"
}
```

For **SELL** alerts:
```json
{
  "api_key": "your-api-key-here",
  "symbol": "{{ticker}}",
  "action": "SELL",
  "price": "{{close}}",
  "quantity": 10,
  "strategy": "Your_Strategy_Name"
}
```

**TradingView Variables:**
- `{{ticker}}`: Stock/crypto symbol (e.g., AAPL, BTCUSD)
- `{{close}}`: Current close price
- `{{open}}`, `{{high}}`, `{{low}}`: Other price data
- `{{volume}}`: Current volume

## Excel File Structure

The `trades_log.xlsx` file contains two sheets:

### Production Mode Sheet
| Timestamp | Symbol | Action | Price | Quantity | Strategy | Status | Entry_Price | Exit_Price | Profit_Loss | Profit_Loss_Pct | Error_Message |
|-----------|--------|--------|-------|----------|----------|--------|-------------|------------|-------------|-----------------|---------------|
| 2025-11-08 10:00:00 | AAPL | BUY | 150.00 | 10 | RSI_MACD | RECORDED | 150.00 | 155.00 | 50.00 | 3.33% | |

### Test Mode Sheet
Same structure as Production Mode.

## API Endpoints

### POST /webhook/production
Records trade to Production Mode sheet.

### POST /webhook/test
Records trade to Test Mode sheet.

### GET /health
Returns server health and trade statistics.

### GET /
Returns basic service information.

## Profit Calculation

The system automatically calculates profit/loss for closed positions:

1. **BUY Order**: Records entry price, leaves profit fields empty
2. **SELL Order**:
   - Finds matching BUY order (same symbol, no exit price)
   - Calculates: `Profit = (Sell Price - Buy Price) × Quantity`
   - Updates both BUY and SELL rows with profit information

**Example:**
- BUY AAPL at $150.00 (10 shares) → Entry recorded
- SELL AAPL at $155.00 (10 shares) → Profit: $50.00 (3.33%)

## Security Best Practices

1. **Never commit .env file**: Contains your API key
2. **Use strong API key**: 32+ character random string
3. **Rotate keys regularly**: Change API key periodically
4. **Monitor Excel file**: Check for unauthorized trades
5. **Use HTTPS only**: Render provides this automatically

## Troubleshooting

### "Invalid API key" error
- Verify API key matches in `.env` and TradingView alert
- Check for extra spaces or newlines in API key
- Regenerate API key if needed

### Trades not recording
- Check `/health` endpoint for server status
- Verify TradingView alert is triggering (check alert log)
- Test locally with curl to isolate issue
- Check Render logs for errors

### "No open position found" error
- This appears when SELL is received without a matching BUY
- Check that BUY order was recorded successfully
- Verify symbol names match exactly (case-sensitive)
- Review Excel file for the BUY entry

### Excel file not updating
- Check Render logs for file write errors
- Verify file permissions
- Try downloading the file to confirm it exists

## Project Structure

```
auto_trader/
├── CLAUDE.md              # Comprehensive project documentation
├── README.md              # This file
├── MOOMOO_GUIDE.md        # Moomoo API integration guide
├── app.py                 # Main Flask server
├── config.py              # Configuration loader
├── models.py              # Data validation models
├── excel_handler.py       # Excel operations
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (DO NOT COMMIT)
├── .env.example           # Template for .env
├── .gitignore             # Git ignore rules
└── trades_log.xlsx        # Trade records (auto-created)
```

## Next Steps

1. Test locally with curl commands
2. Deploy to Render
3. Configure TradingView alerts (use Test endpoint first)
4. Monitor Test Mode sheet for accuracy
5. Switch to Production endpoint when confident
6. Review MOOMOO_GUIDE.md for live trading integration

## Support

- **Flask Documentation**: https://flask.palletsprojects.com/
- **TradingView Webhooks**: https://www.tradingview.com/support/solutions/43000529348/
- **Render Documentation**: https://render.com/docs
- **Pydantic Documentation**: https://docs.pydantic.dev/

## License

MIT License - Feel free to modify and use for your own trading.

## Disclaimer

This software is for educational and testing purposes only. Trading involves risk. Always test thoroughly before using real money. The authors are not responsible for any financial losses incurred through use of this software.
