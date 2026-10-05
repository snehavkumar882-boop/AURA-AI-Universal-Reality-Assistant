import csv
import os
import statistics
import time

OUTPUT = "validation/datasets/depth_results.csv"

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)

DISTANCES = [
    0.50,
    0.75,
    1.00,
    1.25,
    1.50,
    2.00,
    2.50,
    3.00,
]

SAMPLES_PER_DISTANCE = 10

print("\n==============================================")
print("        AURA METRIC DEPTH VALIDATION")
print("==============================================\n")

print("For each distance:")
print("1. Place a clearly visible object/person.")
print("2. Measure the REAL distance with a tape measure.")
print("3. Keep camera/object stationary.")
print("4. Enter AURA's distance reading 10 times.")
print()

rows = []

for actual in DISTANCES:

    print("\n----------------------------------------------")
    print(f"ACTUAL DISTANCE: {actual:.2f} m")
    print("----------------------------------------------")

    values = []

    for i in range(SAMPLES_PER_DISTANCE):

        while True:
            value = input(
                f"Sample {i + 1}/{SAMPLES_PER_DISTANCE} "
                f"(AURA distance in metres, or 'x' for invalid): "
            ).strip()

            if value.lower() == "x":
                predicted = None
                break

            try:
                predicted = float(value)

                if predicted <= 0:
                    raise ValueError

                break

            except ValueError:
                print("Enter a positive number, e.g. 1.24")

        if predicted is None:
            rows.append({
                "actual_distance_m": actual,
                "predicted_distance_m": "",
                "absolute_error_m": "",
                "relative_error_percent": "",
                "valid": 0,
            })
            continue

        absolute_error = abs(predicted - actual)
        relative_error = (absolute_error / actual) * 100

        values.append(predicted)

        rows.append({
            "actual_distance_m": actual,
            "predicted_distance_m": round(predicted, 4),
            "absolute_error_m": round(absolute_error, 4),
            "relative_error_percent": round(relative_error, 2),
            "valid": 1,
        })

    if values:
        mean_value = statistics.mean(values)
        median_value = statistics.median(values)

        errors = [abs(x - actual) for x in values]

        print("\nRESULT")
        print(f"Actual:       {actual:.2f} m")
        print(f"Mean:         {mean_value:.3f} m")
        print(f"Median:       {median_value:.3f} m")
        print(f"Mean error:   {statistics.mean(errors):.3f} m")
        print(f"Max error:    {max(errors):.3f} m")

# Write CSV
with open(OUTPUT, "w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "actual_distance_m",
            "predicted_distance_m",
            "absolute_error_m",
            "relative_error_percent",
            "valid",
        ],
    )

    writer.writeheader()
    writer.writerows(rows)

print("\n==============================================")
print("DEPTH TEST COMPLETE")
print("==============================================")
print(f"Saved to: {OUTPUT}")
