# Decentralized Edge-IoT Crowd Risk Network with SDN-Controlled Energy-Aware Routing

## 1. Project Overview

This project presents a decentralized Edge-IoT framework for real-time crowd monitoring and risk-aware network management.

The system uses a Raspberry Pi 4B with a camera to perform edge-based crowd analysis. Instead of continuously transmitting raw video, the edge device generates compact metadata containing crowd information, such as the detected people count and risk level.

The metadata is transmitted using MQTT to a Mosquitto broker. A Ryu Software-Defined Networking (SDN) controller processes the incoming alerts and controls traffic forwarding in a five-switch Mininet network through OpenFlow.

The primary objective is to combine lightweight edge intelligence with dynamic, risk-aware network routing.

## 2. System Architecture

The project consists of the following components:

### Edge Processing
- Raspberry Pi 4B with camera module.
- Live frame acquisition and crowd analysis.
- Lightweight model evaluation for edge deployment.
- Generation of crowd metadata, including people count and risk information.

### MQTT Communication
- Mosquitto MQTT broker.
- Metadata transmission using the MQTT protocol.
- MQTT topic: `crowd/alerts`.

### SDN Controller
- Ryu SDN controller.
- Receives and processes crowd-risk alerts.
- Selects routing policies according to the risk category.
- Communicates with network switches using OpenFlow.

### Network Simulation
- Mininet-based five-switch topology.
- Open vSwitch switches.
- Dynamic traffic forwarding through SDN-controlled flow rules.

## 3. Risk-Based Routing Strategy

The system uses three routing policies:

| Crowd Risk | Routing Policy |
|---|---|
| HIGH | FAST path |
| MEDIUM | BALANCED path |
| LOW | ENERGY-AWARE path |

The Ryu controller uses the incoming crowd-risk information to select the corresponding routing policy and update forwarding rules.

## 4. Lightweight Model Testing

Multiple lightweight detection approaches and model configurations were explored using two separate datasets.

### A. UCSD Pedestrian Dataset

The UCSD experiments include the following model-testing files and supporting artifacts:

- EfficientDet-Lite
- HOG Detection
- MobileNetV2
- MobileNetSSD
- YOLOv5
- YOLOv8

Supporting files include Python scripts, model weights, configuration files and CSV-based metadata/results.

**Directory:**
`Light Weight model testing/UCSD/`

### B. COCO 2017 Dataset

The COCO2017 experiments include model-testing files and configurations related to:

- Haar Cascade
- HOG Detection
- MobileNetSSD
- TensorFlow 2 Detection Zoo
- Tiny YOLO
- YOLO Nano
- YOLOv8 Nano

Supporting files include model weights, configuration files, Python scripts and available evaluation artifacts.

**Directory:**
`Light Weight model testing/COCO2017/`

## 5. Model Evaluation

The model-testing experiments are organized separately according to their respective datasets.

The evaluation workflow focuses on computational efficiency and crowd-analysis performance. Relevant evaluation measures include:

- Frames per second (FPS)
- Inference time
- People-count estimation
- Detection performance
- Crowd-risk metadata generation

Actual performance values should be interpreted using the corresponding experiment scripts and result files.

## 6. Repository Structure

```text
sdn-network/
│
├── Light Weight model testing/
│   │
│   ├── UCSD/
│   │   ├── EfficientDet-Lite files
│   │   ├── HOG files
│   │   ├── MobileNetV2 files
│   │   ├── MobileNetSSD files
│   │   ├── YOLOv5 files
│   │   └── YOLOv8 files
│   │
│   └── COCO2017/
│       ├── Haar Cascade files
│       ├── HOG files
│       ├── MobileNetSSD files
│       ├── TensorFlow Detection Zoo files
│       ├── Tiny YOLO files
│       ├── YOLO Nano files
│       └── YOLOv8 Nano files
│
├── crowd_controller.py
├── crowd_controller_v2.py
├── fake_camera.py
├── topology.py
└── README.md
```

## 7. Technologies Used

- Python
- Raspberry Pi 4B
- Computer Vision and Lightweight Deep Learning
- MobileNetV2
- YOLO-based models
- HOG and Haar Cascade
- MQTT
- Mosquitto
- Ryu SDN Controller
- Mininet
- OpenFlow
- Open vSwitch

## 8. Dataset Availability

The UCSD Pedestrian and COCO 2017 datasets were used as separate experimental datasets.

The raw datasets are not included in this repository. The repository contains the associated model-testing scripts, selected model artifacts and available results.

Please refer to the original dataset sources and their licensing terms when obtaining or using the datasets.

## 9. Project Objective

The project demonstrates how edge-based crowd analysis and Software-Defined Networking can work together to support decentralized crowd monitoring.

By processing video at the edge and transmitting compact metadata instead of continuous video streams, the proposed framework aims to reduce unnecessary network traffic and enable risk-aware routing decisions.

---

**Project:** Decentralized Edge-IoT Crowd Risk Network with SDN-Controlled Energy-Aware Routing  
**Institution:** Thapar Institute of Engineering and Technology
