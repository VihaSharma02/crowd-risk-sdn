from ultralytics import YOLO
import cv2
import os
import time
import csv

# ----------------------------
# Dataset Path (YOUR FOLDER)
# ----------------------------
image_folder = r"C:\Users\Dell\Desktop\6th SEM\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_frames"

# ----------------------------
# Output CSV
# ----------------------------
csv_file = "yolov5_ucsd_metadata.csv"

# ----------------------------
# Load YOLOv5 Nano
# ----------------------------
model = YOLO("yolov5n.pt")

print("YOLOv5 Nano model loaded successfully\n")

# ----------------------------
# Metrics variables
# ----------------------------
total_people = 0
total_time = 0
high_risk_count = 0
medium_risk_count = 0
low_risk_count = 0

files = os.listdir(image_folder)

# 👉 Limit number of images (change if needed)
num_images = 1000
files = files[:num_images]

# ----------------------------
# Create CSV file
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
    # Process each image
    # ----------------------------
    for idx, img_name in enumerate(files, start=1):

        img_path = os.path.join(image_folder, img_name)
        image = cv2.imread(img_path)

        if image is None:
            continue

        # ----------------------------
        # Inference
        # ----------------------------
        start = time.time()

        results = model(image, verbose=False)

        end = time.time()

        inference_time = end - start
        fps = 1 / inference_time if inference_time > 0 else 0

        # ----------------------------
        # Count people
        # ----------------------------
        person_count = 0

        for result in results:
            for box in result.boxes:
                cls = int(box.cls[0])

                if cls == 0:  # COCO class: person
                    person_count += 1

        total_people += person_count
        total_time += inference_time

        # ----------------------------
        # Risk classification
        # ----------------------------
        if person_count <= 10:
            risk_level = "LOW"
            risk_score = 0.3
            low_risk_count += 1

        elif person_count <= 15:
            risk_level = "MEDIUM"
            risk_score = 0.6
            medium_risk_count += 1

        else:
            risk_level = "HIGH"
            risk_score = 0.9
            high_risk_count += 1

        # ----------------------------
        # Save metadata
        # ----------------------------
        writer.writerow([
            img_name,
            person_count,
            risk_score,
            risk_level,
            round(fps, 2),
            round(inference_time, 3)
        ])

        # Progress update
        if idx % 100 == 0:
            print(f"Processed {idx} images")

# ----------------------------
# Final metrics
# ----------------------------
avg_people = total_people / num_images
avg_time = total_time / num_images
avg_fps = 1 / avg_time if avg_time > 0 else 0

print("\n========== YOLOv5 FINAL REPORT ==========")
print("Total images processed:", num_images)
print("Average people detected:", round(avg_people, 2))
print("Average inference time:", round(avg_time, 3), "sec")
print("Average FPS:", round(avg_fps, 2))
print("Low risk images:", low_risk_count)
print("Medium risk images:", medium_risk_count)
print("High risk images:", high_risk_count)
print("========================================")

print("\nMetadata saved in:", csv_file)