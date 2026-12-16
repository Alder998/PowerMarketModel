"""
Module to handle tensors from tabular data
"""

from DataModule import DataModule as data
import numpy as np
import pandas as pd

class TensorService:

    def __init__(self, start_date, end_date, date_col):
        self.start_date = start_date
        self.end_date = end_date
        self.date_col = date_col
        pass

    """Function to aggregate and simplify generation data"""
    def aggregateENTSOEGenerationData (self):

        # 1.0. Read from SQL
        entsoe_data = data.DataModule().loadDataFromTable(tableName="ENTSOE_generation_load_prices",start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)
        entsoe_data = entsoe_data.fillna(0)

        # Hydro (generation and consumption) - 9 columns
        entsoe_data["Hydro_generation"] = (entsoe_data["Hydro Pumped Storage_Actual Aggregated"] +
                                           entsoe_data["Hydro Run-of-river and poundage_Actual Aggregated"] +
                                           entsoe_data["Hydro Water Reservoir_Actual Aggregated"])

        entsoe_data["Hydro_consumption"] = (entsoe_data["Hydro Pumped Storage_Actual Consumption"] +
                                            entsoe_data["Hydro Run-of-river and poundage_Actual Consumption"] +
                                            entsoe_data["Hydro Water Reservoir_Actual Consumption"])

        # Wind (generation and consumption) - 6 columns
        entsoe_data["Wind_generation"] = (entsoe_data["Wind Offshore_Actual Aggregated"] +
                                          entsoe_data["Wind Onshore_Actual Aggregated"])

        entsoe_data["Wind_consumption"] = (entsoe_data["Wind Onshore_Actual Consumption"] +
                                           entsoe_data["Wind Offshore_Actual Consumption"])

        # Solar (generation and consumption) - 3 columns
        entsoe_data["Solar_generation"] = (entsoe_data["Solar_Actual Aggregated"])

        entsoe_data["Solar_consumption"] = entsoe_data["Solar_Actual Consumption"]

        # Fossil Oil (generation and consumption) - 5 columns
        entsoe_data["Fossil_oil_generation"] = (entsoe_data["Fossil Oil_Actual Aggregated"] +
                                                entsoe_data["Fossil Oil shale_Actual Aggregated"])

        entsoe_data["Fossil_oil_consumption"] = entsoe_data["Fossil Oil_Actual Consumption"]

        # Fossil Coal (generation and consumption) - 10 columns
        entsoe_data["Fossil_coal_generation"] = (entsoe_data["Fossil Hard coal_Actual Aggregated"] +
                                                 entsoe_data["Fossil Peat_Actual Aggregated"] +
                                                 entsoe_data["Fossil Brown coal/Lignite_Actual Aggregated"] +
                                                 entsoe_data["Fossil Coal-derived gas_Actual Aggregated"])

        entsoe_data["Fossil_coal_consumption"] = (entsoe_data["Fossil Hard coal_Actual Consumption"]
            # + entsoe_data["Fossil Coal-derived gas_Actual Consumption"]
            )

        # Fossil Gas (generation and consumption) - 3 columns
        entsoe_data["Fossil_gas_generation"] = (entsoe_data["Fossil Gas_Actual Aggregated"])

        entsoe_data["Fossil_gas_consumption"] = entsoe_data["Fossil Gas_Actual Consumption"]

        # Nuclear (generation and consumption) - 3 columns
        entsoe_data["Nuclear_generation"] = (entsoe_data["Nuclear_Actual Aggregated"])

        entsoe_data["Nuclear_consumption"] = entsoe_data["Nuclear_Actual Consumption"]

        # Storage (generation and consumption) - 3 columns
        entsoe_data["Energy_storage_generation"] = (entsoe_data["Energy storage_Actual Aggregated"])

        entsoe_data["Energy_storage_consumption"] = entsoe_data["Energy storage_Actual Consumption"]

        # Waste, Biomass and Marine (generation and consumption) - 7 columns
        entsoe_data["Waste_biomass_marine_generation"] = (entsoe_data["Biomass_Actual Aggregated"] +
                                                          entsoe_data["Waste_Actual Aggregated"] +
                                                          entsoe_data["Marine_Actual Aggregated"])

        entsoe_data["Waste_biomass_marine_consumption"] = (entsoe_data["Biomass_Actual Consumption"] +
                                                           entsoe_data["Waste_Actual Consumption"])

        # Geothermal (generation and consumption) - 2 columns
        entsoe_data["geothermal_generation"] = entsoe_data["Geothermal_Actual Aggregated"]

        entsoe_data["geothermal_consumption"] = entsoe_data["Geothermal_Actual Consumption"]

        # Other Renewables (generation and consumption) - 3 columns
        entsoe_data["other_renewable_generation"] = (entsoe_data["Other renewable_Actual Aggregated"])

        entsoe_data["other_renewable_consumption"] = entsoe_data["Other renewable_Actual Consumption"]

        # Other (generation and consumption) - 3 columns
        entsoe_data["other_generation"] = (entsoe_data["Other_Actual Aggregated"])

        entsoe_data["other_consumption"] = entsoe_data["Other_Actual Consumption"]

        # Gather all the columns
        entsoe_data_clean = entsoe_data[['Date', 'zone', 'short_code', 'code', 'map_code',
                                         "Hydro_generation", "Hydro_consumption",
                                         "Wind_generation", "Wind_consumption",
                                         "Solar_generation", "Solar_consumption",
                                         "Fossil_oil_generation", "Fossil_oil_consumption",
                                         "Fossil_coal_generation", "Fossil_coal_consumption",
                                         "Fossil_gas_generation", "Fossil_gas_consumption",
                                         "Nuclear_generation", "Nuclear_consumption",
                                         "Energy_storage_generation", "Energy_storage_consumption",
                                         "Waste_biomass_marine_generation", "Waste_biomass_marine_consumption",
                                         "geothermal_generation", "geothermal_consumption",
                                         "other_renewable_generation", "other_renewable_consumption",
                                         "other_generation", "other_consumption", "Actual Load", "Forecasted Load",
                                         "Solar_forecast", "Wind Onshore_forecast", "Wind Offshore_forecast",
                                         "DAM Price"]]

        return entsoe_data_clean

    """Function to read data from SQL"""
    def read_source (self):

        # 0. Load from SQL
        print("SQL DATA - reading interconnectors, generation, weather, markets...")
        interconnectors = data.DataModule().loadDataFromTable(tableName="ENTSOE_Interconnectors", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)
        generation = self.aggregateENTSOEGenerationData()
        weather = data.DataModule().loadDataFromTable(tableName="hourly_weather", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)
        markets = data.DataModule().loadDataFromTable(tableName="public_commodity_markets", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)

        print("SQL DATA - processing by zone...")
        # 1. Interconnectors - Create Imports and Exports from raw data
        feature_list = {}
        feature_tensor = []
        for z in generation["zone"].unique():
            # 1.0. Select zones (and drop duplicates on date)
            out_ = interconnectors[["Date", "Interconnector_flow", "interconnector_name"]][interconnectors["interconnector_name"].str.contains(z + "-")].fillna(0).drop_duplicates(subset=["Date"])
            in_ = interconnectors[["Date", "Interconnector_flow", "interconnector_name"]][interconnectors["interconnector_name"].str.contains("-" + z)].fillna(0).drop_duplicates(subset=["Date"])
            # 1.1. Process with pivot
            out_ = out_.pivot(index="Date", columns="interconnector_name").fillna(0)
            in_ = in_.pivot(index="Date", columns="interconnector_name").fillna(0)
            out_.columns = out_.columns.get_level_values(1)
            in_.columns = in_.columns.get_level_values(1)
            # 1.2. Filter generation by bidding zone + uniform index
            generation_by_zone = generation[generation["zone"] == z].drop_duplicates(subset="Date").reset_index(drop=True)
            generation_by_zone = generation_by_zone.set_index("Date")
            # 1.2.1. Add the generation to the features list
            feature_list["generation"] = [c for c in generation_by_zone.columns if "_generation" in c]
            feature_list["generation_forecast"] = ["Forecasted Load", "Solar_forecast", "Wind Onshore_forecast", "Wind Offshore_forecast"]
            feature_list["consumption"] = [c for c in generation_by_zone.columns if "_consumption" in c]
            feature_list["energy_prices"] = ["DAM Price"]
            # 1.3. Insert Exports and Imports into the Generation
            generation_by_zone["Exports"] = out_.sum(axis=1)
            generation_by_zone["Imports"] = in_.sum(axis=1)
            # 1.3.1. Add the cross-border flows to features list
            feature_list["cross_border"] = ["Imports", "Exports"]
            # 1.4. Now, filter weather for bidding zone and add it to the general tensor
            weather_by_zone = weather[weather["zone"] == z]
            # 1.4.1. Resample weather (after dropping duplicates)
            weather_by_zone = weather_by_zone.drop_duplicates(subset=["Date"]).reset_index(drop=True)
            weather_by_zone = weather_by_zone.set_index("Date").resample("15min").bfill().ffill()
            # 1.4.2. Add weather to the features list
            feature_list["weather"] = [c for c in weather_by_zone.drop(columns=["short_code", "code", "map_code", "zone"]).columns if "_forecast" not in c]
            feature_list["weather_forecast"] = [c for c in weather_by_zone.columns if "_forecast" in c]
            # 1.4.2. Put it together with generation
            generation_by_zone = pd.concat([generation_by_zone, weather_by_zone], axis=1)
            # 1.5. Add markets (same for every bidding zone)
            generation_by_zone = pd.concat([generation_by_zone, markets.set_index("Date")], axis=1)
            feature_list["markets"] = markets.drop(columns=["Date"]).columns
            # 1.5.1. Uniform index to the generation one
            all_dates = generation["Date"].unique()
            generation_by_zone = generation_by_zone.reindex(index=all_dates)
            generation_by_zone = generation_by_zone.copy().ffill().bfill()
            # 1.6.2. Drop Unnecessary "index" columns if needed
            if "index" in generation_by_zone.columns:
                generation_by_zone = generation_by_zone.drop(columns="index")
            # 1.6.3. Drop the area-specific identification columns (useless for model training)
            generation_by_zone = generation_by_zone.drop(columns=['zone', 'short_code', 'code', 'map_code'])
            # 1.6.4. Sort by Date
            generation_by_zone = generation_by_zone.sort_values(by="Date", ascending=True)
            # 1.6. Append
            feature_tensor.append(np.array(generation_by_zone.dropna()))
        print("SQL DATA - stacking...")
        feature_tensor = np.stack(feature_tensor, axis=0)
        print("SQL DATA - tensor created. Resulting shape (bidding zones, observations, features):", feature_tensor.shape)
        # 1.7. Add Details on features
        print("SQL DATA - generation: " + str(len(feature_list["generation"])) + " features, " +
              "generation forecast: " + str(len(feature_list["generation_forecast"])) + " features, " +
              "consumption: " + str(len(feature_list["consumption"])) + " features, " +
              "cross-border: " + str(len(feature_list["cross_border"])) + " features,\n" +
              "weather: " + str(len(feature_list["weather"])) + " features, " +
              "weather forecast: " + str(len(feature_list["weather_forecast"])) + " features, " +
              "markets: " + str(len(feature_list["markets"])) + " features."
              )
        return feature_tensor