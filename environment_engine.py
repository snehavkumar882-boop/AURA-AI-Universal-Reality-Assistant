# ============================================================
# AURA ENVIRONMENT DESCRIPTION ENGINE
# ============================================================

def clean_object_name(name):
    """Make detector object names sound natural."""

    if not name:
        return "object"

    return name.replace("_", " ")


def distance_phrase(distance):
    """Convert distance into natural speech."""

    if distance is None:
        return ""

    distance = float(distance)

    if distance < 1:
        return "very close"

    if distance < 1.5:
        return f"{distance:.1f} metres away"

    return f"{distance:.1f} metres away"


def position_phrase(position):
    """Convert AURA position into natural speech."""

    position = str(position).upper()

    if position == "LEFT":
        return "to your left"

    if position == "RIGHT":
        return "to your right"

    if position == "CENTER":
        return "in front of you"

    return "nearby"


def describe_object(obj):
    """Create one natural sentence fragment."""

    name = clean_object_name(
        obj.get("object")
    )

    distance = obj.get(
        "distance"
    )

    position = obj.get(
        "position",
        "CENTER"
    )

    movement = obj.get(
        "movement",
        "STABLE"
    )

    safety = obj.get(
        "safety",
        "SAFE"
    )

    location = position_phrase(
        position
    )

    # --------------------------------------------------------
    # SAFETY FIRST
    # --------------------------------------------------------

    if safety == "DANGER":

        if distance is not None:

            return (
                f"a {name} is very close "
                f"{location}"
            )

        return (
            f"a {name} is very close "
            f"{location}"
        )

    if safety == "CAUTION":

        if movement == "APPROACHING":

            return (
                f"a {name} is approaching "
                f"from {position.lower()}"
            )

        return (
            f"a {name} is nearby "
            f"{location}"
        )

    # --------------------------------------------------------
    # NORMAL OBJECT
    # --------------------------------------------------------

    distance_text = distance_phrase(
        distance
    )

    if distance_text:

        return (
            f"a {name} "
            f"{distance_text} "
            f"{location}"
        )

    return (
        f"a {name} {location}"
    )


def describe_scene(objects):
    """
    Describe the complete current environment.

    Returns one natural sentence.
    """

    if not objects:

        return "I don't currently detect anything around you."

    # --------------------------------------------------------
    # Remove invalid objects
    # --------------------------------------------------------

    valid_objects = []

    for obj in objects:

        if not obj:
            continue

        valid_objects.append(
            obj
        )

    if not valid_objects:

        return "I don't currently detect anything around you."

    # --------------------------------------------------------
    # SAFETY PRIORITY
    # --------------------------------------------------------

    danger = [
        obj for obj in valid_objects
        if obj.get("safety") == "DANGER"
    ]

    caution = [
        obj for obj in valid_objects
        if obj.get("safety") == "CAUTION"
    ]

    normal = [
        obj for obj in valid_objects
        if obj.get("safety") not in (
            "DANGER",
            "CAUTION"
        )
    ]

    # Safety objects first
    ordered = (
        danger
        + caution
        + normal
    )

    # --------------------------------------------------------
    # Avoid duplicate descriptions
    # --------------------------------------------------------

    seen = set()
    descriptions = []

    for obj in ordered:

        key = (
            obj.get("object"),
            obj.get("position"),
            obj.get("track_id")
        )

        if key in seen:
            continue

        seen.add(key)

        descriptions.append(
            describe_object(obj)
        )

    if not descriptions:

        return "I don't currently detect anything around you."

    # --------------------------------------------------------
    # ONE OBJECT
    # --------------------------------------------------------

    if len(descriptions) == 1:

        return (
            "I detect "
            + descriptions[0]
            + "."
        )

    # --------------------------------------------------------
    # TWO OBJECTS
    # --------------------------------------------------------

    if len(descriptions) == 2:

        return (
            "I detect "
            + descriptions[0]
            + " and "
            + descriptions[1]
            + "."
        )

    # --------------------------------------------------------
    # MULTIPLE OBJECTS
    # --------------------------------------------------------

    first = descriptions[:-1]
    last = descriptions[-1]

    return (
        "I detect "
        + ", ".join(first)
        + ", and "
        + last
        + "."
    )


# ============================================================
# DIRECTION FILTERS
# ============================================================

def filter_by_position(objects, position):

    position = position.upper()

    return [
        obj
        for obj in objects
        if str(
            obj.get("position", "")
        ).upper() == position
    ]


def describe_position(objects, position):

    filtered = filter_by_position(
        objects,
        position
    )

    if not filtered:

        if position == "LEFT":
            return "I don't currently detect anything on your left."

        if position == "RIGHT":
            return "I don't currently detect anything on your right."

        if position == "CENTER":
            return "I don't currently detect anything directly ahead."

        return "I don't currently detect anything there."

    return describe_scene(
        filtered
    )


def describe_ahead(objects):

    return describe_position(
        objects,
        "CENTER"
    )


def describe_left(objects):

    return describe_position(
        objects,
        "LEFT"
    )


def describe_right(objects):

    return describe_position(
        objects,
        "RIGHT"
    )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    test_objects = [

        {
            "object": "person",
            "track_id": 1,
            "distance": 1.4,
            "position": "CENTER",
            "movement": "STABLE",
            "safety": "SAFE"
        },

        {
            "object": "chair",
            "track_id": 2,
            "distance": 2.0,
            "position": "RIGHT",
            "movement": "STABLE",
            "safety": "SAFE"
        },

        {
            "object": "laptop",
            "track_id": 3,
            "distance": 0.9,
            "position": "LEFT",
            "movement": "APPROACHING",
            "safety": "CAUTION"
        }
    ]

    print()
    print("AURA ENVIRONMENT TEST")
    print("=" * 50)

    print()
    print("AROUND:")
    print(describe_scene(test_objects))

    print()
    print("AHEAD:")
    print(describe_ahead(test_objects))

    print()
    print("LEFT:")
    print(describe_left(test_objects))

    print()
    print("RIGHT:")
    print(describe_right(test_objects))

    print()
    print("=" * 50)
