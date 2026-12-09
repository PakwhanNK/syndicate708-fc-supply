"""Ground truth: hand-verified component inventory (xlsx) matched by hand to master product names."""
import pandas as pd, numpy as np, re
G = pd.read_csv("ground_truth_matched.csv", dtype=str).fillna("")
MAP = {  # inventory product -> master product (manual; exact board only, no near-model proxies)
 "Auterion Skynode S":"Skynode S","Auterion Skynode X":"Skynode X","BrainFPV RADIX 2 HD":"RADIX2HD",
 "mRo Control Zero F7":"mRoControlZeroF7","mRo Pixracer Pro":"mRoPixracerPro | mRoPixracerPro-bdshot",
 "mRo X2.1-777":"mRoX21-777","CUAV V5 nano":"CUAVv5Nano | CUAVv5Nano-bdshot","CUAV V5+":"CUAVv5 | CUAVv5-bdshot",
 "CUAV X7 Pro":"x7pro","DJI A3 Pro":"A3 / A3 Pro flight controller","Diatone Mamba F405 MK2":"mamba-f405-mk2",
 "Holybro Durandal":"Durandal | Durandal-bdshot","Holybro Kakute H7 V2":"KAKUTEH7V2 | KakuteH7v2 | kakuteh7v2",
 "Holybro Pixhawk 4":"Pixhawk4 | Pixhawk4-bdshot","Holybro Pixhawk 5X":"Pixhawk5X","Holybro Pixhawk 6C":"Pixhawk6C | Pixhawk6C-bdshot",
 "Holybro Pixhawk 6X":"Pixhawk6X | Pixhawk6X-ODID | Pixhawk6X-PPPGW | Pixhawk6X-bdshot","MatekSys F405-SE":"MATEKF405SE",
 "MatekSys F722-SE":"MATEKF722SE","SpeedyBee F405 Mini":"SPEEDYBEEF405MINI | SpeedyBeeF405Mini","SpeedyBee F405 V4":"SPEEDYBEEF405V4",
 "SpeedyBee F7 V3":"SPEEDYBEEF7V3","CubePilot Cube Black":"CubeBlack | CubeBlack+",
 "CubePilot Cube Orange+":"CubeOrangePlus | CubeOrangePlus-ODID | CubeOrangePlus-bdshot | cubeorangeplus",
 "CubePilot CubeOrange":"CUBEORANGE | CubeOrange | CubeOrange-ODID | CubeOrange-bdshot | cubeorange",
 "CubePilot Cube Purple":"CubePurple","CubePilot Cube Yellow":"CubeYellow | CubeYellow-bdshot | cubeyellow",
 "Veronte Veronte Autopilot 1x":"Veronte Autopilot 1x","Veronte Veronte Autopilot 4x":"Veronte Autopilot 4x",
 "UAV Navigation VECTOR-600":"VECTOR-600","Emlid Navio2":"navio2",
}
G["master_product"] = G["product"].map(MAP).fillna("")
G["imu_true"] = pd.to_numeric(G["IMU count"], errors="coerce")
G["io_true"] = G.PROCESSOR.str.contains(r"\+ ?STM32F1\d\d.*IO|IO co|I/O", case=False, regex=True)
G["price"] = pd.to_numeric(G.price_usd, errors="coerce")
G["weight"] = pd.to_numeric(G.weight_g, errors="coerce")
GT = G[G.master_product != ""].copy()
