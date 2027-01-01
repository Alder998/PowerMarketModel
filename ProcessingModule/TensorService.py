"""
Module to handle tensors from tabular data
"""

from DataModule import DataModule as data
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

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

    """Function to standardize the features"""
    def standardize_features (self, array, n_features, feature_list, categories):

        # 0. start with array shape: (BZ, OBS, FEATURES)
        scaler = StandardScaler()
        # 1. Flatten all dimensions except the one you need to standardize (scikit-learn require 2-dim)
        array_reshaped = array.reshape(-1, n_features)
        # 2. Standardize
        array_scaled = scaler.fit_transform(array_reshaped)
        # 3. Put the array into the original shape
        array_scaled = array_scaled.reshape(array.shape)
        # 4. Create the prediction scaler, with all the prediction features
        # 4.1. Isolate the features to be predicted
        indices, pred_values = self.extract_feature_indexes(feature_list=feature_list, categories=categories)

        # 4.2. Populate the prediction scaler with all the statistics needed
        prediction_scaler = StandardScaler()
        prediction_scaler.mean_ = scaler.mean_[indices]
        prediction_scaler.scale_ = scaler.scale_[indices]
        prediction_scaler.var_ = scaler.var_[indices]

        prediction_scaler.n_features_in_ = len(indices)
        prediction_scaler.n_samples_seen_ = scaler.n_samples_seen_

        return array_scaled, prediction_scaler

    """Function to read data from SQL and make it array"""
    def make_array_from_sql (self, bidding_zones="all"):

        # 0. Load from SQL
        print("SQL DATA - reading interconnectors, generation, weather, markets...")
        interconnectors = data.DataModule().loadDataFromTable(tableName="ENTSOE_Interconnectors", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)
        generation = self.aggregateENTSOEGenerationData()
        weather = data.DataModule().loadDataFromTable(tableName="hourly_weather", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)
        markets = data.DataModule().loadDataFromTable(tableName="public_commodity_markets", start_date=self.start_date, end_date=self.end_date, date_col=self.date_col)

        if bidding_zones != "all":
            generation = generation[generation["zone"].isin(bidding_zones)].reset_index(drop=True)

        # 0.1. Add the features to the features list
        feature_list = {"generation": [c for c in generation.columns if "_generation" in c],
                        "generation_forecast": ["Solar_forecast", "Wind Onshore_forecast", "Wind Offshore_forecast"],
                        "consumption": [c for c in generation.columns if "_consumption" in c],
                        "energy_prices": ["DAM Price"],
                        "load": ["Actual Load"],
                        "load_forecast" : ["Forecasted Load"],
                        "cross_border": ["Imports", "Exports"],
                        "weather": [c for c in weather.drop(columns=["Date", "short_code", "code", "map_code", "zone", "index"]).columns if "_forecast" not in c],
                        "weather_forecast": [c for c in weather.columns if "_forecast" in c],
                        "markets": [c for c in markets.drop(columns=["Date", "index"]).columns]
                        }
        all_features = [item for values in feature_list.values() for item in values]
        # 0.2. Get the date list from generation
        all_dates = generation.drop_duplicates(subset="Date").sort_values(by="Date", ascending=True)["Date"].unique()
        # 0.3. Get the list of bidding zone
        all_bidding_zones = generation["zone"].unique()

        print("SQL DATA - processing by zone...")
        # 1. Interconnectors - Create Imports and Exports from raw data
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
            # 1.3. Insert Exports and Imports into the Generation
            generation_by_zone["Exports"] = out_.sum(axis=1)
            generation_by_zone["Imports"] = in_.sum(axis=1)
            # 1.4. Now, filter weather for bidding zone and add it to the general tensor
            weather_by_zone = weather[weather["zone"] == z]
            # 1.4.1. Resample weather (after dropping duplicates)
            weather_by_zone = weather_by_zone.drop_duplicates(subset=["Date"]).reset_index(drop=True)
            weather_by_zone = weather_by_zone.set_index("Date").resample("15min").bfill().ffill()
            # 1.4.2. Put it together with generation
            generation_by_zone = pd.concat([generation_by_zone, weather_by_zone], axis=1)
            # 1.5. Add markets (same for every bidding zone)
            markets = markets.drop_duplicates(subset="Date").reset_index(drop=True)
            generation_by_zone = pd.concat([generation_by_zone, markets.set_index("Date")], axis=1)
            # 1.5.1. Uniform index to the generation one
            all_dates_bz = generation["Date"].unique()
            generation_by_zone = generation_by_zone.reindex(index=all_dates_bz)
            generation_by_zone = generation_by_zone.copy().ffill().bfill()
            # 1.6.2. Drop Unnecessary "index" columns if needed
            if "index" in generation_by_zone.columns:
                generation_by_zone = generation_by_zone.drop(columns="index")
            # 1.6.3. Drop the area-specific identification columns (useless for model training)
            generation_by_zone = generation_by_zone.drop(columns=['zone', 'short_code', 'code', 'map_code'])
            # 1.6.4. Sort by Date + order the columns
            generation_by_zone = generation_by_zone.sort_values(by="Date", ascending=True)
            generation_by_zone = generation_by_zone[all_features]
            # 1.6.5. Get the columns list to check the features
            all_columns = [i for i in generation_by_zone.columns]
            # 1.6. Append
            feature_tensor.append(np.array(generation_by_zone.dropna()))
        print("SQL DATA - stacking...")
        feature_tensor = np.stack(feature_tensor, axis=0)
        print("SQL DATA - tensor created. Resulting shape (bidding zones, observations, features):", feature_tensor.shape)
        # 1.7. Add Details on features
        print("SQL DATA - number of features: generation: " + str(len(feature_list["generation"])) + ", " +
              "generation forecast: " + str(len(feature_list["generation_forecast"])) + ", " +
              "consumption: " + str(len(feature_list["consumption"])) + ", " +
              "cross-border: " + str(len(feature_list["cross_border"])) + ", " +
              "energy prices: " + str(len(feature_list["energy_prices"])) + ", " +
              "load: " + str(len(feature_list["load"])) + ", " +
              "forecasted load: " + str(len(feature_list["load_forecast"])) + ", " +
              "weather: " + str(len(feature_list["weather"])) + ", " +
              "weather forecast: " + str(len(feature_list["weather_forecast"])) + ", " +
              "markets: " + str(len(feature_list["markets"])) + ".")
        # 1.8. Check the features
        if len(all_features) > len(all_columns):
            missing_col_present_dict = [x for x in all_features if x not in all_columns]
            print("WARNING: the feature(s):", missing_col_present_dict, "is/are present in feature dict, not present in columns.")
        elif len(all_features) < len(all_columns):
            missing_dict_present_col = [x for x in all_columns if x not in all_features]
            print("WARNING: the feature(s):", missing_dict_present_col, "is/are present in the dataset columns, not present in the feature list.")
        # 1.9. Check the dates
        if len(all_dates) != feature_tensor.shape[1]:
            print("WARNING: dates available from list: " + str(len(all_dates)) + ", features available from feature tensor: " + str(feature_tensor.shape[1]))
        else:
            print("SQL DATA - model observations: (approx.) " + str(round(len(all_dates) / 96, 0)) + " days.")
        # 2.0. Enumerate the features to track dates
        feature_list_enum = {}
        counter = 1
        for category, features in feature_list.items():
            feature_list_enum[category] = {}
            for feature in features:
                feature_list_enum[category][counter] = feature
                counter += 1

        return feature_tensor, feature_list_enum, all_dates, all_bidding_zones

    """Function to apply train-test split"""
    def train_test_split (self, array, train_size=0.7):

        # 0. Start from array with shape (BZ, OBS, FEATURES)
        # 1. Take the first N time steps as train
        obs_train = int(array.shape[1] * train_size)
        train_set = array[:, :obs_train, :]
        test_set = array[:, obs_train:, :]
        print("TRAIN-TEST SPLIT - train size:", train_set.shape, ", test size:", test_set.shape, "test size (approx.): " + str(round((test_set.shape[1]/array.shape[1])*100, 1)) + " % of total obs.")

        return train_set, test_set

    """Utils-like function to isolate the features indexes from a list of categories for training and prediction"""
    def extract_feature_indexes (self, feature_list, categories):

        prediction_features_dict = {}
        for category in categories:
            prediction_features_dict.update(feature_list[category])
        indices = list(prediction_features_dict.keys())
        # Make it start from 0
        indices = [i - 1 for i in indices]
        pred_values = list(prediction_features_dict.values())

        return indices, pred_values

    """Function to make batch-horizon"""
    def make_batch_lookback (self, array, lb_horizon, prediction_horizon, stride, feature_list,
                             prediction_categories=["generation", "consumption", "energy_prices", "load", "cross_border"],
                             training_categories=["generation", "generation_forecast", "consumption", "energy_prices", "load", "load_forecast", "cross_border", "weather", "weather_forecast", "markets"]):

        # 0. Start from train-test -> shape (BZ, OBS, FEATURES)
        # 0.1. The objective is to create X and Y, that are lookback period (for training) and prediction horizon (for prediction)
        # 0.2. Define the number of look-back batch
        lb_window = int(((array.shape[1] - lb_horizon - prediction_horizon)/stride) + 1)
        # 1. Make batch with fixed time horizon
        array_batch_horizon = np.stack([array[:, (stride * b) : lb_horizon+(stride * b), :] for b in range(lb_window)], axis=0)
        # 2. Reshape from (Batch, BZ, horizon, features) to (BZ, batch, horizon, features)
        array_batch_horizon = array_batch_horizon.transpose(1, 0, 2, 3)
        # 2.1. Filter the array for training categories
        indices_train, train_values = self.extract_feature_indexes(feature_list=feature_list, categories=training_categories)
        array_batch_horizon = array_batch_horizon[:, :, :, indices_train]
        # 3. Isolate the features to predict from feature list
        indices, pred_values = self.extract_feature_indexes(feature_list=feature_list, categories=prediction_categories)
        # 3.1. Create the array for prediction, independently
        array_batch_horizon_prediction = np.stack([array[:,b * stride + lb_horizon:b * stride + lb_horizon + prediction_horizon,:][:, :, indices] for b in range(lb_window)], axis=0)
        array_batch_horizon_prediction = array_batch_horizon_prediction.transpose(1, 0, 2, 3)

        return array_batch_horizon, array_batch_horizon_prediction, train_values, pred_values

    """Wrapper function -> load + make array + train-test split + standardize features"""
    def get_data (self, train_size=0.7, lb_horizon=192, prediction_horizon=192, stride=1, bidding_zones="all",
                  prediction_categories=["generation", "consumption", "energy_prices", "load", "cross_border"],
                  training_categories=["generation", "generation_forecast", "consumption", "energy_prices", "load", "load_forecast", "cross_border", "weather", "weather_forecast", "markets"]):

        # 1. Make array from SQL (data integrity, all-data joins, feature classification)
        feature_tensor, feature_list, all_dates, all_bidding_zones = self.make_array_from_sql(bidding_zones=bidding_zones)

        # 2. Train-test split
        train_set, test_set = self.train_test_split(array=feature_tensor, train_size=train_size)

        # 3. Standardize the features
        train_set, train_scaler = self.standardize_features(array=train_set, n_features=train_set.shape[2],
                                                            feature_list=feature_list, categories=prediction_categories)
        test_set, test_scaler = self.standardize_features(array=test_set, n_features=test_set.shape[2],
                                                          feature_list=feature_list, categories=prediction_categories)
        print("SCALER - features standardized correctly.")

        # 3. Divide train and test set in horizon batch
        train_set, train_set_pred, train_values, pred_values = self.make_batch_lookback(array=train_set,
                                                                                        lb_horizon=lb_horizon,
                                                                                        prediction_horizon=prediction_horizon,
                                                                                        stride=stride,
                                                                                        feature_list=feature_list,
                                                                                        prediction_categories=prediction_categories,
                                                                                        training_categories=training_categories)
        test_set, test_set_pred, train_values, pred_values = self.make_batch_lookback(array=test_set,
                                                                                      lb_horizon=lb_horizon,
                                                                                      prediction_horizon=prediction_horizon,
                                                                                      stride=stride,
                                                                                      feature_list=feature_list,
                                                                                      prediction_categories=prediction_categories,
                                                                                      training_categories=training_categories)
        # 3.1. Reshape
        train_set = np.transpose(train_set, (1, 0, 2, 3))
        train_set_pred = np.transpose(train_set_pred, (1, 0, 2, 3))
        test_set = np.transpose(test_set, (1, 0, 2, 3))
        test_set_pred = np.transpose(test_set_pred, (1, 0, 2, 3))

        # 3.2. Reduce to float32
        train_set = train_set.astype(np.float32)
        train_set_pred = train_set_pred.astype(np.float32)
        test_set = test_set.astype(np.float32)
        test_set_pred = test_set_pred.astype(np.float32)

        print("BATCH-HORIZON - (bidding zone, (time-overlapping) batch, horizon, features) train set shape:", train_set.shape, ", test set shape:", test_set.shape)
        print("BATCH-HORIZON - (bidding zone, (time-overlapping) batch, horizon, features to predict) prediction train set shape:", train_set_pred.shape, ", prediction test set shape:", test_set_pred.shape)

        return train_set, train_set_pred, test_set, test_set_pred, train_scaler, test_scaler, pred_values, all_dates, all_bidding_zones
