
import keras
from keras import layers

N_ZONES = 40
INPUT_STEPS = 192
OUTPUT_STEPS = 96
N_FEATURES = 64
N_TARGETS = 28

class model:
    def __init__(self, n_zones, lookback_horizon, prediction_horizon, features, targets):
        self.n_zones = n_zones
        self.lookback_horizon = lookback_horizon
        self.prediction_horizon = prediction_horizon
        self.features = features
        self.targets = targets
        pass

    def build_model(self):

        inputs = keras.Input(shape=(self.n_zones, self.lookback_horizon, self.features))

        # 1. Temporal encoder - every zone is processed independently
        x = layers.TimeDistributed(layers.LSTM(64))(inputs)

        # 2. Spatial mixing - Put the zones on last dimension
        x = layers.Permute((2, 1))(x)

        # 3. Dense layer (FF layer) applied on each bidding zone to learn the relation
        x = layers.Dense(self.n_zones, activation="relu")(x)

        # 4. re-create the structure: (batch, bz, features) with a Permute Layer
        x = layers.Permute((2, 1))(x)

        # 5. Temporal decoder - Adapt to the prediction head
        x = layers.TimeDistributed(layers.RepeatVector(self.prediction_horizon))(x)
        x = layers.TimeDistributed(layers.GRU(64,return_sequences=True))(x)

        # 6. Create the prediction head with a Dense layer
        outputs = layers.Dense(self.targets)(x)
        model = keras.Model(inputs=inputs, outputs=outputs)

        return model