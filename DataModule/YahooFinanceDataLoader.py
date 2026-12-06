"""
Module to handle liquid Market data loader on commodity prices (Gas, Coal, Oil)
"""

import yfinance as yf
import pandas as pd
import DataModule as dm

class YahooFinanceDatLoader:

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date
        pass

    def dowloadDataFromPublicMarkets(self, table_name, date_col):

        print("YAHOO FINANCE DATA LOADER - Getting Closing Price for BRENT, CRUDE, TTF, HENRY HUB...")
        # BRENT
        brent = yf.Ticker("BZ=F").history(start=self.start_date, end=self.end_date, interval="1h").rename(columns={"Close": "BRENT"})["BRENT"]
        # Crude
        crude = yf.Ticker("CL=F").history(start=self.start_date, end=self.end_date, interval="1h").rename(columns={"Close": "CRUDE_OIL"})["CRUDE_OIL"]
        # TTF
        ttf = yf.Ticker("TTF=F").history(start=self.start_date, end=self.end_date, interval="1h").rename(columns={"Close": "TTF"})["TTF"]
        # HENRY HUB
        hh = yf.Ticker("HH=F").history(start=self.start_date, end=self.end_date, interval="1h").rename(columns={"Close": "HENRY_HUB"})["HENRY_HUB"]

        markets = pd.concat([brent, crude, ttf, hh], axis=1).ffill().bfill()
        markets = markets.resample("15min").bfill()
        markets = markets.reset_index().rename(columns={"Datetime": "Date"})

        print("YAHOO FINANCE DATA LOADER - Price data fetched correctly.")
        dm.DataModule().createOrUpdate(pandas_dataframe=markets, tableName=table_name, date_col=date_col)

        return markets