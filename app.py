"""
TradingView Webhook Trade Recorder - Main Application

Flask server with two webhook endpoints:
- /webhook/production - Records to Production Mode sheet
- /webhook/test - Records to Test Mode sheet
"""

from flask import Flask, request, jsonify, send_file
from pydantic import ValidationError
from datetime import datetime
from typing import Any
import pytz

from config import Config
from models import TradeWebhook
from excel_handler import ExcelHandler


app = Flask(__name__)
excel_handler = ExcelHandler()


def validate_api_key(api_key: str) -> bool:
    """Validate the API key from webhook request."""
    return api_key == Config.WEBHOOK_API_KEY


def process_webhook(mode: str) -> tuple[dict[str, Any], int]:
    """
    Process incoming webhook request.

    Args:
        mode: "production" or "test" to determine which sheet to use

    Returns:
        Tuple of (response_dict, status_code)
    """
    # Determine sheet name based on mode
    sheet_name = Config.PRODUCTION_SHEET if mode == "production" else Config.TEST_SHEET

    # Initialize data to None for exception handler
    data: dict[str, Any] | None = None

    try:
        # Parse JSON data
        data = request.get_json()

        if not data:
            return {
                "status": "error",
                "message": "No JSON data received",
                "error": "Request body must contain valid JSON"
            }, 400

        # Validate request data
        try:
            trade = TradeWebhook(**data)
        except ValidationError as e:
            # Record validation error to Excel
            error_msg = str(e.errors()[0]['msg']) if e.errors() else str(e)

            # Extract whatever data we can for error logging
            symbol = data.get('symbol', 'UNKNOWN')
            action = data.get('action', 'UNKNOWN')
            price = data.get('price', 0.0)
            quantity = data.get('quantity', 0)
            strategy = data.get('strategy', 'UNKNOWN')

            excel_handler.record_error(
                symbol=symbol,
                action=action,
                price=price,
                quantity=quantity,
                strategy=strategy,
                error_message=f"Validation error: {error_msg}",
                sheet_name=sheet_name
            )

            return {
                "status": "error",
                "message": "Invalid request data",
                "error": error_msg
            }, 400

        # Validate API key
        if not validate_api_key(trade.api_key):
            excel_handler.record_error(
                symbol=trade.symbol,
                action=trade.action,
                price=trade.price,
                quantity=trade.quantity,
                strategy=trade.strategy,
                error_message="Invalid API key",
                sheet_name=sheet_name
            )

            return {
                "status": "error",
                "message": "Unauthorized",
                "error": "Invalid API key"
            }, 401

        # Record the trade
        trade_record = excel_handler.record_trade(
            symbol=trade.symbol,
            action=trade.action,
            price=trade.price,
            quantity=trade.quantity,
            strategy=trade.strategy,
            sheet_name=sheet_name
        )

        # Prepare response
        response_data: dict[str, Any] = {
            "status": "success",
            "message": f"Trade recorded to {mode.capitalize()} Mode",
            "trade": {
                "symbol": trade_record.symbol,
                "action": trade_record.action,
                "price": trade_record.price,
                "quantity": trade_record.quantity,
                "timestamp": trade_record.timestamp,
                "strategy": trade_record.strategy
            }
        }

        # Add profit information if available
        if trade_record.profit_loss is not None:
            response_data["trade"]["profit_loss"] = trade_record.profit_loss
            response_data["trade"]["profit_loss_pct"] = trade_record.profit_loss_pct

        # Add warning if SELL didn't find matching BUY
        if trade_record.status == "ERROR":
            response_data["warning"] = trade_record.error_message

        return response_data, 200

    except Exception as e:
        # Log unexpected errors to Excel
        try:
            symbol = data.get('symbol', 'UNKNOWN') if data else 'UNKNOWN'
            action = data.get('action', 'UNKNOWN') if data else 'UNKNOWN'
            price = data.get('price', 0.0) if data else 0.0
            quantity = data.get('quantity', 0) if data else 0
            strategy = data.get('strategy', 'UNKNOWN') if data else 'UNKNOWN'

            excel_handler.record_error(
                symbol=symbol,
                action=action,
                price=price,
                quantity=quantity,
                strategy=strategy,
                error_message=f"Server error: {str(e)}",
                sheet_name=sheet_name
            )
        except:
            pass  # If we can't even log the error, just return 500

        return {
            "status": "error",
            "message": "Internal server error",
            "error": str(e)
        }, 500


@app.route('/webhook/production', methods=['POST'])
def webhook_production():
    """
    Production webhook endpoint.
    Records trades to the 'Production Mode' sheet.
    """
    response_data, status_code = process_webhook("production")
    return jsonify(response_data), status_code


@app.route('/webhook/test', methods=['POST'])
def webhook_test():
    """
    Test webhook endpoint.
    Records trades to the 'Test Mode' sheet.
    """
    response_data, status_code = process_webhook("test")
    return jsonify(response_data), status_code


@app.route('/health', methods=['GET'])
def health():
    """
    Health check endpoint.
    Returns server status and basic statistics.
    """
    try:
        # Get summary for both sheets
        prod_summary = excel_handler.get_sheet_summary(Config.PRODUCTION_SHEET)
        test_summary = excel_handler.get_sheet_summary(Config.TEST_SHEET)

        timezone = pytz.timezone(Config.TIMEZONE)
        current_time = datetime.now(timezone).strftime('%Y-%m-%d %H:%M:%S %Z')

        return jsonify({
            "status": "healthy",
            "timestamp": current_time,
            "production_mode": prod_summary,
            "test_mode": test_summary,
            "excel_file": Config.EXCEL_FILE_PATH
        }), 200

    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500


@app.route('/', methods=['GET'])
def index():
    """
    Root endpoint with basic information.
    """
    return jsonify({
        "service": "TradingView Webhook Trade Recorder",
        "version": "1.0.0",
        "endpoints": {
            "production": "/webhook/production",
            "test": "/webhook/test",
            "health": "/health",
            "download": "/download"
        },
        "status": "running"
    }), 200


@app.route('/download', methods=['GET'])
def download():
    """
    Download the Excel file.
    Requires API key authentication via query parameter.

    Usage: /download?api_key=your-api-key-here
    """
    try:
        # Get API key from query parameter
        api_key = request.args.get('api_key')

        # Validate API key
        if not api_key or not validate_api_key(api_key):
            return jsonify({
                "status": "error",
                "message": "Unauthorized",
                "error": "Invalid or missing API key"
            }), 401

        # Send the Excel file
        return send_file(
            Config.EXCEL_FILE_PATH,
            as_attachment=True,
            download_name='trades_log.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except FileNotFoundError:
        return jsonify({
            "status": "error",
            "message": "Excel file not found",
            "error": "No trades have been recorded yet"
        }), 404

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "Failed to download file",
            "error": str(e)
        }), 500


if __name__ == '__main__':
    print("\n" + "="*60)
    print("TradingView Webhook Trade Recorder")
    print("="*60)
    print(f"Excel file: {Config.EXCEL_FILE_PATH}")
    print(f"Timezone: {Config.TIMEZONE}")
    print(f"\nEndpoints:")
    print(f"  Production: http://{Config.HOST}:{Config.PORT}/webhook/production")
    print(f"  Test:       http://{Config.HOST}:{Config.PORT}/webhook/test")
    print(f"  Health:     http://{Config.HOST}:{Config.PORT}/health")
    print("\n" + "="*60 + "\n")

    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG
    )
