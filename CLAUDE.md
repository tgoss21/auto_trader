# TradingView Webhook Trade Recorder

## Project Overview

A minimalistic Python webhook server that receives automated trading alerts from TradingView and records them to an Excel spreadsheet. This system is designed for testing trading strategies before implementing live trading with Moomoo brokerage.

## Current Status: Phase 1 - Recording & Testing

The system currently operates in **recording mode** only. It captures trade signals and tracks profit/loss for analysis before real money trading.

---

## System Architecture

```
TradingView Custom Indicator
         ↓
   Alert Triggered
         ↓
   Webhook POST Request
         ↓
Flask Server (Production or Test Endpoint)
         ↓
   Validate API Key & Data
         ↓
   Calculate Profit/Loss (if SELL)
         ↓
Excel File (trades_log.xlsx)
   - Production Mode Sheet
   - Test Mode Sheet
```

---

## Key Features

### 1. Dual Mode Operation
- **Production Endpoint** (`/webhook/production`): Records to "Production Mode" sheet
- **Test Endpoint** (`/webhook/test`): Records to "Test Mode" sheet
- Both modes use the same validation and profit tracking logic

### 2. Profit/Loss Tracking
- Automatically calculates profit when a SELL signal is received
- Matches SELL orders with the most recent BUY order for the same symbol
- Tracks both dollar amount and percentage profit/loss
- Updates the corresponding BUY entry with exit information

### 3. Error Handling
- All errors are logged directly in the Excel sheet
- Error messages include timestamp and specific details
- Invalid requests are recorded with ERROR status

### 4. Security
- API key authentication required for all webhook requests
- Environment variable configuration for secrets
- No hardcoded credentials

---

## Excel File Structure

**File:** `trades_log.xlsx`

### Sheet 1: Production Mode

| Column | Description | Example |
|--------|-------------|---------|
| Timestamp | PST timezone | 2025-11-08 14:30:00 |
| Symbol | Stock/Crypto ticker | AAPL |
| Action | BUY or SELL | BUY |
| Price | Entry/Exit price | 150.25 |
| Quantity | Shares/Contracts | 10 |
| Strategy | Indicator name | RSI_MACD_Cross |
| Status | RECORDED or ERROR | RECORDED |
| Entry_Price | Price of BUY order | 150.25 |
| Exit_Price | Price of SELL order | 155.50 |
| Profit_Loss | $ amount | 52.50 |
| Profit_Loss_Pct | % return | 3.50% |
| Error_Message | Error details | (blank) |

### Sheet 2: Test Mode
Same structure as Production Mode sheet.

---

## Profit Calculation Logic

### For BUY Orders:
1. Record all data to Excel
2. Set `Entry_Price` = `Price`
3. Leave `Exit_Price`, `Profit_Loss`, and `Profit_Loss_Pct` blank
4. Status = RECORDED

### For SELL Orders:
1. Find the most recent BUY order for the same symbol with blank `Exit_Price`
2. Calculate:
   - `Profit_Loss` = (SELL Price - BUY Entry_Price) × Quantity
   - `Profit_Loss_Pct` = ((SELL Price - BUY Entry_Price) / BUY Entry_Price) × 100
3. Update the BUY row with:
   - `Exit_Price` = SELL Price
   - `Profit_Loss` = calculated profit
   - `Profit_Loss_Pct` = calculated percentage
4. Record the SELL order as a new row with:
   - `Entry_Price` = original BUY price (from matched order)
   - `Exit_Price` = SELL Price
   - `Profit_Loss` = calculated profit
   - `Profit_Loss_Pct` = calculated percentage

### Example:
```
Row 1 (BUY):
- Timestamp: 2025-11-08 10:00:00
- Symbol: AAPL
- Action: BUY
- Price: 150.00
- Quantity: 10
- Entry_Price: 150.00
- Exit_Price: (blank)
- Profit_Loss: (blank)

Row 2 (SELL):
After SELL at 155.00:

Row 1 Updated:
- Exit_Price: 155.00
- Profit_Loss: 50.00
- Profit_Loss_Pct: 3.33%

Row 2 (New):
- Timestamp: 2025-11-08 15:00:00
- Symbol: AAPL
- Action: SELL
- Price: 155.00
- Quantity: 10
- Entry_Price: 150.00
- Exit_Price: 155.00
- Profit_Loss: 50.00
- Profit_Loss_Pct: 3.33%
```

