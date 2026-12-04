import cv2
import os
import time
import csv
import numpy as np
import tensorflow as tf

# ----------------------------
# Paths
# ----------------------------
image_folder = r"C:\Users\Dell\Desktop\6th SEM\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_frames"
model_path = "efficientdet_lite0.tflite"
csv_file = "efficientdet_ucsd_metadata.csv"

# ----------------------------
# Load TFLite model
# ----------------------------
interpreter = tf.lite.Interpreter(model_path=model_path)
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

print("EfficientDet Lite model loaded\n")

# ----------------------------
# Metrics
# ----------------------------
total_people = 0
total_time = 0
high_risk_count = 0
medium_risk_count = 0
low_risk_count = 0

files = os.listdir(image_folder)
num_images = 1000
files = files[:num_images]

# ----------------------------
# CSV setup
# ----------------------------
with open(csv_file, mode='w', newline='') as file:
    writer = csv.writer(file)

    writer.writerow([
        "image_name",
        "person_count",
        "risk_score",
        "risk_level",
        "fps",
        "latency_sec"
    ])

    # ----------------------------
    # Loop images
    # ----------------------------
    for idx, img_name in enumerate(files, start=1):

        img_path = os.path.join(image_folder, img_name)
        image = cv2.imread(img_path)

        if image is None:
            continue

        # Resize for model (EfficientDet uses 320x320)
        input_image = cv2.resize(image, (320, 320))
        input_image = np.expand_dims(input_image, axis=0)
        input_image = (np.float32(input_image) / 255.0)

        # ----------------------------
        # Inference
        # ----------------------------
        start = time.time()

        interpreter.set_tensor(input_details[0]['index'], input_image)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])
        classes = interpreter.get_tensor(output_details[1]['index'])
        scores = interpreter.get_tensor(output_details[2]['index'])

        end = time.time()

        inference_time = end - start
        fps = 1 / inference_time if inference_time > 0 else 0

        # ----------------------------
        # Count people (COCO class = 0)
        # ----------------------------
        person_count = 0

        for i in range(len(scores[0])):
            if scores[0][i] > 0.3:
                if int(classes[0][i]) == 0:
                    person_count += 1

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
        # Write CSV
        # ----------------------------
        writer.writerow([
            img_name,
            person_count,
            risk_score,
            risk_level,
            round(fps, 2),
            round(inference_time, 3)
        ])

        if idx % 100 == 0:
            print(f"Processed {idx} images")

# ----------------------------
# Final metrics
# ----------------------------
avg_people = total_people / num_images
avg_time = total_time / num_images
avg_fps = 1 / avg_time if avg_time > 0 else 0

print("\n========== EfficientDet REPORT ==========")
print("Images processed:", num_images)
print("Average people detected:", round(avg_people, 2))
print("Average inference time:", round(avg_time, 3))
print("Average FPS:", round(avg_fps, 2))
print("Low risk:", low_risk_count)
print("Medium risk:", medium_risk_count)
print("High risk:", high_risk_count)
print("========================================")

print("\nMetadata saved to:", csv_file)