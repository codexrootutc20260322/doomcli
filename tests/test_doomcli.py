import math
import unittest

from doomcli import MAP_LAYOUT, Player, build_frame, cast_ray, handle_input, is_wall


class DoomCliTests(unittest.TestCase):
    def test_is_wall_detects_boundaries(self) -> None:
        self.assertTrue(is_wall(MAP_LAYOUT, 0, 0))
        self.assertTrue(is_wall(MAP_LAYOUT, -1, 2))
        self.assertFalse(is_wall(MAP_LAYOUT, 3.5, 3.5))

    def test_cast_ray_hits_wall_before_max_depth(self) -> None:
        distance = cast_ray(MAP_LAYOUT, 3.5, 3.5, 0.0)
        self.assertGreater(distance, 0.0)
        self.assertLess(distance, 12.0)

    def test_handle_input_moves_player_forward(self) -> None:
        player = Player(x=3.5, y=3.5, angle=0.0)
        keep_running = handle_input(player, ord("w"), 0.5, MAP_LAYOUT)
        self.assertTrue(keep_running)
        self.assertGreater(player.x, 3.5)

    def test_handle_input_turns_player(self) -> None:
        player = Player(x=3.5, y=3.5, angle=0.0)
        handle_input(player, 261, 0.5, MAP_LAYOUT)
        self.assertGreater(player.angle, 0.0)

    def test_build_frame_returns_expected_dimensions(self) -> None:
        frame = build_frame(40, 20, Player(x=3.5, y=3.5, angle=math.pi / 4), MAP_LAYOUT)
        self.assertEqual(len(frame), 20)
        self.assertTrue(all(len(row) == 40 for row in frame))


if __name__ == "__main__":
    unittest.main()