---

## API Endpoints

### POST /webhook/production
Records trade to "Production Mode" sheet.

**Request Body:**
```json
{
  "api_key": "your-secret-token",
  "symbol": "AAPL",
  "action": "BUY",
  "price": 150.25,
  "quantity": 10,
  "strategy": "RSI_MACD_Crossover"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Trade recorded to Production Mode",
  "trade": {
    "symbol": "AAPL",
    "action": "BUY",
    "price": 150.25,
    "quantity": 10,
    "timestamp": "2025-11-08 14:30:00"
  }
}
```

### POST /webhook/test
Records trade to "Test Mode" sheet.

Same request/response format as `/webhook/production`.

### GET /health
Health check endpoint (no authentication required).

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-08T14:30:00-08:00"
}
```

---

## Data Validation

All incoming webhook requests are validated for:

1. **Required Fields:**
   - api_key
   - symbol
   - action
   - price
   - quantity
   - strategy

2. **Field Constraints:**
   - `action` must be "BUY" or "SELL"
   - `price` must be positive number
   - `quantity` must be positive integer
   - `symbol` must be alphanumeric (3-10 characters)
   - `strategy` must be non-empty string

3. **Authentication:**
   - `api_key` must match configured secret token

---

## TradingView Alert Configuration

### Webhook URL Format:
```
https://your-app-name.onrender.com/webhook/production
```
or
```
https://your-app-name.onrender.com/webhook/test
```

### Alert Message Format:
```json
{
  "api_key": "{{your-secret-token}}",
  "symbol": "{{ticker}}",
  "action": "BUY",
  "price": "{{close}}",
  "quantity": 10,
  "strategy": "My_Strategy_Name"
}
```

**Note:** Replace `{{ticker}}` and `{{close}}` with TradingView's placeholder variables. Hardcode `action`, `quantity`, and `strategy` based on your specific alert.

---

## Environment Variables

Required configuration in `.env` file:

```bash
# Webhook Authentication
WEBHOOK_API_KEY=your-secret-token-here

# Timezone Configuration
TIMEZONE=America/Los_Angeles

# Excel File Path
EXCEL_FILE_PATH=trades_log.xlsx

# Server Configuration
PORT=8000
```

---

## Deployment

### Current Platform: Render

1. **Create new Web Service** on Render
2. **Connect GitHub repository**
3. **Configure environment variables** in Render dashboard
4. **Deploy** - Render will automatically install dependencies and start the server

### Alternative: Heroku

1. **Create new app** on Heroku
2. **Connect GitHub repository** or use Heroku CLI
3. **Set config vars** (environment variables)
4. **Deploy** via Git push or GitHub integration

---

## Future: Moomoo Live Trading Integration

### Phase 2: Live Trading (Future)

When ready to transition from recording to live trading:

1. **Install Moomoo OpenD** (their trading gateway)
2. **Obtain API credentials** from Moomoo
3. **Install Python SDK** (`moomoo-api` or `futu-api`)
4. **Create new module** `moomoo_trader.py` for order execution
5. **Add configuration flag** to switch between recording and live trading
6. **Implement order placement logic**:
   - Receive webhook → Validate → Place order via Moomoo API → Record to Excel

### Moomoo API Components:
- **OpenD Gateway:** Desktop application that must run continuously
- **API Credentials:** App Key, App Secret, RSA Keys
- **Python SDK:** For programmatic trading
- **Order Types:** Market, Limit, Stop orders
- **Account Types:** Paper trading (simulation) and Live trading

See `MOOMOO_GUIDE.md` for detailed setup instructions.

---

## Project Structure

```
auto_trader/
├── CLAUDE.md              # This file - comprehensive project documentation
├── README.md              # Setup and quick start guide
├── MOOMOO_GUIDE.md        # Moomoo API integration guide
├── app.py                 # Main Flask server with endpoints
├── config.py              # Configuration loader
├── models.py              # Pydantic data validation models
├── excel_handler.py       # Excel operations and profit calculation
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (DO NOT COMMIT)
├── .env.example           # Template for environment variables
├── .gitignore             # Git ignore rules
└── trades_log.xlsx        # Trade records (created automatically)
```

---

## Data Flow Diagram

```
1. TradingView Alert Triggers
   ↓
