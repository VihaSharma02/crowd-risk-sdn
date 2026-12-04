import cv2
import csv
import time
from datetime import datetime
from picamera2 import Picamera2


# ============================================================
# 1. MODEL PATHS
# ============================================================

model_path = "/home/ashima/edge_ai/MobileNetSSD_deploy.caffemodel"

config_path = "/home/ashima/edge_ai/MobileNetSSD_deploy.prototxt"


# ============================================================
# 2. OUTPUT CSV FILE
# ============================================================

csv_file = "/home/ashima/edge_ai/live_people_risk.csv"


# ============================================================
# 3. CLASS LABELS
# ============================================================

CLASSES = [
    "background",
    "aeroplane",
    "bicycle",
    "bird",
    "boat",
    "bottle",
    "bus",
    "car",
    "cat",
    "chair",
    "cow",
    "diningtable",
    "dog",
    "horse",
    "motorbike",
    "person",
    "pottedplant",
    "sheep",
    "sofa",
    "train",
    "tvmonitor"
]


# ============================================================
# 4. LOAD MOBILE-NET SSD MODEL
# ============================================================

print("==============================================")
print("Loading MobileNet-SSD model...")
print("==============================================")

try:

    net = cv2.dnn.readNetFromCaffe(
        config_path,
        model_path
    )

    print("MobileNet-SSD model loaded successfully.")

except Exception as e:

    print("ERROR while loading MobileNet-SSD model:")
    print(e)
    exit(1)


# ============================================================
# 5. INITIALIZE RASPBERRY PI CAMERA
# ============================================================

print()
print("Starting Raspberry Pi camera...")

try:

    picam2 = Picamera2()

    camera_config = picam2.create_video_configuration(
        main={
            "size": (640, 480),
            "format": "RGB888"
        }
    )

    picam2.configure(camera_config)

    picam2.start()

    # Give camera time to initialise
    time.sleep(2)

    print("Camera started successfully.")

except Exception as e:

    print("ERROR while starting camera:")
    print(e)
    exit(1)


# ============================================================
# 6. CREATE CSV FILE
# ============================================================

try:

    csv_file_handle = open(
        csv_file,
        mode="w",
        newline="",
        encoding="utf-8"
    )

    writer = csv.writer(csv_file_handle)

    writer.writerow([
        "timestamp",
        "person_count",
        "risk_score",
        "risk_level",
        "fps",
        "latency_ms"
    ])

except Exception as e:

    print("ERROR while creating CSV file:")
    print(e)

    picam2.stop()

    exit(1)


# ============================================================
# 7. VARIABLES
# ============================================================

frame_count = 0

start_time = time.time()

print()
print("==============================================")
print("LIVE PERSON DETECTION STARTED")
print("==============================================")
print("Camera resolution: 640 x 480")
print("Confidence threshold: 0.30")
print("Press Ctrl+C to stop.")
print()


# ============================================================
# 8. CONTINUOUS CAMERA + MOBILE-NET LOOP
# ============================================================

try:

    while True:

        # ----------------------------------------------------
        # Capture live frame
        # ----------------------------------------------------

        frame = picam2.capture_array()


        # ----------------------------------------------------
        # Convert RGB → BGR for OpenCV
        # ----------------------------------------------------

        frame = cv2.cvtColor(
            frame,
            cv2.COLOR_RGB2BGR
        )


        # ----------------------------------------------------
        # Start inference timer
        # ----------------------------------------------------

        inference_start = time.time()


        # ----------------------------------------------------
        # Create MobileNet input blob
        # ----------------------------------------------------

        blob = cv2.dnn.blobFromImage(
            frame,
            scalefactor=0.007843,
            size=(300, 300),
            mean=127.5
        )


        # ----------------------------------------------------
        # Run MobileNet-SSD
        # ----------------------------------------------------

        net.setInput(blob)

        detections = net.forward()


        # ----------------------------------------------------
        # Calculate inference latency
        # ----------------------------------------------------

        inference_end = time.time()

        latency_ms = (
            inference_end - inference_start
        ) * 1000


        # ----------------------------------------------------
        # Count people
        # ----------------------------------------------------

        person_count = 0

        for i in range(detections.shape[2]):

            confidence = detections[0, 0, i, 2]

            # Only accept detections above 30%
            if confidence > 0.30:

                class_id = int(
                    detections[0, 0, i, 1]
                )

                if (
                    class_id >= 0
                    and class_id < len(CLASSES)
                ):

                    class_name = CLASSES[class_id]

                    if class_name == "person":

                        person_count += 1


        # ====================================================
        # RISK CALCULATION
        # ====================================================

        if person_count <= 3:

            risk_level = "LOW"
            risk_score = 0.3

        elif person_count <= 7:

            risk_level = "MEDIUM"
            risk_score = 0.6

        else:

            risk_level = "HIGH"
            risk_score = 0.9


        # ====================================================
        # FPS CALCULATION
        # ====================================================

        frame_count += 1

        total_elapsed = time.time() - start_time

        if total_elapsed > 0:

            fps = frame_count / total_elapsed

        else:

            fps = 0.0


        # ====================================================
        # TIMESTAMP
        # ====================================================

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S.%f"
        )


        # ====================================================
        # SAVE DATA TO CSV
        # ====================================================

        writer.writerow([
            timestamp,
            person_count,
            risk_score,
            risk_level,
            f"{fps:.2f}",
            f"{latency_ms:.2f}"
        ])

        # Immediately write data to disk
        csv_file_handle.flush()


        # ====================================================
        # PRINT LIVE RESULT
        # ====================================================

        print(
            f"[{timestamp}] "
            f"People: {person_count} | "
            f"Risk: {risk_level} | "
            f"Score: {risk_score:.1f} | "
            f"FPS: {fps:.2f} | "
            f"Latency: {latency_ms:.2f} ms"
        )


# ============================================================
# 9. STOP WITH CTRL+C
# ============================================================

except KeyboardInterrupt:

    print()
    print()
    print("Stopping live detection...")


# ============================================================
# 10. CLEANUP
# ============================================================

finally:

    try:
        picam2.stop()
    except:
        pass

    try:
        csv_file_handle.close()
    except:
        pass

    print()
    print("==============================================")
    print("LIVE DETECTION STOPPED")
    print("==============================================")
    print("CSV file:")
    print(csv_file)
    print()