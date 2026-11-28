import math
import re

# ============================================================
# AURA ENVIRONMENT DESCRIPTION ENGINE
# ============================================================

def clean_object_name(name):
    """Make detector object names sound natural."""
    if not name:
        return "obstacle"

    clean = str(name).strip().replace("_", " ")
    if re.match(r"^(object|class)\s*\d+$", clean.lower()):
        return "obstacle"
    return clean


def with_article(name):
    """Add appropriate indefinite article ('a' or 'an') before an object name."""
    if not name:
        return "an obstacle"
    clean = str(name).strip()
    first_char = clean[0].lower() if clean else ""
    article = "an" if first_char in "aeiou" else "a"
    return f"{article} {clean}"


def distance_phrase(distance):
    """Convert distance into natural speech."""

    if distance is None:
        return ""

    try:
        dist_val = float(distance)
        if math.isnan(dist_val) or math.isinf(dist_val) or dist_val <= 0:
            return "nearby"
        distance = dist_val
    except (ValueError, TypeError):
        return "nearby"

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


def extract_object_fields(obj):
    """Normalize object dictionary fields across pipeline and event formats."""
    raw_name = obj.get("class_name") or obj.get("object") or "object"
    name = clean_object_name(raw_name)
    distance = obj.get("distance")
    if distance is not None:
        try:
            d = float(distance)
            if math.isnan(d) or math.isinf(d) or d <= 0:
                distance = None
            else:
                distance = d
        except (ValueError, TypeError):
            distance = None

    position = str(obj.get("position") or "CENTER").upper()
    movement = str(obj.get("movement") or "STABLE").upper()
    safety = str(obj.get("risk") or obj.get("safety") or "SAFE").upper()
    track_id = obj.get("id") or obj.get("track_id")
    return name, distance, position, movement, safety, track_id


def describe_object(obj):
    """Create one natural sentence fragment."""
    name, distance, position, movement, safety, track_id = extract_object_fields(obj)
    location = position_phrase(position)
    art_name = with_article(name)

    # --------------------------------------------------------
    # SAFETY FIRST
    # --------------------------------------------------------
    if safety in ("DANGER", "HIGH"):
        if distance is not None:
            return f"{art_name} is very close at approximately {distance:.1f} metres {location}"
        return f"{art_name} is very close {location}"

    if safety == "CAUTION":
        if movement == "APPROACHING":
            if distance is not None:
                return f"{art_name} is approaching {location} at {distance:.1f} metres"
            return f"{art_name} is approaching from {position.lower()}"
        return f"{art_name} is nearby {location}"

    # --------------------------------------------------------
    # NORMAL OBJECT
    # --------------------------------------------------------
    if distance is not None:
        distance_text = distance_phrase(distance)
        return f"{art_name} {distance_text} {location}"

    return f"{art_name} {location}"


def describe_nearby(objects, max_distance=2.0):
    """Describe objects within close proximity."""
    if not objects:
        return "No objects are currently detected nearby."

    nearby = []
    for obj in objects:
        if not obj:
            continue
        dist = obj.get("distance")
        if dist is not None:
            try:
                if float(dist) <= max_distance:
                    nearby.append(obj)
            except (ValueError, TypeError):
                pass

    if not nearby:
        return f"No objects detected within {max_distance:.1f} metres."

    return describe_scene(nearby)


def describe_approaching(objects):
    """Describe objects actively approaching the user."""
    if not objects:
        return "Nothing is currently approaching you."

    approaching = [
        obj for obj in objects
        if obj and str(obj.get("movement", "")).upper() == "APPROACHING"
    ]

    if not approaching:
        return "No approaching objects detected. Path appears stable."

    return describe_scene(approaching)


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
        if extract_object_fields(obj)[4] in ("DANGER", "HIGH")
    ]
    caution = [
        obj for obj in valid_objects
        if extract_object_fields(obj)[4] == "CAUTION"
    ]
    normal = [
        obj for obj in valid_objects
        if extract_object_fields(obj)[4] not in ("DANGER", "HIGH", "CAUTION")
    ]

    # Safety objects first
    ordered = danger + caution + normal

    # --------------------------------------------------------
    # Avoid duplicate descriptions
    # --------------------------------------------------------
    seen = set()
    descriptions = []

    for obj in ordered:
        name, dist, pos, mov, safety, tid = extract_object_fields(obj)
        key = (name, pos)
        if key in seen:
            continue
        seen.add(key)
        descriptions.append(describe_object(obj))
        # Limit to 3 most important items for concise speech
        if len(descriptions) >= 3:
            break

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
