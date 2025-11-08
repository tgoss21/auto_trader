"""
Excel file operations for trade recording and profit/loss tracking.
Handles both Production Mode and Test Mode sheets.
"""

import pandas as pd
from datetime import datetime
import pytz
import os
from pathlib import Path
from typing import Optional, Tuple
from models import TradeRecord
from config import Config
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelHandler:
    """Handles all Excel file operations for trade recording."""

    def __init__(self, file_path: str = None):
        """
        Initialize Excel handler.

        Args:
            file_path: Path to Excel file. If None, uses Config.EXCEL_FILE_PATH
        """
        self.file_path = file_path or Config.EXCEL_FILE_PATH
        self.timezone = pytz.timezone(Config.TIMEZONE)
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create Excel file with both sheets if it doesn't exist."""
        if not os.path.exists(self.file_path):
            print(f"Creating new Excel file: {self.file_path}")

            # Define columns for trade records
            columns = [
                'Timestamp', 'Symbol', 'Action', 'Price', 'Quantity', 'Position_Cost',
                'Strategy', 'Status', 'Entry_Price', 'Exit_Price', 'Exit_Total',
                'Profit_Loss', 'Profit_Loss_Pct', 'Error_Message'
            ]

            # Create empty DataFrames with defined columns
            df_empty = pd.DataFrame(columns=columns)

            # Write both sheets to Excel
            with pd.ExcelWriter(self.file_path, engine='openpyxl') as writer:
                df_empty.to_excel(writer, sheet_name=Config.PRODUCTION_SHEET, index=False)
                df_empty.to_excel(writer, sheet_name=Config.TEST_SHEET, index=False)

            print(f"✓ Created Excel file with '{Config.PRODUCTION_SHEET}' and '{Config.TEST_SHEET}' sheets")

    def _get_current_timestamp(self) -> str:
        """Get current timestamp in PST timezone."""
        return datetime.now(self.timezone).strftime('%Y-%m-%d %H:%M:%S')

    def _read_sheet(self, sheet_name: str) -> pd.DataFrame:
        """
        Read a specific sheet from Excel file, skipping the summary section.

        Args:
            sheet_name: Name of sheet to read

        Returns:
            DataFrame with trade data only (summary rows excluded)
        """
        try:
            # Read the entire sheet first
            df_full = pd.read_excel(self.file_path, sheet_name=sheet_name)

            # Find where the trade data starts by looking for the 'Timestamp' column
            # The summary section has 'Metric' and 'Value' columns
            if 'Metric' in df_full.columns or 'Value' in df_full.columns:
                # Find the row where trade data starts (has 'Timestamp' column)
                # Skip the summary and read trade data
                df = pd.read_excel(self.file_path, sheet_name=sheet_name, header=None)

                # Find the row with 'Timestamp' header (trade data starts here)
                timestamp_row = None
                for idx, row in df.iterrows():
                    if 'Timestamp' in row.values:
                        timestamp_row = idx
                        break

                if timestamp_row is not None:
                    # Read from the trade data section
                    df = pd.read_excel(self.file_path, sheet_name=sheet_name, header=timestamp_row)
                else:
                    # No trade data found, return empty DataFrame
                    df = pd.DataFrame()
            else:
                df = df_full

            # Ensure all required columns exist
            required_columns = [
                'Timestamp', 'Symbol', 'Action', 'Price', 'Quantity', 'Position_Cost',
                'Strategy', 'Status', 'Entry_Price', 'Exit_Price', 'Exit_Total',
                'Profit_Loss', 'Profit_Loss_Pct', 'Error_Message'
            ]
            for col in required_columns:
                if col not in df.columns:
                    df[col] = None

            return df
        except Exception as e:
            print(f"Error reading sheet '{sheet_name}': {e}")
            return pd.DataFrame()

    def _write_sheet(self, df: pd.DataFrame, sheet_name: str):
        """
        Write DataFrame to a specific sheet with summary section, preserving other sheets.

        Args:
            df: DataFrame to write (trade data)
            sheet_name: Name of sheet to write to
        """
        try:
            # Create summary DataFrame
            summary_df = self._create_summary_df(df)

            # Read existing file to preserve other sheets
            with pd.ExcelFile(self.file_path) as xls:
                other_sheets = {s: pd.read_excel(xls, s) for s in xls.sheet_names if s != sheet_name}

            # Write all sheets back
            with pd.ExcelWriter(self.file_path, engine='openpyxl') as writer:
                # Write other sheets first
                for name, data in other_sheets.items():
                    data.to_excel(writer, sheet_name=name, index=False)

                # Write summary to the current sheet (starting at row 0)
                summary_df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=0)

                # Write trade data below summary (with a blank row separator)
                start_row = len(summary_df) + 2  # +2 for header and blank row
                df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=start_row)

            # Apply styling after writing
            self._apply_styling(sheet_name, len(summary_df), len(df))

        except Exception as e:
            raise Exception(f"Failed to write to Excel: {e}")

    def _apply_styling(self, sheet_name: str, summary_rows: int, data_rows: int):
        """
        Apply styling and conditional formatting to the Excel sheet.

        Args:
            sheet_name: Name of sheet to style
            summary_rows: Number of rows in summary section
            data_rows: Number of data rows
        """
        try:
            wb = load_workbook(self.file_path)
            ws = wb[sheet_name]

            # Define colors
            green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            light_blue_fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
            dark_blue_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

            white_font = Font(bold=True, color="FFFFFF", size=12)
            bold_font = Font(bold=True, size=11)
            header_font = Font(bold=True, size=14, color="1F4E78")

            center_align = Alignment(horizontal="center", vertical="center")
            left_align = Alignment(horizontal="left", vertical="center")

            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            # 1. Style Summary Section Header
            ws['A1'].font = header_font
            ws['A1'].fill = light_blue_fill
            ws['A1'].alignment = center_align

            # Style summary rows
            for row in range(2, summary_rows + 1):
                ws[f'A{row}'].font = bold_font
                ws[f'A{row}'].alignment = left_align
                ws[f'B{row}'].alignment = left_align

                # Highlight key metrics
                if 'Profit/Loss' in str(ws[f'A{row}'].value):
                    ws[f'A{row}'].fill = yellow_fill
                    ws[f'B{row}'].fill = yellow_fill
                    ws[f'B{row}'].font = bold_font

            # 2. Style Trade Data Headers
            header_row = summary_rows + 2
            for col_num, cell in enumerate(ws[header_row], 1):
                cell.fill = dark_blue_fill
                cell.font = white_font
                cell.alignment = center_align
                cell.border = thin_border

            # 3. Find column indices
            col_indices = {}
            for col_num, cell in enumerate(ws[header_row], 1):
                col_indices[cell.value] = col_num

            # 4. Apply conditional formatting to data rows
            data_start_row = header_row + 1
            data_end_row = header_row + data_rows

            for row_num in range(data_start_row, data_end_row + 1):
                # Apply borders to all cells
                for col_num in range(1, len(col_indices) + 1):
                    cell = ws.cell(row=row_num, column=col_num)
                    cell.border = thin_border
                    cell.alignment = center_align

                # Color Profit_Loss column
                if 'Profit_Loss' in col_indices:
                    col = col_indices['Profit_Loss']
                    cell = ws.cell(row=row_num, column=col)
                    if cell.value and cell.value != '':
                        try:
                            value = float(cell.value)
                            if value > 0:
                                cell.fill = green_fill
                                cell.font = Font(bold=True, color="006100")
                            elif value < 0:
                                cell.fill = red_fill
                                cell.font = Font(bold=True, color="9C0006")
                        except (ValueError, TypeError):
                            pass

                # Color Profit_Loss_Pct column
                if 'Profit_Loss_Pct' in col_indices:
                    col = col_indices['Profit_Loss_Pct']
                    cell = ws.cell(row=row_num, column=col)
                    if cell.value and cell.value != '' and '%' in str(cell.value):
                        try:
                            pct_str = str(cell.value).replace('%', '')
                            value = float(pct_str)
                            if value > 0:
                                cell.fill = green_fill
                                cell.font = Font(bold=True, color="006100")
                            elif value < 0:
                                cell.fill = red_fill
                                cell.font = Font(bold=True, color="9C0006")
                        except (ValueError, TypeError):
                            pass

                # Color Status column
                if 'Status' in col_indices:
                    col = col_indices['Status']
                    cell = ws.cell(row=row_num, column=col)
                    if cell.value == 'RECORDED':
                        cell.fill = green_fill
                        cell.font = Font(bold=True, color="006100")
                    elif cell.value == 'ERROR':
                        cell.fill = red_fill
                        cell.font = Font(bold=True, color="9C0006")

                # Highlight Action column
                if 'Action' in col_indices:
                    col = col_indices['Action']
                    cell = ws.cell(row=row_num, column=col)
                    if cell.value == 'BUY':
                        cell.font = Font(bold=True, color="0070C0")
                    elif cell.value == 'SELL':
                        cell.font = Font(bold=True, color="C00000")

            # 5. Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                for cell in column:
                    try:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 20)
                ws.column_dimensions[column_letter].width = adjusted_width

            # Save the workbook
            wb.save(self.file_path)

        except Exception as e:
            print(f"Warning: Failed to apply styling: {e}")
            # Don't raise exception, styling is optional

    def _find_open_position(self, df: pd.DataFrame, symbol: str) -> Optional[int]:
        """
        Find the most recent open BUY position for a symbol.

        An open position is a BUY order where Exit_Price is empty/null.

        Args:
            df: DataFrame to search
            symbol: Symbol to find

        Returns:
            Index of the open position, or None if not found
        """
        # Filter for BUY orders with matching symbol and no exit price
        mask = (
            (df['Symbol'] == symbol) &
            (df['Action'] == 'BUY') &
            (df['Exit_Price'].isna() | (df['Exit_Price'] == ''))
        )

        open_positions = df[mask]

        if open_positions.empty:
            return None

        # Return the most recent (last) open position
        return open_positions.index[-1]

    def _calculate_profit(self, entry_price: float, exit_price: float, quantity: int) -> Tuple[float, float]:
        """
        Calculate profit/loss in dollars and percentage.

        Args:
            entry_price: Price when BUY was executed
            exit_price: Price when SELL was executed
            quantity: Number of shares/contracts

        Returns:
            Tuple of (profit_loss_dollars, profit_loss_percentage)
        """
        profit_loss = (exit_price - entry_price) * quantity
        profit_loss_pct = ((exit_price - entry_price) / entry_price) * 100

        return round(profit_loss, 2), round(profit_loss_pct, 2)

    def record_trade(
        self,
        symbol: str,
        action: str,
        price: float,
        quantity: int,
        strategy: str,
        sheet_name: str
    ) -> TradeRecord:
        """
        Record a trade to the specified sheet.

        For BUY orders: Records the entry
        For SELL orders: Finds matching BUY, calculates profit, updates both

        Args:
            symbol: Stock/Crypto ticker
            action: "BUY" or "SELL"
            price: Trade price
            quantity: Number of shares/contracts
            strategy: Strategy or indicator name
            sheet_name: Sheet to record to (Production Mode or Test Mode)

        Returns:
            TradeRecord object with the recorded data
        """
        timestamp = self._get_current_timestamp()

        # Read current sheet data
        df = self._read_sheet(sheet_name)

        # Calculate position cost
        position_cost = round(price * quantity, 2)

        # Create trade record
        trade_record = TradeRecord(
            timestamp=timestamp,
            symbol=symbol,
            action=action,
            price=price,
            quantity=quantity,
            position_cost=position_cost,
            strategy=strategy,
            status="RECORDED"
        )

        if action == "BUY":
            # For BUY orders, just record the entry
            trade_record.entry_price = price

            # Append to DataFrame
            new_row = pd.DataFrame([trade_record.to_dict()])
            df = pd.concat([df, new_row], ignore_index=True)

        elif action == "SELL":
            # For SELL orders, find matching BUY and calculate profit
            open_position_idx = self._find_open_position(df, symbol)

            if open_position_idx is None:
                # No open position found - record as error
                trade_record.status = "ERROR"
                trade_record.error_message = f"No open position found for {symbol}"

                new_row = pd.DataFrame([trade_record.to_dict()])
                df = pd.concat([df, new_row], ignore_index=True)
            else:
                # Get the entry price from the BUY order
                entry_price = float(df.loc[open_position_idx, 'Price'])
                entry_quantity = int(df.loc[open_position_idx, 'Quantity'])

                # Calculate profit/loss
                profit_loss, profit_loss_pct = self._calculate_profit(
                    entry_price, price, entry_quantity
                )

                # Calculate exit total (exit_price × quantity)
                exit_total = round(price * entry_quantity, 2)

                # Update the BUY order row with exit information
                df.loc[open_position_idx, 'Exit_Price'] = price
                df.loc[open_position_idx, 'Exit_Total'] = exit_total
                df.loc[open_position_idx, 'Profit_Loss'] = profit_loss
                df.loc[open_position_idx, 'Profit_Loss_Pct'] = f"{profit_loss_pct:.2f}%"

                # Record the SELL order with profit information
                trade_record.entry_price = entry_price
                trade_record.exit_price = price
                trade_record.exit_total = exit_total  # Total value received on exit
                trade_record.profit_loss = profit_loss
                trade_record.profit_loss_pct = profit_loss_pct

                new_row = pd.DataFrame([trade_record.to_dict()])
                df = pd.concat([df, new_row], ignore_index=True)

        # Write updated DataFrame back to Excel
        self._write_sheet(df, sheet_name)

        return trade_record

    def record_error(
        self,
        symbol: str,
        action: str,
        price: float,
        quantity: int,
        strategy: str,
        error_message: str,
        sheet_name: str
    ) -> TradeRecord:
        """
        Record an error to the specified sheet.

        Args:
            symbol: Stock/Crypto ticker
            action: "BUY" or "SELL"
            price: Trade price
            quantity: Number of shares/contracts
            strategy: Strategy or indicator name
            error_message: Error message to record
            sheet_name: Sheet to record to

        Returns:
            TradeRecord object with error information
        """
        timestamp = self._get_current_timestamp()

        # Calculate position cost
        position_cost = round(price * quantity, 2)

        trade_record = TradeRecord(
            timestamp=timestamp,
            symbol=symbol,
            action=action,
            price=price,
            quantity=quantity,
            position_cost=position_cost,
            strategy=strategy,
            status="ERROR",
            error_message=error_message
        )

        # Read current sheet data
        df = self._read_sheet(sheet_name)

        # Append error record
        new_row = pd.DataFrame([trade_record.to_dict()])
        df = pd.concat([df, new_row], ignore_index=True)

        # Write back to Excel
        self._write_sheet(df, sheet_name)

        return trade_record

    def get_sheet_summary(self, sheet_name: str) -> dict:
        """
        Get summary statistics for a sheet.

        Args:
            sheet_name: Sheet to summarize

        Returns:
            Dictionary with summary statistics
        """
        df = self._read_sheet(sheet_name)

        if df.empty:
            return {
                'total_trades': 0,
                'total_buys': 0,
                'total_sells': 0,
                'open_positions': 0,
                'closed_positions': 0,
                'total_profit_loss': 0.0,
                'errors': 0
            }

        total_trades = len(df)
        total_buys = len(df[df['Action'] == 'BUY'])
        total_sells = len(df[df['Action'] == 'SELL'])
        errors = len(df[df['Status'] == 'ERROR'])

        # Count open positions (BUY orders with no exit price)
        open_positions = len(df[
            (df['Action'] == 'BUY') &
            (df['Exit_Price'].isna() | (df['Exit_Price'] == ''))
        ])

        # Count closed positions (BUY orders with exit price)
        closed_positions = len(df[
            (df['Action'] == 'BUY') &
            df['Exit_Price'].notna() &
            (df['Exit_Price'] != '')
        ])

        # Calculate total profit/loss (from SELL orders only to avoid double counting)
        profit_loss_series = pd.to_numeric(
            df[df['Action'] == 'SELL']['Profit_Loss'],
            errors='coerce'
        )
        total_profit_loss = profit_loss_series.sum() if not profit_loss_series.empty else 0.0

        return {
            'total_trades': int(total_trades),
            'total_buys': int(total_buys),
            'total_sells': int(total_sells),
            'open_positions': int(open_positions),
            'closed_positions': int(closed_positions),
            'total_profit_loss': float(round(total_profit_loss, 2)),
            'errors': int(errors)
        }

    def _create_summary_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create a summary DataFrame to display at the top of the sheet.

        Args:
            df: DataFrame with trade data

        Returns:
            DataFrame with summary statistics
        """
        if df.empty:
            summary_data = {
                'Metric': ['ACCOUNT SUMMARY', 'Total Trades', 'Open Positions', 'Closed Positions',
                          'Total Profit/Loss ($)', 'Total Profit/Loss (%)', 'Win Rate', 'Errors', ''],
                'Value': ['', 0, 0, 0, '$0.00', '0.00%', '0.00%', 0, '']
            }
            return pd.DataFrame(summary_data)

        # Calculate statistics
        total_trades = len(df)

        # Open positions (BUY orders with no exit price)
        open_positions_df = df[
            (df['Action'] == 'BUY') &
            (df['Exit_Price'].isna() | (df['Exit_Price'] == ''))
        ]
        open_positions_count = len(open_positions_df)

        # Calculate total cost of open positions
        open_position_cost = 0.0
        if not open_positions_df.empty:
            open_position_cost = pd.to_numeric(open_positions_df['Position_Cost'], errors='coerce').sum()

        # Closed positions (BUY orders with exit price)
        closed_positions_count = len(df[
            (df['Action'] == 'BUY') &
            df['Exit_Price'].notna() &
            (df['Exit_Price'] != '')
        ])

        # Total profit/loss from SELL orders
        sell_df = df[df['Action'] == 'SELL']
        profit_loss_series = pd.to_numeric(sell_df['Profit_Loss'], errors='coerce')
        total_profit_loss = profit_loss_series.sum() if not profit_loss_series.empty else 0.0

        # Calculate total profit/loss percentage
        # This is (total profit / total cost of closed positions) * 100
        total_profit_pct = 0.0
        if closed_positions_count > 0:
            closed_positions_df = df[
                (df['Action'] == 'BUY') &
                df['Exit_Price'].notna() &
                (df['Exit_Price'] != '')
            ]
            total_invested = pd.to_numeric(closed_positions_df['Position_Cost'], errors='coerce').sum()
            if total_invested > 0:
                total_profit_pct = (total_profit_loss / total_invested) * 100

        # Win rate (percentage of profitable trades)
        win_rate = 0.0
        if closed_positions_count > 0:
            winning_trades = len(sell_df[pd.to_numeric(sell_df['Profit_Loss'], errors='coerce') > 0])
            win_rate = (winning_trades / closed_positions_count) * 100

        # Errors
        errors = len(df[df['Status'] == 'ERROR'])

        # Create summary dataframe
        summary_data = {
            'Metric': [
                'ACCOUNT SUMMARY',
                'Total Trades',
                'Open Positions',
                'Closed Positions',
                'Open Position Cost',
                'Total Profit/Loss ($)',
                'Total Profit/Loss (%)',
                'Win Rate',
                'Errors',
                ''  # Empty row separator
            ],
            'Value': [
                '',
                total_trades,
                open_positions_count,
                closed_positions_count,
                f'${open_position_cost:,.2f}',
                f'${total_profit_loss:,.2f}',
                f'{total_profit_pct:.2f}%',
                f'{win_rate:.2f}%',
                errors,
                ''
            ]
        }

        return pd.DataFrame(summary_data)
