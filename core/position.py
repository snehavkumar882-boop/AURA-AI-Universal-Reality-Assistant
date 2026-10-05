class PositionAnalyzer:
    """
    AURA spatial position analyzer.

    Determines whether a detected object is:
        - LEFT
        - CENTER
        - RIGHT
    """

    def __init__(self, left_ratio=0.35, right_ratio=0.65):
        self.left_ratio = left_ratio
        self.right_ratio = right_ratio

    def get_position(self, bbox, frame_width):
        """
        Determine the horizontal position of an object.

        Args:
            bbox: (x1, y1, x2, y2)
            frame_width: Width of the camera frame.

        Returns:
            LEFT, CENTER, or RIGHT
        """

        x1, y1, x2, y2 = bbox

        center_x = (x1 + x2) / 2

        left_limit = frame_width * self.left_ratio
        right_limit = frame_width * self.right_ratio

        if center_x < left_limit:
            return "LEFT"

        elif center_x > right_limit:
            return "RIGHT"

        return "CENTER"

    def get_position_code(self, position):
        """
        Convert position label into a numerical code
        for the AURA ML risk model.
        """

        position_codes = {
            "LEFT": 0,
            "CENTER": 1,
            "RIGHT": 2
        }

        return position_codes[position]