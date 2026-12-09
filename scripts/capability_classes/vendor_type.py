import pandas as pd
d = pd.read_csv("fc_capability_levels_clean.csv", dtype=str).fillna("")
FC = "FC/avionics supplier (sells FC to others)"; OEM = "Drone maker, in-house FC (not sold)"; BOTH = "Drone maker that also sells its FC"
T = {
 FC: ["Collins Aerospace","UAV Navigation","MicroPilot","Embention (Veronte)","Honeywell Aerospace","Lockheed Martin","JIYI (Shanghai Jiyi Intelligent)",
      "Auterion","Airvolute","Moog","Shenzhen Nuobashi Trading","Myson Century","VK-Fly (Beijing Weike Zhifei)","Holybro","Arctic RAVN",
      "weControl (Pulse Aerospace)","Boundary.AI","Shaanxi Huaxing Tongsheng","Airelectronics","Curtiss-Wright Defense Solutions",
      "Beijing Chuangheng Control Technology","Beijing Xiangyi Hengchang Technology","BoYing","Chengdu Sinv","Feilizhikong",
      "Huizhou Lianxintong Technology","Shenzhen Yingfei Technology","Lanzhou Flight Control (Factory 242)",
      "AVIC Xi'an Flight Automatic Control Research Institute (618)","Aviage Systems","Bharath Components","Jaywing Technologies","Nepar",
      "DUI","Rock Robotics","XDrone","Youngdae Info & Comm","Lihai","Giant Drone","603700","JTEKT","BAE Systems Controls","CMC Electronics",
      "Abaco Systems","HC Robotics","Tobas","SkyPulse Technologies","Aerium Systems","Rotor Riot"],
 OEM: ["AVILUS","Baykar","UMS SKELDAR","Schiebel","Insitu (Boeing)","Carbonix","Freefly Systems","TopXGun","XAG","ideaForge Technology","ACSL",
       "Aerosense","Yamaha Motor","Korea Aerospace Industries (KAI)","Korean Air","LIG Nex1","F-Drones","Wild Hornets","Drone Evolution",""],
 BOTH: ["UAVOS","Black Swift Technologies","Zuppa Geo Navigation Technologies","ModalAI","Volatus Aerospace","DJI (SZ DJI Technology)",
        "Terra Drone","Yifei Zhikong (Tianjin)","ZMotion Autonomous Systems","AheadX","ALUX","Vyriy"],
}
m = {c: k for k, cs in T.items() for c in cs}
v = d[d.evidence_group == "Vendor-sourced"].copy()
v["vendor_type"] = v.company.map(m)
assert v.vendor_type.notna().all(), v[v.vendor_type.isna()].company.unique()
v["silent_C2"] = v.level_reason.str.contains("not published")
print(pd.crosstab(v.vendor_type, v.c_level, margins=True).to_string())
print("\ncompanies:", v.groupby("vendor_type").company.nunique().to_dict())
print("\nsilent C2 by type:", v[v.silent_C2].vendor_type.value_counts().to_dict())
d["vendor_type"] = d.company.map(m).where(d.evidence_group == "Vendor-sourced", "")
d.to_csv("fc_capability_levels_clean.csv", index=False)
