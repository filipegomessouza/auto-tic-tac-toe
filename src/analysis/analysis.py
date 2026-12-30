from typing import Dict, List, Optional, Tuple
from src.game.board import Board
from src.game.players.player import Player
from src.game.players.neural_network_player import NeuralNetworkPlayer
from src.game.players.table_player import TablePlayer
from src.game.players.random_player import RandomPlayer
from src.game.players.distracted_player import DistractedPlayer
from src.game.tic_tac_toe_game import TicTacToeGame
from src.enums.play_option import PlayOption
import pandas as pd
import numpy as np
import itertools
import random

class Analysis:
    NUMBER_OF_GAMES = 1000
    RANDOM_SEED = 42
    DISTRACTED_ERROR_PROBABILITY = 0.1
    ERROR_PROBABILITY_STEPS = 10

    EMPTY = 0
    AI = 1
    OPPONENT = -1

    AI_FIRST = 'AI first'
    AI_SECOND = 'AI second'

    TAKE_THE_WIN = 'Take the win'
    BLOCK_THE_THREAT = 'Block the threat'

    OPENER = 'Opener'
    RESPONDER = 'Responder'

    LINES = [
        [0, 1, 2],
        [3, 4, 5],
        [6, 7, 8],
        [0, 3, 6],
        [1, 4, 7],
        [2, 5, 8],
        [0, 4, 8],
        [2, 4, 6],
    ]

    def __init__(self, neural_network_player: NeuralNetworkPlayer) -> None:
        self.__validate_weights(neural_network_player.get_weights())

        self.__neural_network_player = neural_network_player
        self.__tic_tac_toe_game = TicTacToeGame(False)

        self.__table_player = TablePlayer('Optimal', PlayOption.O)
        self.__random_player = RandomPlayer('Random', PlayOption.O)
        self.__distracted_player = DistractedPlayer('Distracted', PlayOption.O, self.DISTRACTED_ERROR_PROBABILITY)

    def results_table(self) -> pd.DataFrame:
        opponents = [
            ('Optimal', self.__table_player),
            ('Random', self.__random_player),
            (f'Distracted (p = {self.DISTRACTED_ERROR_PROBABILITY})', self.__distracted_player),
        ]

        rows = []

        for name, opponent in opponents:
            for who_starts, ai_starts in ((self.AI_FIRST, True), (self.AI_SECOND, False)):
                counts = self.__play_games(opponent, ai_starts)

                rows.append({'opponent': name, 'who_starts': who_starts, **self.__summarise_games(counts)})

        return pd.DataFrame(rows)

    def difficulty_table(self) -> pd.DataFrame:
        error_probability_before = self.__distracted_player.error_probability

        rows = []

        for step in range(self.ERROR_PROBABILITY_STEPS + 1):
            # Built from a division instead of np.arange, which would overshoot 1.0 and make
            # set_error_probability raise.
            error_probability = step / self.ERROR_PROBABILITY_STEPS
            self.__distracted_player.set_error_probability(error_probability)

            for who_starts, ai_starts in ((self.AI_FIRST, True), (self.AI_SECOND, False)):
                counts = self.__play_games(self.__distracted_player, ai_starts)

                rows.append({
                    'error_probability': error_probability,
                    'who_starts': who_starts,
                    **self.__summarise_games(counts),
                })

        self.__distracted_player.set_error_probability(error_probability_before)

        return pd.DataFrame(rows)

    # The enumeration below is unweighted: most of these states never come up against a
    # competent opponent, so miss_% is a raw competence score, not an error budget that
    # translates into lost games.
    def tactics_table(self) -> pd.DataFrame:
        tallies: Dict[Tuple[str, str], Dict[str, int]] = {
            (role, tactic): {'states': 0, 'misses': 0}
            for role in (self.OPENER, self.RESPONDER)
            for tactic in (self.TAKE_THE_WIN, self.BLOCK_THE_THREAT)
        }

        for state, role in self.__ai_turn_states():
            winning_cells = self.__winning_cells(state, self.AI)
            blocking_cells = self.__winning_cells(state, self.OPPONENT)

            if winning_cells:
                tactic, expected_cells = self.TAKE_THE_WIN, winning_cells
            elif len(blocking_cells) == 1:
                tactic, expected_cells = self.BLOCK_THE_THREAT, blocking_cells
            else:
                continue

            tally = tallies[(role, tactic)]
            tally['states'] += 1

            if self.__ai_move_index(state) not in expected_cells:
                tally['misses'] += 1

        rows = [
            {
                'role': role,
                'tactic': tactic,
                'states': tally['states'],
                'misses': tally['misses'],
                'miss_%': self.__percentage(tally['misses'], tally['states']),
            }
            for (role, tactic), tally in tallies.items()
        ]

        return pd.DataFrame(rows)

    def __validate_weights(self, weights: np.ndarray) -> None:
        # A non-finite weight makes every output NaN, so NeuralNetworkPlayer finds no best move
        # and returns an invalid position. TicTacToeGame then retries the same deterministic
        # player forever, which hangs the run with no visible board.
        if not np.isfinite(weights).all():
            raise ValueError('Weights must all be finite.')

    def __play_games(self, opponent: Player, ai_starts: bool) -> Dict[str, int]:
        # Seeded per block so both start orders face the same opponent randomness, and asking
        # for the tables in a different order cannot change any number.
        random.seed(self.RANDOM_SEED)

        counts = {'wins': 0, 'draws': 0, 'losses': 0}

        for _ in range(self.NUMBER_OF_GAMES):
            if ai_starts:
                winner_player = self.__tic_tac_toe_game.run(self.__neural_network_player, opponent)
            else:
                winner_player = self.__tic_tac_toe_game.run(opponent, self.__neural_network_player)

            if winner_player is None:
                counts['draws'] += 1
            elif winner_player is self.__neural_network_player:
                counts['wins'] += 1
            else:
                counts['losses'] += 1

        return counts

    def __summarise_games(self, counts: Dict[str, int]) -> Dict[str, float]:
        return {
            'games': self.NUMBER_OF_GAMES,
            'wins': counts['wins'],
            'draws': counts['draws'],
            'losses': counts['losses'],
            'win_%': self.__percentage(counts['wins'], self.NUMBER_OF_GAMES),
            'draw_%': self.__percentage(counts['draws'], self.NUMBER_OF_GAMES),
            'loss_%': self.__percentage(counts['losses'], self.NUMBER_OF_GAMES),
        }

    def __percentage(self, part: int, total: int) -> float:
        if total == 0:
            return 0.0

        return round(100 * part / total, 1)

    def __ai_turn_states(self) -> List[Tuple[Tuple[int, ...], str]]:
        states = []

        for state in itertools.product([self.EMPTY, self.AI, self.OPPONENT], repeat = Board.BOARD_SIZE ** 2):
            role = self.__state_role(state)

            if role is None:
                continue

            if self.EMPTY not in state:
                continue

            if self.__has_line(state, self.AI) or self.__has_line(state, self.OPPONENT):
                continue

            states.append((state, role))

        return states

    def __state_role(self, state: Tuple[int, ...]) -> Optional[str]:
        ai_count = state.count(self.AI)
        opponent_count = state.count(self.OPPONENT)

        if ai_count == opponent_count:
            return self.OPENER

        if opponent_count == ai_count + 1:
            return self.RESPONDER

        return None

    def __has_line(self, state: Tuple[int, ...], value: int) -> bool:
        return any(all(state[cell] == value for cell in line) for line in self.LINES)

    def __winning_cells(self, state: Tuple[int, ...], value: int) -> List[int]:
        cells = []

        for line in self.LINES:
            empty_cells = [cell for cell in line if state[cell] == self.EMPTY]

            if len(empty_cells) == 1 and all(state[cell] == value for cell in line if state[cell] != self.EMPTY):
                cells.append(empty_cells[0])

        return cells

    def __ai_move_index(self, state: Tuple[int, ...]) -> int:
        # Goes through the real play() so the audit follows the same move selection and
        # tie-breaking the network uses in a game.
        i, j = self.__neural_network_player.play(self.__build_board(state))

        return i * Board.BOARD_SIZE + j

    def __build_board(self, state: Tuple[int, ...]) -> Board:
        board = Board()

        for index, value in enumerate(state):
            if value == self.EMPTY:
                continue

            play_option = self.__neural_network_player.play_option

            if value == self.OPPONENT:
                play_option = play_option.opposite()

            board.force_set(play_option, index // Board.BOARD_SIZE, index % Board.BOARD_SIZE)

        return board
