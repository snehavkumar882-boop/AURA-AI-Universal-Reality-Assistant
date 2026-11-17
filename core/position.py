from .config import CENTER_LEFT_RATIO, CENTER_RIGHT_RATIO


class PositionAnalyzer:
    """
    AURA spatial position analyzer.
    Classifies horizontal position into LEFT, CENTER, or RIGHT.
    """

    def __init__(self, left_ratio=CENTER_LEFT_RATIO, right_ratio=CENTER_RIGHT_RATIO):
        self.left_ratio = left_ratio
        self.right_ratio = right_ratio

    def get_position(self, bbox, frame_width):
        """
        Determine the horizontal position of an object.

        Parameters
        ----------
        bbox : tuple
            (x1, y1, x2, y2)
        frame_width : int or float

        Returns
        -------
        str: "LEFT", "CENTER", or "RIGHT"
        """
        if not bbox or frame_width <= 0:
            return "CENTER"

        x1, y1, x2, y2 = bbox
        center_x = (x1 + x2) / 2.0
        rel_x = center_x / float(frame_width)

        if rel_x < self.left_ratio:
            return "LEFT"
        elif rel_x > self.right_ratio:
            return "RIGHT"
        return "CENTER"

    def position_phrase(self, position):
        """
        Convert position into human-friendly speech phrasing.
        """
        pos = str(position).upper()
        if pos == "LEFT":
            return "to your left"
        elif pos == "RIGHT":
            return "to your right"
        return "in front of you"

    def get_position_code(self, position):
        """
        Numerical encoding for ML model compatibility.
        """
        position_codes = {
            "LEFT": 0,
            "CENTER": 1,
            "RIGHT": 2
        }
        return position_codes.get(str(position).upper(), 1)