2. Webhook POST to /webhook/production or /webhook/test
   ↓
3. Flask receives request
   ↓
4. Validate API key (config.py)
   ↓
5. Validate request data (models.py)
   ↓
6. Determine sheet based on endpoint
   ↓
7. Process trade (excel_handler.py):
   - If BUY: Record entry
   - If SELL: Find matching BUY, calculate profit, update both
   ↓
8. Write to Excel file (trades_log.xlsx)
   ↓
9. Return success/error response
```

---

## Error Scenarios

### Recorded as ERROR in Excel:

1. **Invalid API Key:**
   - Error: "Invalid API key"
   - Status: ERROR

2. **Missing Required Fields:**
   - Error: "Missing required field: {field_name}"
   - Status: ERROR

3. **Invalid Data Format:**
   - Error: "Invalid {field}: {details}"
   - Status: ERROR

4. **No Matching BUY for SELL:**
   - Error: "No open position found for {symbol}"
   - Status: ERROR (SELL is still recorded with this error)

5. **Excel File Error:**
   - Error: "Failed to write to Excel: {details}"
   - Status: ERROR

---

## Testing Strategy

### Local Testing:
1. Run Flask app locally
2. Use Postman or curl to send test webhooks
3. Verify Excel file is created and populated correctly
4. Test both BUY and SELL scenarios
5. Test error scenarios (invalid data, missing fields)

### Cloud Testing:
1. Deploy to Render/Heroku
2. Get public HTTPS URL
3. Send test webhooks using Postman
4. Verify Excel file is updated on cloud
5. Download Excel file to verify data

### TradingView Testing:
1. Create test alert on a volatile symbol (e.g., SPY)
2. Use `/webhook/test` endpoint
3. Trigger alert manually or wait for condition
4. Verify alert appears in "Test Mode" sheet
5. Monitor for duplicates or missed alerts

---

## Monitoring & Maintenance

### Daily Tasks:
- Download Excel file from Render/Heroku
- Review recorded trades
- Check for ERROR status entries
- Verify profit calculations are correct

### Weekly Tasks:
- Backup Excel file locally
- Review strategy performance
- Adjust TradingView alerts if needed
- Check server logs for issues

### Before Live Trading:
- Test with paper trading account extensively
- Verify profit calculations are accurate
- Ensure no missed alerts or duplicates
- Review Moomoo API integration plan
- Set up risk management rules

---

## Known Limitations

1. **No duplicate detection:** Same alert can be recorded multiple times if triggered rapidly
2. **FIFO position tracking:** Matches SELL with the oldest open BUY, doesn't handle multiple positions intelligently
3. **No partial fills:** Assumes full quantity is executed
4. **Manual Excel download:** Must manually download file from cloud to view
5. **No real-time notifications:** Must check Excel file to see new trades
6. **Single symbol positions:** If you BUY AAPL twice before SELL, profit calculation uses the first BUY only

---

## Security Considerations

1. **Never commit `.env` file** - Contains your API key
2. **Use strong API key** - Generate random 32+ character string
3. **HTTPS only** - Render/Heroku provide this automatically
4. **Rotate API key** - Change periodically or if compromised
5. **Monitor for unauthorized access** - Check Excel for unexpected entries
6. **Protect Moomoo credentials** - Store separately from webhook API key

---

## Next Steps

1. ✅ Create project files
2. ⏳ Set up local development environment
3. ⏳ Test locally with Postman
4. ⏳ Deploy to Render
5. ⏳ Configure TradingView alerts
6. ⏳ Test with real alerts (Test Mode)
7. ⏳ Analyze recorded trades
8. ⏳ Prepare for Moomoo integration

---

## Support & Resources

- **Flask Documentation:** https://flask.palletsprojects.com/
- **TradingView Webhooks:** https://www.tradingview.com/support/solutions/43000529348/
- **Render Deployment:** https://render.com/docs
- **Moomoo OpenD:** See MOOMOO_GUIDE.md

---

**Last Updated:** 2025-11-08
**Current Phase:** 1 (Recording & Testing)
**Live Trading:** Not implemented
