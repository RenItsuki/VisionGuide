import unittest

from VisionGuideAI.detection.distance import DistanceBand, estimate_distance
from VisionGuideAI.detection.models import Detection
from VisionGuideAI.detection.navigation import GridCell, NavigationEngine, Region, grid_cell_for, region_for


class NavigationTests(unittest.TestCase):
    def detection(self, box=(260, 80, 380, 400), label="person", track_id=1):
        return Detection(box, 0.9, 0, label, track_id)

    def test_regions(self):
        self.assertEqual(region_for(self.detection((0, 0, 100, 100)), 600), Region.LEFT)
        self.assertEqual(region_for(self.detection((250, 0, 350, 100)), 600), Region.CENTER)
        self.assertEqual(region_for(self.detection((500, 0, 600, 100)), 600), Region.RIGHT)

    def test_all_nine_grid_cells(self):
        expected = (
            GridCell.UPPER_LEFT, GridCell.UPPER_MIDDLE, GridCell.UPPER_RIGHT,
            GridCell.MIDDLE_LEFT, GridCell.CENTER, GridCell.MIDDLE_RIGHT,
            GridCell.LOWER_LEFT, GridCell.LOWER_MIDDLE, GridCell.LOWER_RIGHT,
        )
        boxes = [
            (10, 10, 90, 90), (260, 10, 340, 90), (510, 10, 590, 90),
            (10, 160, 90, 240), (260, 160, 340, 240), (510, 160, 590, 240),
            (10, 310, 90, 390), (260, 310, 340, 390), (510, 310, 590, 390),
        ]
        self.assertEqual(tuple(grid_cell_for(self.detection(box), (600, 400)) for box in boxes), expected)

    def test_distance_is_area_based(self):
        self.assertEqual(estimate_distance(self.detection((0, 0, 600, 400)), (600, 400)), DistanceBand.VERY_CLOSE)
        self.assertEqual(estimate_distance(self.detection((0, 0, 30, 30)), (600, 400)), DistanceBand.FAR)

    def test_emergency_and_repeat_suppression(self):
        engine = NavigationEngine(repeat_delay=3)
        detection = self.detection((100, 0, 500, 400))
        first = engine.evaluate([detection], (600, 400), now=10)
        self.assertTrue(first.emergency)
        self.assertTrue(first.message.startswith("Stop!"))
        self.assertIsNone(engine.evaluate([detection], (600, 400), now=10.5))
        self.assertTrue(engine.evaluate([detection], (600, 400), now=11.1).emergency)

    def test_normal_message_is_suppressed_for_three_seconds(self):
        engine = NavigationEngine(repeat_delay=3)
        detection = self.detection((260, 100, 340, 250))
        self.assertIsNotNone(engine.evaluate([detection], (600, 400), now=10))
        self.assertIsNone(engine.evaluate([detection], (600, 400), now=11))
        self.assertIsNotNone(engine.evaluate([detection], (600, 400), now=14))

    def test_motion_is_announced_after_two_moving_frames(self):
        engine = NavigationEngine(repeat_delay=10)
        engine.evaluate([self.detection((260, 100, 340, 250))], (600, 400), now=1)
        self.assertIsNone(engine.evaluate([self.detection((268, 100, 348, 250))], (600, 400), now=1.1))
        guidance = engine.evaluate([self.detection((276, 100, 356, 250))], (600, 400), now=1.2)
        self.assertTrue(guidance.moving)
        self.assertIn("Moving person ahead", guidance.message)
        self.assertIn("Move", guidance.message)


if __name__ == "__main__":
    unittest.main()
