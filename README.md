# Auto Tic-Tac-Toe

A command-line Tic-Tac-Toe in Python where humans and different AI players can face each other. It includes a perfect player based on **Minimax** and a **neural network trained with a Genetic Algorithm (GA)**, plus a few simpler opponents (random and "distracted") that are useful for testing and for training.

## Table of contents

- [The game](#the-game)
- [Players](#players)
- [Approaches](#approaches)
  - [Minimax](#minimax)
  - [Neural network trained with a Genetic Algorithm](#neural-network-trained-with-a-genetic-algorithm)
- [Requirements](#requirements)
- [Installation](#installation)
- [Playing a game](#playing-a-game)
  - [Choosing who plays against whom](#choosing-who-plays-against-whom)
  - [Game settings](#game-settings)
- [Training the neural network](#training-the-neural-network)
- [Project structure](#project-structure)

## The game

Tic-Tac-Toe is played by two players, **X** and **O**, on a 3x3 board. Players take turns placing their symbol on an empty cell. The first player to get three of their symbols in a row (horizontally, vertically or diagonally) wins. If all nine cells are filled and nobody has a line, the game is a draw.

Tic-Tac-Toe is a solved game: if both players play perfectly, every game ends in a draw. This makes it a good playground for AI, because there is a clear reference for what "perfect play" means.

In this project the board is printed in the terminal, and rows and columns are numbered from `0` to `2`:

```
    0   1   2
  ┌───┬───┬───┐
0 │ X │   │   │
  ├───┼───┼───┤
1 │   │ O │   │
  ├───┼───┼───┤
2 │   │   │ X │
  └───┴───┴───┘
```

A human player chooses a move by typing the row and the column separated by a space, for example `1 2`.

## Players

Every player has a name and a symbol (`X` or `O`). The available players are:

| Player | Description |
| --- | --- |
| `HumanPlayer` | Reads the move from the keyboard (`row col`). |
| `RandomPlayer` | Plays a random empty cell. |
| `MiniMaxPlayer` | Perfect player that runs the Minimax search on every move. |
| `TablePlayer` | Perfect player that looks up its move in a precomputed table of optimal moves. |
| `DistractedPlayer` | Plays like `TablePlayer`, but with a configurable probability of making a random move instead. |
| `NeuralNetworkPlayer` | Chooses its move with a neural network, usually the one trained by the Genetic Algorithm. |

## Approaches

### Minimax

Minimax is a search algorithm for two-player, zero-sum games. It explores the tree of all possible moves until the end of the game and scores each final position from the point of view of the player who is searching: **+1** for a win, **0** for a draw and **-1** for a loss. On its own turns the player picks the move with the highest score (maximize); on the opponent's turns it assumes the opponent picks the move with the lowest score (minimize). Because the Tic-Tac-Toe tree is small, the search can go all the way to the end of the game, so the resulting player never loses.

The project has two implementations of this idea:

- **`MiniMaxPlayer`** runs the full Minimax search from the current board every time it has to move. When several moves have the same best score, it breaks the tie randomly.
- **`TablePlayer`** solves the game once, when the player is created. It uses negamax (a compact form of Minimax) with memoization to visit every reachable board, for both symbols, and stores **all** optimal moves of each position in a table. During the game, choosing a move is just a lookup followed by a random choice among the optimal moves. This makes it much faster than `MiniMaxPlayer`, which is why it is the opponent used while training the neural network.

Both players choose a random cell when they make the first move of the game on an empty board, so games are not always the same.

### Neural network trained with a Genetic Algorithm

`NeuralNetworkPlayer` uses a small feed-forward neural network to choose its moves:

- **Input (9 neurons):** one per cell, with `1` for the player's own symbol, `-1` for the opponent's symbol and `0` for an empty cell.
- **Hidden layer (18 neurons):** ReLU activation.
- **Output (9 neurons):** one score per cell. The player plays the empty cell with the highest score.

The network has 351 parameters (weights and biases). Instead of training it with backpropagation, the project uses a **Genetic Algorithm**, which treats each network as an individual whose "genes" are its 351 parameters, flattened into a single vector:

1. **Initial population:** 100 individuals with random weights and zero biases.
2. **Fitness:** each individual plays 30 games against a `DistractedPlayer`, alternating who starts. Wins, draws and losses earn points, and the total is normalized by the maximum possible score.
3. **Elitism:** the 5 best individuals are copied unchanged to the next generation.
4. **Selection:** parents are chosen by tournament (5 candidates, the fittest wins). The first parent always comes from the elite and the second from the whole population.
5. **Crossover:** uniform crossover; each gene is taken from the elite parent with 70% probability and from the other parent otherwise.
6. **Mutation:** each gene has a 10% chance of receiving Gaussian noise (mean 0, standard deviation 1).

Training follows a **curriculum**: the opponent starts fully random (error probability 1.0) and becomes harder as the population improves. Whenever the average fitness of the elite reaches 0.8, the opponent's error probability drops by 0.1. The scoring also becomes stricter as the opponent gets stronger:

| Opponent error probability | Win | Draw | Loss |
| --- | --- | --- | --- |
| 1.0 to 0.5 | 3 | 1 | 0 |
| 0.4 to 0.3 | 3 | 2 | 0 |
| 0.2 to 0.1 | 3 | 3 | -10 |

Training stops when the population masters the opponent with error probability 0.1, or after 10 minutes, whichever comes first. The best individual of the final population is saved as the trained network.

## Requirements

- Python 3.11 or newer (the project was developed with Python 3.12)
- The packages listed in `requirements.txt`: `numpy`, `pandas`, `python-dateutil` and `six`

## Installation

Clone the repository:

```bash
git clone https://github.com/filipegomessouza/auto-tic-tac-toe.git
```

```bash
cd auto-tic-tac-toe
```

Create and activate a virtual environment (optional, but recommended):

```bash
python3 -m venv venv
```

```bash
source venv/bin/activate
```

On Windows, activate it with `venv\Scripts\activate` instead.

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Playing a game

Run the commands from the root of the repository:

```bash
python main.py
```

By default, `main.py` loads the pre-trained network from `weights.txt` and starts a game between `TablePlayer` (O, who moves first) and the neural network player, called `AI` (X). The moves of the last game are saved to `history.txt`.

### Choosing who plays against whom

The match is defined by the call to `game.run(...)` at the end of `main.py`:

```python
game.run(
    config.TABLE_PLAYER_O,  # first player: makes the first move
    best_player,            # second player
)
```

The **first** argument is the player who moves first. The two players must use different symbols, otherwise the game raises `PlayersWithEqualPlayOptionException`.

`config.py` already creates one instance of each player for each symbol:

| Symbol X | Symbol O |
| --- | --- |
| `config.HUMAN_PLAYER_X` | `config.HUMAN_PLAYER_O` |
| `config.RANDOM_PLAYER_X` | `config.RANDOM_PLAYER_O` |
| `config.MINI_MAX_PLAYER_X` | `config.MINI_MAX_PLAYER_O` |
| `config.TABLE_PLAYER_X` | `config.TABLE_PLAYER_O` |
| `config.DISTRACTED_PLAYER_X` | `config.DISTRACTED_PLAYER_O` |
| `config.NEURAL_NETWORK_PLAYER_X` | `config.NEURAL_NETWORK_PLAYER_O` |

`best_player` in `main.py` is the trained neural network (symbol X). The `NEURAL_NETWORK_PLAYER_*` instances in `config.py` use an untrained network with random weights.

Some examples:

```python
# You (O) against the trained neural network (X); you move first
game.run(config.HUMAN_PLAYER_O, best_player)

# Minimax (X) against you (O); Minimax moves first
game.run(config.MINI_MAX_PLAYER_X, config.HUMAN_PLAYER_O)

# Two humans on the same keyboard
game.run(config.HUMAN_PLAYER_X, config.HUMAN_PLAYER_O)

# Trained neural network (X) against a random player (O)
game.run(best_player, config.RANDOM_PLAYER_O)
```

### Game settings

The following values at the top of `config.py` control how games are shown and how some players behave:

| Setting | Default | Description |
| --- | --- | --- |
| `SHOULD_RENDER` | `True` | Clears the terminal and prints the board after every move. |
| `TIME_TO_WAIT_AFTER_PLAYING_MOVE_IN_SECONDS` | `None` | Pause after each move of an AI player, which makes AI-vs-AI games easier to follow. `None` means no pause. |
| `ERROR_PROBABILITY_FOR_DISTRACTED_PLAYER` | `0.0` | Probability, from `0.0` to `1.0`, that `DistractedPlayer` makes a random move instead of an optimal one. |

## Training the neural network

The repository already includes a trained network in `weights.txt`, so you can play against it without training. To train a new one, run:

```bash
python train.py
```

> **Warning:** `train.py` overwrites `weights.txt`. Back it up first if you want to keep the current pre-trained weights.

Training takes up to 10 minutes. Every 100 generations it prints the best and average fitness of the elite and the current error probability of the opponent, and it also reports each time the opponent becomes harder. When it finishes, the best network is written to `weights.txt` (one parameter per line), and `main.py` uses it from then on.

The Genetic Algorithm parameters are class constants at the top of `GeneticAlgorithm` in `src/algorithms/genetic_algorithm.py`:

| Constant | Default | Description |
| --- | --- | --- |
| `POPULATION_SIZE` | `100` | Number of individuals in each generation. |
| `ELITE_SIZE` | `5` | Best individuals copied unchanged to the next generation. |
| `TOURNAMENT_SIZE` | `5` | Candidates in each tournament selection. |
| `MUTATION_RATE` | `0.1` | Probability of mutating each gene. |
| `MUTATION_MEAN` | `0` | Mean of the Gaussian mutation noise. |
| `MUTATION_SIGMA` | `1` | Standard deviation of the Gaussian mutation noise. |
| `GAMES_TO_EVAL_INDIVIDUAL` | `30` | Games played to compute the fitness of each individual. |
| `WIN_POINTS`, `DRAW_POINTS`, `LOSS_POINTS` | `3`, `1`, `0` | Initial points per result (draw and loss points change during the curriculum). |
| `INITIAL_ERROR_PROBABILITY` | `1` | Error probability of the opponent at the start of training. |
| `CHANGE_STEP_RATE` | `0.8` | Average elite fitness needed to make the opponent harder. |
| `MAX_TIME_IN_SECONDS` | `600` | Time limit for training. |

## Project structure

```
.
├── main.py                  # Plays a game (edit it to choose the players)
├── train.py                 # Trains the neural network with the Genetic Algorithm
├── config.py                # Game settings and ready-to-use player instances
├── weights.txt              # Pre-trained neural network weights
├── requirements.txt
└── src/
    ├── algorithms/          # Genetic Algorithm
    ├── enums/               # Player symbols (X/O) and game results
    ├── exceptions/          # Board and game exceptions
    ├── game/
    │   ├── board.py         # Board state, move validation and result checking
    │   ├── tic_tac_toe_game.py  # Game loop, rendering and move history
    │   └── players/         # All player implementations
    ├── neural_networks/     # Neural network with one hidden layer
    └── utils/
```
