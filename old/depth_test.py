from transformers import pipeline
from PIL import Image
import matplotlib.pyplot as plt

depth_model = pipeline(
    "depth-estimation",
    model="depth-anything/Depth-Anything-V2-Small-hf"
)

image = Image.open("bus.jpg")

result = depth_model(image)

depth = result["depth"]

plt.figure(figsize=(10, 6))
plt.imshow(depth)
plt.axis("off")
plt.title("AURA - Depth Map")
plt.show()