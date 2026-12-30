from src.neural_networks.one_hidden_layer_neural_network import OneHiddenLayerNeuralNetwork
from src.game.players.neural_network_player import NeuralNetworkPlayer
from src.analysis.analysis import Analysis
from src.enums.play_option import PlayOption
import numpy as np

with open('weights.txt', 'r') as file:
    weights = np.array([float(line.strip()) for line in file.readlines()])

neural_network = OneHiddenLayerNeuralNetwork(9, 18, 9)
neural_network.set_weights(weights)

neural_network_player = NeuralNetworkPlayer('AI', PlayOption.X, neural_network)

analysis = Analysis(neural_network_player)

print('\nResults by opponent and by who starts')
print(analysis.results_table().to_string(index = False))

print('\nTactics over every legal state where it is the AI turn')
print(analysis.tactics_table().to_string(index = False))

print('\nResults by opponent error probability')
print(analysis.difficulty_table().to_string(index = False))
