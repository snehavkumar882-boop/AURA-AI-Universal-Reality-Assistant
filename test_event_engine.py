from core.event_engine import AuraEventEngine
import time


# ==========================================
# CREATE ENGINE
# ==========================================

engine = AuraEventEngine(
    cooldown=5
)


print("==========================================")
print("AURA EVENT ENGINE TEST")
print("==========================================")


# ==========================================
# TEST 1
# ==========================================

event = engine.process(
    track_id=1,
    class_name="person",
    direction="CENTER",
    movement="APPROACHING",
    risk_level="HIGH"
)


print()
print("TEST 1:")
print(event)


# ==========================================
# TEST 2
# ==========================================
#
# Same event immediately again.
# Should NOT trigger because of cooldown.


event = engine.process(
    track_id=1,
    class_name="person",
    direction="CENTER",
    movement="APPROACHING",
    risk_level="HIGH"
)


print()
print("TEST 2:")
print(event)


# ==========================================
# TEST 3
# ==========================================
#
# Medium risk should not trigger.


event = engine.process(
    track_id=1,
    class_name="person",
    direction="CENTER",
    movement="APPROACHING",
    risk_level="MEDIUM"
)


print()
print("TEST 3:")
print(event)


# ==========================================
# TEST 4
# ==========================================
#
# Moving away + high risk can still technically
# be processed, but the message will reflect
# the movement.


event = engine.process(
    track_id=2,
    class_name="person",
    direction="LEFT",
    movement="MOVING AWAY",
    risk_level="HIGH"
)


print()
print("TEST 4:")
print(event)


print()
print("==========================================")
print("EVENT ENGINE TEST COMPLETE")
print("==========================================")
