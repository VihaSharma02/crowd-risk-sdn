import cv2
import os
import csv

# ============================================================
# 1. DATASET PATH
# ============================================================
image_folder = r"C:\Users\Dell\Desktop\Projects\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_frames"


# ============================================================
# 2. MODEL PATHS
# ============================================================
model_path = r"C:\Users\Dell\Desktop\Projects\Capstone\SDN simulation testing\archive (1)\ucsdpeds\MobileNetSSD_deploy.caffemodel"

config_path = r"C:\Users\Dell\Desktop\Projects\Capstone\SDN simulation testing\archive (1)\ucsdpeds\MobileNetSSD_deploy.prototxt"


# ============================================================
# 3. OUTPUT CSV FILE
# ============================================================
csv_file = "ucsd_people_risk1.csv"


# ============================================================
# 4. CHECK DATASET FOLDER
# ============================================================
if not os.path.exists(image_folder):
    print("ERROR: Dataset folder does not exist!")
    print(image_folder)
    exit()

print("Dataset folder found.")


# ============================================================
# 5. CHECK MODEL FILES
# ============================================================
if not os.path.exists(model_path):
    print("ERROR: Caffe model file not found!")
    print(model_path)
    exit()

if not os.path.exists(config_path):
    print("ERROR: Prototxt file not found!")
    print(config_path)
    exit()

print("Model files found.")


# ============================================================
# 6. LOAD MOBILE-NET SSD MODEL
# ============================================================
try:
    net = cv2.dnn.readNetFromCaffe(
        config_path,
        model_path
    )

    print("MobileNet-SSD model loaded successfully.\n")

except Exception as e:
    print("ERROR while loading MobileNet-SSD model:")
    print(e)
    exit()


# ============================================================
# 7. CLASS LABELS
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
# 8. GET IMAGE FILES
# ============================================================
all_files = os.listdir(image_folder)

# Only process actual image files
image_extensions = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tif",
    ".tiff"
)

files = [
    file_name
    for file_name in all_files
    if file_name.lower().endswith(image_extensions)
]

# Sort files so that processing order is consistent
files.sort()


# ============================================================
# 9. LIMIT NUMBER OF IMAGES
# ============================================================
num_images = 1500

files = files[:num_images]

print("Total images selected:", len(files))
print()


# ============================================================
# 10. CREATE CSV FILE
# ============================================================
try:

    with open(
        csv_file,
        mode="w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        # ----------------------------------------------------
        # CSV HEADER
        # ----------------------------------------------------
        writer.writerow(
            [
                "image_name",
                "person_count",
                "risk_score",
                "risk_level"
            ]
        )

        # ====================================================
        # 11. PROCESS EACH IMAGE
        # ====================================================
        for index, img_name in enumerate(files, start=1):

            # ------------------------------------------------
            # Image path
            # ------------------------------------------------
            img_path = os.path.join(
                image_folder,
                img_name
            )

            # ------------------------------------------------
            # Read image
            # ------------------------------------------------
            image = cv2.imread(img_path)

            if image is None:
                print(
                    f"[{index}/{len(files)}] "
                    f"Could not read: {img_name}"
                )
                continue

            # ------------------------------------------------
            # Image enhancement
            # ------------------------------------------------
            image = cv2.convertScaleAbs(
                image,
                alpha=1.3,
                beta=20
            )

            # Resize image
            image = cv2.resize(
                image,
                None,
                fx=1.5,
                fy=1.5
            )

            # ------------------------------------------------
            # Create DNN blob
            # ------------------------------------------------
            blob = cv2.dnn.blobFromImage(
                image,
                scalefactor=0.007843,
                size=(300, 300),
                mean=127.5
            )

            # ------------------------------------------------
            # Run MobileNet-SSD
            # ------------------------------------------------
            net.setInput(blob)

            detections = net.forward()

            # ------------------------------------------------
            # Count people
            # ------------------------------------------------
            person_count = 0

            for i in range(detections.shape[2]):

                confidence = detections[0, 0, i, 2]

                # Detection confidence threshold
                if confidence > 0.30:

                    class_id = int(
                        detections[0, 0, i, 1]
                    )

                    # Safety check for class ID
                    if (
                        class_id >= 0
                        and class_id < len(CLASSES)
                    ):

                        if CLASSES[class_id] == "person":
                            person_count += 1

            # =================================================
            # 12. RISK CALCULATION
            # =================================================

            if person_count <= 3:

                risk_level = "LOW"
                risk_score = 0.3

            elif person_count <= 7:

                risk_level = "MEDIUM"
                risk_score = 0.6

            else:

                risk_level = "HIGH"
                risk_score = 0.9

            # =================================================
            # 13. WRITE RESULT TO CSV
            # =================================================

            writer.writerow(
                [
                    img_name,
                    person_count,
                    risk_score,
                    risk_level
                ]
            )

            # ------------------------------------------------
            # Print progress
            # ------------------------------------------------
            print(
                f"[{index}/{len(files)}] "
                f"{img_name} | "
                f"People: {person_count} | "
                f"Risk: {risk_level} ({risk_score})"
            )


    # ========================================================
    # 14. COMPLETION MESSAGE
    # ========================================================

    print("\n========================================")
    print("CSV FILE CREATED SUCCESSFULLY")
    print("========================================")
    print("File:", csv_file)
    print("Images processed:", len(files))


except Exception as e:

    print("\n========================================")
    print("ERROR WHILE PROCESSING DATA")
    print("========================================")
    print(type(e).__name__, ":", e)