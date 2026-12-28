
import keras
from keras import layers

class model:
    def __init__(self, n_zones, lookback_horizon, prediction_horizon, features, targets):
        self.n_zones = n_zones
        self.lookback_horizon = lookback_horizon
        self.prediction_horizon = prediction_horizon
        self.features = features
        self.targets = targets
        pass

    def build_LSTM_model(self, LSTM_layers=32):
        inputs = keras.Input(shape=(self.n_zones, self.lookback_horizon, self.features))

        # 1. Temporal encoder - every zone is processed independently
        x = layers.TimeDistributed(layers.LSTM(LSTM_layers))(inputs)

        # 2. Spatial mixing - Put the zones on last dimension
        x = layers.Permute((2, 1))(x)

        # 3. Dense layer (FF layer) applied on each bidding zone to learn the relation
        x = layers.Dense(self.n_zones, activation="relu")(x)

        # 4. re-create the structure: (batch, bz, features) with a Permute Layer
        x = layers.Permute((2, 1))(x)

        # 5. Direct prediction of all target horizon steps (without a direct temporal decoder)
        x = layers.TimeDistributed(layers.Dense(self.prediction_horizon * self.targets))(x)
        # 5.1. Reshape output
        outputs = layers.TimeDistributed(layers.Reshape((self.prediction_horizon, self.targets)))(x)

        # 6. Create the prediction head with a Dense layer
        model = keras.Model(inputs=inputs, outputs=outputs)

        return model

    def build_LSTM_GRU_model(self, LSTM_layers=32, GRU_layers=32):

        inputs = keras.Input(shape=(self.n_zones, self.lookback_horizon, self.features))

        # 1. Temporal encoder - every zone is processed independently
        x = layers.TimeDistributed(layers.LSTM(LSTM_layers))(inputs)

        # 2. Spatial mixing - Put the zones on last dimension
        x = layers.Permute((2, 1))(x)

        # 3. Dense layer (FF layer) applied on each bidding zone to learn the relation
        x = layers.Dense(self.n_zones, activation="relu")(x)

        # 4. re-create the structure: (batch, bz, features) with a Permute Layer
        x = layers.Permute((2, 1))(x)

        # 5. Temporal decoder - Adapt to the prediction head
        x = layers.TimeDistributed(layers.RepeatVector(self.prediction_horizon))(x)
        x = layers.TimeDistributed(layers.GRU(GRU_layers, return_sequences=True))(x)

        # 6. Create the prediction head with a Dense layer
        outputs = layers.Dense(self.targets)(x)
        model = keras.Model(inputs=inputs, outputs=outputs)

        return model

    def build_CNN_model (self, dilated_Conv_layers=32):

        # 0. Inputs
        inputs = keras.Input(shape=(self.n_zones, self.lookback_horizon, self.features))

        # 1.0. First convolution
        x = layers.TimeDistributed(layers.Conv1D(dilated_Conv_layers, kernel_size=5, padding="causal", activation="relu"))(inputs)
        # 1.1. Second convolution (dilated)
        x = layers.TimeDistributed(layers.Conv1D(dilated_Conv_layers,kernel_size=5, dilation_rate=2, padding="causal", activation="relu"))(x)
        # 2. Pooling (necessary after a Conv1D)
        x = layers.TimeDistributed(layers.GlobalAveragePooling1D())(x)

        # 3. Spatial Mixing
        x = layers.Permute((2, 1))(x)
        # 4. Dense Layer to understand relation among bidding zones
        x = layers.Dense(self.n_zones, activation="relu")(x)
        # 4.1. Permute back to the shape as before spatial Mixing
        x = layers.Permute((2, 1))(x)

        # 5. Forecast with a "regression" layer
        x = layers.TimeDistributed(layers.Dense(self.prediction_horizon * self.targets))(x)
        # 6. Reshape in the prediction dimension
        outputs = layers.TimeDistributed(layers.Reshape((self.prediction_horizon, self.targets)))(x)

        model = keras.Model(inputs, outputs)

        return model

