"""
ENTSO-E Data Loader, storage and saving on Database
"""

import pandas as pd
from entsoe import EntsoePandasClient
import geopandas as gpd
import numpy as np
from shapely.geometry import Point
import json
from pathlib import Path
import DataModule as dm
from datetime import datetime

class ENTSOEDataLoader:

    def __init__(self, start_date, end_date):
        self.API_Key = self.getConfig("api_key_ENTSOE")
        self.start_date = start_date
        self.end_date = end_date
        self.bidding_zones = self.getENTSOEMap()["bidding_zones"]
        self.interconnectors = self.getENTSOEMap()["interconnectors"]
        pass

    def getConfig (self, key):

        PROJECT_ROOT = Path(__file__).resolve().parents[1]
        CONFIG_PATH = PROJECT_ROOT / "DataModule" / "credentials" / "credentials.json"

        if not CONFIG_PATH.is_file():
            raise FileNotFoundError("configuration file has not been found.")

        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)

        api_key = config[key]
        return api_key

    def getENTSOEMap (self):

        PROJECT_ROOT = Path(__file__).resolve().parents[1]
        BIDDING_ZONE_PATH = PROJECT_ROOT / "DataModule" / "ENTSOE_map" / "bidding_zones_ENTSOE.json"
        INTERCONNECTOR_PATH = PROJECT_ROOT / "DataModule" / "ENTSOE_map" / "interconnectors_ENTSOE.json"

        if not BIDDING_ZONE_PATH.is_file():
            raise FileNotFoundError("configuration file has not been found.")
        if not INTERCONNECTOR_PATH.is_file():
            raise FileNotFoundError("configuration file has not been found.")

        with BIDDING_ZONE_PATH.open("r", encoding="utf-8") as file:
            bidding_zones = json.load(file)

        with INTERCONNECTOR_PATH.open("r", encoding="utf-8") as file:
            interconnectors = json.load(file)

        return {"bidding_zones": bidding_zones, "interconnectors": interconnectors}

    def downloadENTSOEGenerationData(self, geometry=True):

        quarter_range = pd.date_range(start=self.start_date, end=self.end_date, freq="15min")
        aggregate_generation = []
        for i, bz in enumerate(self.bidding_zones):
            client = EntsoePandasClient(api_key=self.API_Key)
            generation = client.query_generation(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"), end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
            # Process columns
            new_columns = []
            for col in generation.columns:
                if isinstance(col, tuple):
                    new_columns.append(col)
                else:
                    if (col == "Date") | (col == "Bidding_zone") | (col == "Bidding_zone_code"):
                        new_columns.append((col, ""))
                    else:
                        new_columns.append((col, "Actual Aggregated"))
            generation.columns = pd.MultiIndex.from_tuples(new_columns)

            # Drop duplicated columns
            generation = generation.loc[:, ~generation.columns.duplicated()]
            # Merge the MultiIndex
            generation.columns = ["_".join([str(c) for c in col if c not in ("", None)]) for col in generation.columns]
            # Handle 15 minutes index
            generation.index = generation.index.tz_localize(None)
            generation = generation[~generation.index.duplicated(keep='last')]
            generation = generation.reindex(index=quarter_range).ffill()

            # Add zone codes to the data
            generation["zone"] = bz
            generation["short_code"] = self.bidding_zones[bz]["short_code"]
            generation["code"] = self.bidding_zones[bz]["code"]
            generation["map_code"] = self.bidding_zones[bz]["map_code"]

            # Append
            print("ENTSO-E DATA LOADER - Processed Generation: " + bz + " - " + str(i + 1) + " out of " + str(len(self.bidding_zones.keys())) + ". Last date: " + datetime.strftime(pd.to_datetime(generation.index).max(), "%Y-%m-%d") + ".")
            aggregate_generation.append(generation)

        aggregate_generation = pd.concat([df for df in aggregate_generation], axis=0)
        aggregate_generation = aggregate_generation.reset_index()
        aggregate_generation = aggregate_generation.rename(columns={"index": "Date"})

        # Merge with gpd geometry
        if geometry:
            url = "https://raw.githubusercontent.com/electricitymaps/electricitymaps-contrib/v1.238.0/web/geo/world.geojson"
            zones = gpd.read_file(url)
            aggregate_generation = pd.merge(left=aggregate_generation, right=zones[["zoneName", "geometry"]],left_on="map_code", right_on="zoneName", how="left")

        return aggregate_generation

    def downloadENTSOEPriceLoadData(self, geometry=True):

        quarter_range = pd.date_range(start=self.start_date, end=self.end_date, freq="15min")
        aggregate_load_data = []
        for i, bz in enumerate(self.bidding_zones):
            client = EntsoePandasClient(api_key=self.API_Key)

            # Launch query
            # Load query
            load = client.query_load(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"),
                                     end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
            # DAM Prices query
            dam_prices = client.query_day_ahead_prices(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"), end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
            # Forecasts query
            load_forecast = client.query_load_forecast(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"), end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
            solar_wind_forecast = client.query_wind_and_solar_forecast(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"), end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
            # Rename forecast
            solar_wind_forecast = solar_wind_forecast.rename(columns = {c : c + "_forecast" for c in solar_wind_forecast.columns})
            # Concatenate to process everything together
            aggregate_data = pd.concat([load, dam_prices, load_forecast, solar_wind_forecast], axis=1)
            aggregate_data = aggregate_data.rename(columns={0: "DAM Price"})

            # Handle 15 minutes index
            aggregate_data.index = aggregate_data.index.tz_localize(None)
            aggregate_data = aggregate_data[~aggregate_data.index.duplicated(keep='last')]
            aggregate_data = aggregate_data.reindex(index=quarter_range).ffill()

            # Add other data on time zones
            aggregate_data["zone"] = bz
            aggregate_data["short_code"] = self.bidding_zones[bz]["short_code"]
            aggregate_data["code"] = self.bidding_zones[bz]["code"]
            aggregate_data["map_code"] = self.bidding_zones[bz]["map_code"]

            # Append
            print("ENTSO-E DATA LOADER - Processed Load, DAM Prices, Forecasts for : " + bz + " - " + str(i + 1) + " out of " + str(len(self.bidding_zones.keys())) + ". Last date: " + datetime.strftime(pd.to_datetime(aggregate_data.index).max(), "%Y-%m-%d") + ".")
            aggregate_load_data.append(aggregate_data)

        aggregate_load_data = pd.concat([df for df in aggregate_load_data], axis=0)
        aggregate_load_data = aggregate_load_data.reset_index()
        aggregate_load_data = aggregate_load_data.rename(columns={"index": "Date"})

        if geometry:
            url = "https://raw.githubusercontent.com/electricitymaps/electricitymaps-contrib/v1.238.0/web/geo/world.geojson"
            zones = gpd.read_file(url)
            aggregate_load_data = pd.merge(left=aggregate_load_data, right=zones[["zoneName", "geometry"]],left_on="map_code", right_on="zoneName", how="left")

        return aggregate_load_data

    def downloadENTSOEData(self, n_points=1, geometry=True):

        gen_data = self.downloadENTSOEGenerationData(geometry=geometry)
        load_data = self.downloadENTSOEPriceLoadData(geometry=geometry)

        merge_cols = ["Date", "zone", "short_code", "code", "map_code"]
        if geometry:
            load_data = load_data.drop(columns=["zoneName"])
            merge_cols = merge_cols + ["geometry"]

        entsoe_aggregate_data = pd.merge(left=gen_data, right=load_data,
                                         on=merge_cols, how="outer")

        aggregate_entsoe_zones_final = pd.concat([entsoe_aggregate_data[merge_cols], entsoe_aggregate_data.drop(columns=merge_cols)],axis=1)

        aggregate_entsoe_zones_final["Date"] = pd.to_datetime(aggregate_entsoe_zones_final["Date"], utc=True)
        aggregate_entsoe_zones_final["Date"] = aggregate_entsoe_zones_final["Date"].dt.tz_localize(None)

        aggregate_entsoe_zones_final["year"] = aggregate_entsoe_zones_final["Date"].dt.year
        aggregate_entsoe_zones_final["month"] = aggregate_entsoe_zones_final["Date"].dt.month
        aggregate_entsoe_zones_final["day"] = aggregate_entsoe_zones_final["Date"].dt.day
        aggregate_entsoe_zones_final["hour"] = aggregate_entsoe_zones_final["Date"].dt.hour
        aggregate_entsoe_zones_final["minute"] = aggregate_entsoe_zones_final["Date"].dt.minute
        aggregate_entsoe_zones_final["day_of_week"] = aggregate_entsoe_zones_final["Date"].dt.dayofweek

        # From MultiPolygon to latitude-longitude, if required
        if geometry:
            entsoe_data_unique_zones = aggregate_entsoe_zones_final.drop_duplicates(subset=["geometry"])
            zones_gdf = gpd.GeoDataFrame(entsoe_data_unique_zones, geometry="geometry", crs="EPSG:4326")

            def regular_grid_n_points(gdf, n_points=50):
                all_points = []

                for idx, row in gdf.iterrows():
                    polygon = row.geometry
                    zone = row["zone"]

                    # area bounding box
                    minx, miny, maxx, maxy = polygon.bounds
                    area_bbox = (maxx - minx) * (maxy - miny)

                    # step per avere circa n punti
                    step = np.sqrt(area_bbox / n_points)

                    xs = np.arange(minx, maxx, step)
                    ys = np.arange(miny, maxy, step)

                    for x in xs:
                        for y in ys:
                            p = Point(x, y)
                            if polygon.contains(p):
                                all_points.append([zone, y, x])

                return pd.DataFrame(all_points, columns=["zone", "lat", "lon"])

            gdf = regular_grid_n_points(gdf=zones_gdf, n_points=n_points)
            entsoe_data_enriched = pd.merge(left=aggregate_entsoe_zones_final, right=gdf, on=["zone"], how="inner")

        print("ENTSO-E DATA LOADER - Data Loaded correctly for the selected dates.")

        return aggregate_entsoe_zones_final

    def downloadENTSOECapacityData(self):

        aggregate_capacity_data = []
        for i, bz in enumerate(self.bidding_zones):
            client = EntsoePandasClient(api_key=self.API_Key)

            # Launch query
            # Installed capacity (per-technology)
            try:
                installed_capacity = client.query_installed_generation_capacity(self.bidding_zones[bz]["code"], start=pd.Timestamp(self.start_date, tz="Europe/Brussels"),
                                                                                end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
                # Add other data on time zones
                installed_capacity["zone"] = bz
                installed_capacity["short_code"] = self.bidding_zones[bz]["short_code"]
                installed_capacity["code"] = self.bidding_zones[bz]["code"]
                installed_capacity["map_code"] = self.bidding_zones[bz]["map_code"]
            except:
                print("ENTSO-E DATA LOADER - No Capacity data available for (selected dates) for bidding zone: " + bz + ".")

            # Append
            print("ENTSO-E DATA LOADER - Processed Installed Capacity for : " + bz + " - " + str(i + 1) + " out of " + str(len(self.bidding_zones.keys())) + ". Last update: " + datetime.strftime(pd.to_datetime(installed_capacity.index).max(), "%Y-%m-%d") + ".")
            aggregate_capacity_data.append(installed_capacity)

        aggregate_capacity_data = pd.concat([df for df in aggregate_capacity_data], axis=0)
        aggregate_capacity_data = aggregate_capacity_data.reset_index()
        aggregate_capacity_data = aggregate_capacity_data.rename(columns={"index": "Date"})

        return aggregate_capacity_data

    # Method to store thet ENTSO-E data on DB
    def downloadAndSaveENTSOEData (self, table_name, date_col, geometry):

        # Load
        gen_prices = self.downloadENTSOEData(geometry=geometry)
        # Save or Update
        dm.DataModule().createOrUpdate(pandas_dataframe=gen_prices, tableName=table_name, date_col=date_col)

    def downloadAndSaveENTSOECapacityData (self, table_name, date_col):

        # Capacity
        capacity = self.downloadENTSOECapacityData()
        dm.DataModule().createOrUpdate(pandas_dataframe=capacity, tableName=table_name, date_col=date_col)

    # Method to get and handle Interconnectors' flow
    def getInterconnectorFlows (self):

        # Create the list of available borders
        client = EntsoePandasClient(api_key=self.API_Key)

        interconnectors = []
        for item in self.interconnectors:
            print("INTERCONNECTORS - Processing Flows: " + self.interconnectors[item]["name"] + " - " + str(int(item)+1) + " out of " + str(len(self.interconnectors)) + "...")
            quarter_range = pd.date_range(start=self.start_date, end=self.end_date, freq="15min")
            try:
                flows = client.query_crossborder_flows(country_code_from=self.interconnectors[item]["code_from"],
                                                       country_code_to=self.interconnectors[item]["code_to"],
                                                       start=pd.Timestamp(self.start_date, tz="Europe/Brussels"),
                                                       end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
                # Add try on capacity
                try:
                    capacity = client.query_net_transfer_capacity_dayahead(country_code_from=self.interconnectors[item]["code_from"],
                                                                           country_code_to=self.interconnectors[item]["code_to"],
                                                                           start=pd.Timestamp(self.start_date, tz="Europe/Brussels"),
                                                                           end=pd.Timestamp(self.end_date, tz="Europe/Brussels"))
                except:
                    capacity = pd.Series([])
                # It is needed to handle it as SQL
                flows = pd.DataFrame(flows)
                capacity = pd.DataFrame(capacity)
                flows_data = pd.concat([capacity, flows], axis=1)
                flows_data.index = flows_data.index.tz_localize(None)
                flows_data = flows_data[~flows_data.index.duplicated(keep='last')]
                flows_data = flows_data.reindex(index=quarter_range).ffill()

                flows_data = flows_data.set_axis(["Interconnector_capacity", "Interconnector_flow"], axis=1)
                flows_data["interconnector_name"] = self.interconnectors[item]["name"]
                flows_data["country_code_from"] = self.interconnectors[item]["code_from"]
                flows_data["country_code_to"] = self.interconnectors[item]["code_to"]
                flows_data = flows_data[["interconnector_name", "country_code_from", "country_code_to", "Interconnector_capacity", "Interconnector_flow"]]
                interconnectors.append(flows_data)
            except:
                print("INTERCONNECTORS - Interconnectors' flow NOT FOUND for border: " + self.interconnectors[item]["name"] + ".")

        interconnectors = pd.concat([df for df in interconnectors], axis=0).reset_index()
        interconnectors = interconnectors.rename(columns={"index": "Date"})

        # Merge with codes from Bidding Zones (short_code, map_code)
        bz_data = pd.DataFrame(self.bidding_zones).transpose().reset_index().set_axis(["bz_name", "short_code", "code", "map_code"],axis=1)
        # Map codes to, map codes from
        intc1 = pd.merge(left=interconnectors, right=bz_data[["code", "map_code"]], left_on=["country_code_from"], right_on=["code"], how="inner")
        intc1 = intc1.rename(columns={"map_code": "map_code_from"})
        intc2 = pd.merge(left=intc1, right=bz_data[["code", "map_code"]], left_on=["country_code_to"], right_on=["code"], how="inner")
        intc2 = intc2.rename(columns={"map_code": "map_code_to"}).drop(columns=["code_x", "code_y"])
        # Short codes to, short codes from
        intc3 = pd.merge(left=intc2, right=bz_data[["code", "short_code"]], left_on=["country_code_from"], right_on=["code"], how="inner")
        intc3 = intc3.rename(columns={"short_code": "short_code_from"})
        intc4 = pd.merge(left=intc3, right=bz_data[["code", "short_code"]], left_on=["country_code_to"], right_on=["code"], how="inner")
        intc4 = intc4.rename(columns={"short_code": "short_code_to"}).drop(columns=["code_x", "code_y"])

        interconnectors_with_codes = pd.concat([intc4.drop(columns=["Interconnector_capacity", "Interconnector_flow"]),
                                                     intc4[["Interconnector_capacity", "Interconnector_flow"]]], axis=1)

        return interconnectors_with_codes

    # Method to store and save Interconnectors' flow
    def DownloadAndSaveInterconnectorsFlow (self, table_name, date_col):

        # Load
        pandas_dataframe = self.getInterconnectorFlows()
        # Save or Update
        dm.DataModule().createOrUpdate(pandas_dataframe=pandas_dataframe, tableName=table_name, date_col=date_col)


