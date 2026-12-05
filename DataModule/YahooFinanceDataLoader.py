"""
Module to handle liquid Market data loader on commodity prices (Gas, Coal, Oil)
"""

import yfinance as yf

class YahooFinanceDatLoader:

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date
        pass

