from core.event_engine import CoreEventEngine


def test_event_flow_progression():
    engine = CoreEventEngine(
        cooldown=0,
        reset_confirmations=5,
        event_classes={"person"}
    )

    track_id = 1
    class_name = "person"
    direction = "CENTER"

    # TEST 1: STABLE PERSON -> No event
    event1 = engine.process(track_id, class_name, direction, "STABLE", "HIGH")
    assert event1 is None

    # TEST 2: PERSON APPROACHING -> Alert generated
    event2 = engine.process(track_id, class_name, direction, "APPROACHING", "HIGH")
    assert event2 is not None
    assert event2["object"] == "person"
    assert event2["risk"] == "HIGH"

    # TEST 3: STILL APPROACHING -> Deduplicated, no repeated alert
    event3 = engine.process(track_id, class_name, direction, "APPROACHING", "HIGH")
    assert event3 is None

    # TEST 4: MOVING AWAY (needs 5 confirmations to reset)
    for _ in range(5):
        event4 = engine.process(track_id, class_name, direction, "MOVING AWAY", "LOW")
        assert event4 is None

    # TEST 5: APPROACH AGAIN -> Triggers new event after confirmed departure
    event5 = engine.process(track_id, class_name, direction, "APPROACHING", "HIGH")
    assert event5 is not None
    assert event5["risk"] == "HIGH"

    # TEST 6: CLOCK (not in safety event classes) -> Ignored
    event6 = engine.process(
        track_id=99,
        class_name="clock",
        direction="RIGHT",
        movement="APPROACHING",
        risk_level="HIGH"
    )
    assert event6 is None


if __name__ == "__main__":
    test_event_flow_progression()
    print("All event flow progression tests passed successfully!")