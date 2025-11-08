"""
Data models for webhook request validation.
Uses Pydantic for automatic validation and type checking.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Literal
from datetime import datetime


class TradeWebhook(BaseModel):
    """
    Model for incoming webhook trade data from TradingView.

    Validates all required fields and ensures data integrity.
    """

    api_key: str = Field(..., description="API key for authentication")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock/Crypto ticker symbol")
    action: Literal["BUY", "SELL"] = Field(..., description="Trade action: BUY or SELL")
    price: float = Field(..., gt=0, description="Trade price (must be positive)")
    quantity: int = Field(..., gt=0, description="Number of shares/contracts (must be positive)")
    strategy: str = Field(..., min_length=1, description="Strategy or indicator name")

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        """Ensure symbol is alphanumeric and uppercase."""
        v = v.strip().upper()
        if not v.replace('.', '').replace('-', '').isalnum():
            raise ValueError('Symbol must be alphanumeric (dots and hyphens allowed)')
        return v

    @field_validator('strategy')
    @classmethod
    def validate_strategy(cls, v: str) -> str:
        """Ensure strategy name is not empty after stripping."""
        v = v.strip()
        if not v:
            raise ValueError('Strategy name cannot be empty')
        return v

    @field_validator('price')
    @classmethod
    def validate_price(cls, v: float) -> float:
        """Ensure price has reasonable precision (2 decimal places)."""
        return round(v, 2)

    class Config:
        """Pydantic configuration."""
        str_strip_whitespace = True


class TradeRecord(BaseModel):
    """
    Model for a trade record that will be written to Excel.

    Includes calculated fields for profit/loss tracking.
    """

    timestamp: str = Field(..., description="Trade timestamp in PST")
    symbol: str = Field(..., description="Stock/Crypto ticker symbol")
    action: Literal["BUY", "SELL"] = Field(..., description="Trade action")
    price: float = Field(..., description="Trade price")
    quantity: int = Field(..., description="Number of shares/contracts")
    strategy: str = Field(..., description="Strategy or indicator name")
    status: Literal["RECORDED", "ERROR"] = Field(default="RECORDED", description="Record status")
    position_cost: float = Field(..., description="Total cost of position (price × quantity)")
    entry_price: float | None = Field(default=None, description="Entry price (for calculating profit)")
    exit_price: float | None = Field(default=None, description="Exit price (for calculating profit)")
    exit_total: float | None = Field(default=None, description="Total value received on exit (exit_price × quantity)")
    profit_loss: float | None = Field(default=None, description="Profit/Loss in dollars")
    profit_loss_pct: float | None = Field(default=None, description="Profit/Loss percentage")
    error_message: str | None = Field(default=None, description="Error message if status is ERROR")

    def to_dict(self) -> dict:
        """Convert to dictionary for Excel export."""
        return {
            'Timestamp': self.timestamp,
            'Symbol': self.symbol,
            'Action': self.action,
            'Price': self.price,
            'Quantity': self.quantity,
            'Position_Cost': self.position_cost,
            'Strategy': self.strategy,
            'Status': self.status,
            'Entry_Price': self.entry_price if self.entry_price is not None else '',
            'Exit_Price': self.exit_price if self.exit_price is not None else '',
            'Exit_Total': self.exit_total if self.exit_total is not None else '',
            'Profit_Loss': self.profit_loss if self.profit_loss is not None else '',
            'Profit_Loss_Pct': f"{self.profit_loss_pct:.2f}%" if self.profit_loss_pct is not None else '',
            'Error_Message': self.error_message if self.error_message else ''
        }


class WebhookResponse(BaseModel):
    """Model for webhook response."""

    status: Literal["success", "error"] = Field(..., description="Response status")
    message: str = Field(..., description="Response message")
    trade: dict | None = Field(default=None, description="Trade details if successful")
    error: str | None = Field(default=None, description="Error details if failed")
