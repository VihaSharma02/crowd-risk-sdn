import os
import shutil

input_folder = r"C:\Users\Dell\Desktop\6th SEM\Capstone\SDN simulation testing\archive (1)\ucsdpeds\vidf"
output_folder = r"C:\Users\Dell\Desktop\6th SEM\Capstone\SDN simulation testing\archive (1)\ucsdpeds\ucsd_frames"

os.makedirs(output_folder, exist_ok=True)

count = 0

for root, dirs, files in os.walk(input_folder):
    for file in files:
        if file.endswith(".jpg") or file.endswith(".png"):
            src = os.path.join(root, file)
            dst = os.path.join(output_folder, f"frame_{count:05d}.jpg")

            shutil.copy(src, dst)
            count += 1

print("Total frames extracted:", count)