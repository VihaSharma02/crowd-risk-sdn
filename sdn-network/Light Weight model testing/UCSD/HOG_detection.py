import cv2
import os
import time
import csv
from datetime import datetime

# ----------------------------
# Dataset Path (YOUR FOLDER)
# ----------------------------
image_folder = r"C:\Users\Dell\Desktop\6th SEM\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_frames"

# ----------------------------
# Output CSV
# ----------------------------
csv_file = "hog_ucsd_metadata.csv"

# ----------------------------
# Initialize HOG
# ----------------------------
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

print("HOG model loaded\n")

# ----------------------------
# Metrics variables
# ----------------------------
total_people = 0
total_time = 0
high_risk_count = 0
medium_risk_count = 0
low_risk_count = 0

files = os.listdir(image_folder)

# 👉 LIMIT if needed
num_images = 1000

files = files[:num_images]

# ----------------------------
# Create CSV
# ----------------------------
with open(csv_file, mode='w', newline='') as file:
    writer = csv.writer(file)

    # Header
    writer.writerow([
        "image_name",
        "person_count",
        "risk_score",
        "risk_level",
        "fps",
        "latency_sec"
    ])

    # ----------------------------
    # Process images
    # ----------------------------
    for idx, img_name in enumerate(files, start=1):

        img_path = os.path.join(image_folder, img_name)
        image = cv2.imread(img_path)

        if image is None:
            continue

        image = cv2.resize(image, (640, 480))

        # ----------------------------
        # Inference
        # ----------------------------
        start = time.time()

        boxes, weights = hog.detectMultiScale(
            image,
            winStride=(8, 8),
            padding=(8, 8),
            scale=1.05
        )

        end = time.time()

        inference_time = end - start
        fps = 1 / inference_time if inference_time > 0 else 0

        person_count = len(boxes)

        total_people += person_count
        total_time += inference_time

        # ----------------------------
        # Risk classification
        # ----------------------------
        if person_count <= 3:
            risk_level = "LOW"
            risk_score = 0.3
            low_risk_count += 1

        elif person_count <= 7:
            risk_level = "MEDIUM"
            risk_score = 0.6
            medium_risk_count += 1

        else:
            risk_level = "HIGH"
            risk_score = 0.9
            high_risk_count += 1

        # ----------------------------
        # Write metadata to CSV
        # ----------------------------
        writer.writerow([
            img_name,
            person_count,
            risk_score,
            risk_level,
            round(fps, 2),
            round(inference_time, 3)
        ])

        # Progress
        if idx % 100 == 0:
            print(f"Processed {idx} images")

# ----------------------------
# Final metrics
# ----------------------------
avg_people = total_people / num_images
avg_time = total_time / num_images
avg_fps = 1 / avg_time if avg_time > 0 else 0

print("\n========== FINAL HOG UCSD REPORT ==========")
print("Images processed:", num_images)
print("Average people detected:", round(avg_people, 2))
print("Average inference time:", round(avg_time, 3))
print("Average FPS:", round(avg_fps, 2))
print("Low risk:", low_risk_count)
print("Medium risk:", medium_risk_count)
print("High risk:", high_risk_count)
print("===========================================")

print("\nMetadata saved to:", csv_file)