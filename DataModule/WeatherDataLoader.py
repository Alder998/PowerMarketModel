"""
Loader for weather data from openMeteo (15-minutes data)
"""

import geopandas as gpd
import numpy as np
from shapely.geometry import Point
import pandas as pd
import requests
from pathlib import Path
import DataModule as dm
import json

class WeatherDataLoader:

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date
        self.bidding_zones = self.getENTSOEMap()["bidding_zones"]
        self.interconnectors = self.getENTSOEMap()["interconnectors"]
        pass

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

    # Method to load geometry of bidding zones
    def getPointsFromGeometry (self, n_points):

        # Use the bidding zones dict to get a series of uniform points
        url = "https://raw.githubusercontent.com/electricitymaps/electricitymaps-contrib/master/geo/world.geojson"
        entsoe_data_unique_zones = gpd.read_file(url)
        zones_gdf = gpd.GeoDataFrame(entsoe_data_unique_zones, geometry="geometry", crs="EPSG:4326")
        # Filter for the selected zones
        zones_gdf = zones_gdf[["zoneName", "geometry"]][zones_gdf["zoneName"].isin(pd.DataFrame(self.bidding_zones).T["map_code"])].reset_index(drop=True)

        def regular_grid_n_points(gdf, n_points=50):
            all_points = []

            for idx, row in gdf.iterrows():
                polygon = row.geometry
                zone = row["zoneName"]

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

            return pd.DataFrame(all_points, columns=["zoneName", "lat", "lon"])
        gdf = regular_grid_n_points(gdf=zones_gdf, n_points=n_points)

        return gdf

    # Method to load single weather from latitude and logitude
    def loadWeather (self, latitude, longitude):

        url = "https://archive-api.open-meteo.com/v1/archive"

        params = {"latitude": latitude, "longitude": longitude,
            "start_date": self.start_date, "end_date": self.end_date,
            "hourly": ",".join(["temperature_2m","relative_humidity_2m","dew_point_2m","apparent_temperature","precipitation","wind_speed_10m","wind_speed_80m",
                                "wind_speed_120m","wind_direction_10m","cloud_cover","pressure_msl","shortwave_radiation", "direct_radiation", "diffuse_radiation"]),
            "timezone": "UTC"}
        response = requests.get(url, params=params, timeout=60)
        data = response.json()
        weatherDB = pd.DataFrame(data["hourly"])
        weatherDB["latitude"] = latitude
        weatherDB["longitude"] = longitude

        return weatherDB

    # Function to retrieve weather forecast
    def loadWeatherForecast (self, latitude, longitude):

        url = "https://historical-forecast-api.open-meteo.com/v1/forecast"

        params = {"latitude": latitude, "longitude": longitude,
            "start_date": self.start_date, "end_date": self.end_date,
            "hourly": ",".join(["temperature_2m","relative_humidity_2m","dew_point_2m","apparent_temperature","precipitation","wind_speed_10m","wind_speed_80m",
                                "wind_speed_120m","wind_direction_10m","cloud_cover","pressure_msl","shortwave_radiation", "direct_radiation", "diffuse_radiation"]),
            "timezone": "UTC"}

        response = requests.get(url, params=params, timeout=60)
        data = response.json()
        weatherDB_forecast = pd.DataFrame(data["hourly"])
        weatherDB_forecast["latitude"] = latitude
        weatherDB_forecast["longitude"] = longitude

        return weatherDB_forecast

    # Method to load data from OpenMeteo
    def loadAndSaveWeatherForBiddingZone (self, n_points, table_name):

        # Get coordinates
        coords = self.getPointsFromGeometry(n_points=n_points)
        # Iterate for single bidding zone
        weather_data = []
        for i, bz in enumerate(self.bidding_zones):
            print("WEATHER DATA (AND FORECAST) LOADER - Processing: " + bz + " - " + str(i + 1) + " out of " + str(len(self.bidding_zones.keys())) + "...")
            coords_for_zone = coords[coords["zoneName"] == self.bidding_zones[bz]["map_code"]].reset_index(drop=True)
            # Now load the data
            weather_for_bz = []
            for ci in coords_for_zone.index:
                wfcoords = self.loadWeather(latitude=coords_for_zone.iloc[ci]["lat"], longitude=coords_for_zone.iloc[ci]["lon"])
                wfcoords_forecast = self.loadWeatherForecast(latitude=coords_for_zone.iloc[ci]["lat"], longitude=coords_for_zone.iloc[ci]["lon"])
                # Concatenate weather and forecast
                wfcoords_forecast = wfcoords_forecast.set_index(["latitude", "longitude", "time"]).copy().rename(columns={c:c+"_forecast" for c in wfcoords_forecast.columns})
                wfcoords_wforecast = pd.concat([wfcoords.set_index(["latitude", "longitude", "time"]), wfcoords_forecast], axis=1).reset_index().rename(columns={"time":"Date"})
                weather_for_bz.append(wfcoords_wforecast)
            weather_for_bz = pd.concat([df for df in weather_for_bz], axis=0).reset_index(drop=True)
            weather_for_bz = weather_for_bz.groupby("Date").mean()
            weather_for_bz = weather_for_bz.drop(columns=["latitude", "longitude"])

            # Add all the codes from ENTSO-E Zones
            weather_for_bz["short_code"] = self.bidding_zones[bz]["short_code"]
            weather_for_bz["code"] = self.bidding_zones[bz]["code"]
            weather_for_bz["map_code"] = self.bidding_zones[bz]["map_code"]
            weather_for_bz["zone"] = bz

            weather_for_bz = pd.concat([weather_for_bz[["short_code", "code", "map_code", "zone"]], weather_for_bz.drop(columns=["short_code", "code", "map_code", "zone"])], axis=1)
            weather_data.append(weather_for_bz)
        weather_data = pd.concat([df for df in weather_data], axis=0)
        weather_data = weather_data.reset_index()
        #weather_data = weather_data.rename(columns={"date":"Date"})
        # Save on DB and on .csv
        dm.DataModule().createOrUpdate(pandas_dataframe=weather_data, tableName=table_name, date_col="Date")

        return weather_data



