from core.event_engine import CoreEventEngine


def print_event(event):
    if event:
        print("\n🚨 EVENT GENERATED")
        print(event)
    else:
        print("No event")


engine = CoreEventEngine(
    cooldown=0,
    reset_confirmations=5
)

track_id = 1
class_name = "person"
direction = "CENTER"


print("\n==============================")
print("TEST 1: STABLE PERSON")
print("==============================")

event = engine.process(
    track_id,
    class_name,
    direction,
    "STABLE",
    "HIGH"
)

print_event(event)


print("\n==============================")
print("TEST 2: PERSON APPROACHING")
print("==============================")

event = engine.process(
    track_id,
    class_name,
    direction,
    "APPROACHING",
    "HIGH"
)

print_event(event)


print("\n==============================")
print("TEST 3: STILL APPROACHING")
print("==============================")

event = engine.process(
    track_id,
    class_name,
    direction,
    "APPROACHING",
    "HIGH"
)

print_event(event)


print("\n==============================")
print("TEST 4: MOVING AWAY")
print("==============================")

for i in range(5):

    event = engine.process(
        track_id,
        class_name,
        direction,
        "MOVING AWAY",
        "LOW"
    )

    print(
        f"Moving away confirmation: {i + 1}/5"
    )

    print_event(event)


print("\n==============================")
print("TEST 5: APPROACH AGAIN")
print("==============================")

event = engine.process(
    track_id,
    class_name,
    direction,
    "APPROACHING",
    "HIGH"
)

print_event(event)


print("\n==============================")
print("TEST 6: CLOCK")
print("==============================")

event = engine.process(
    track_id=99,
    class_name="clock",
    direction="RIGHT",
    movement="APPROACHING",
    risk_level="HIGH"
)

print_event(event)


print("\n==============================")
print("TEST COMPLETE")
print("==============================")