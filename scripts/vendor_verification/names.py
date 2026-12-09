import re
STOP = set("co ltd limited inc llc gmbh pte pvt private sro s r o corp corporation company technology technologies tech electronic electronics system systems intelligent international shenzhen beijing guangzhou dongguan huizhou zhuhai hangzhou shanghai hong kong the and of rc fpv store shop webshop website team industry industries aviation aerospace labs lab innovation innovative".split())
ALIAS = [  # groups of names that denote the same company (verified by domain / docs)
 {"matek","mateksys","mateksystems"}, {"tbs","teamblacksheep","tbsteamblacksheep"}, {"spracing","seriouslypro","seriouslyproracing"},
 {"cubepilot","hexproficnc","hex","proficnc"}, {"jhemcu","shenzhenjinhang","jinhang"}, {"skystars","shenzhenskystars"},
 {"droneer","zhimu","shenzhenzhimu"}, {"jae","japanaviation","japanaviationelectronics","japanaviationelectronicsindustry"},
 {"vololand","narinfc"}, {"flashhobby","fhrc"}, {"zenithra","zenfc","zenithratech"}, {"karshak","karshakdrones"},
 {"brotherhobby"}, {"radiolink"}, {"uavdev"}, {"saam","saamdrones"}, {"orqa"}, {"f4by","f4byteam"}, {"cbunmanned"},
 {"iflight","iflightrc"}, {"hglrc"}, {"holybro"}, {"mro","mrobotics"}, {"micoair","micoairtech"}, {"betafpv","betafpvhobby"},
 {"happymodel"}, {"geprc"}, {"diatone"}, {"emax"}, {"tmotor","t-motor"}, {"aocoda","aocodarc","shenzhenjiufang","jiufang","sjet"},
 {"speedybee","speedybeefpv"}, {"flywoo"}, {"foxeer"}, {"siyi"}, {"ark","arkelectronics","arkelectron"}, {"hobbywing","hw"},
 {"thepeach","acns"}, {"stingbee","flymod"}, {"modalai"}, {"auterion"}, {"cuav","guangzhouleixun"}, {"corvon"}, {"dakefpv"},
 {"botlab","botlabdynamics"}, {"asky","acrosky"}, {"aet","aeroeggtech"}, {"bkrc","bayckrc","bayck"}, {"mfe","makeflyeasy"}, {"hummingbird","newbeedrone"}, {"stmicroelectronics","st","stm"}, {"cyberx","cybercraft","woocoo"}, {"beagleboard","beaglebone"}, {"f4by","swiftflyer"}, {"airbot","omnibus","myairbot"}, {"px4","openreferencedesign","pixhawkpx4fmu"}, {"amov","amovlab"}, {"3dr","3drobotics"}, {"qiotek"}, {"sequre"}, {"heewing"}, {"yjuav"},
]
def toks(s):
    s = re.sub(r"\(.*?\)", lambda m: " "+m.group(0)[1:-1]+" ", s.lower())
    return [t for t in re.split(r"[^a-z0-9]+", s) if t and t not in STOP]
def key(s): return "".join(toks(s))
def group(s):
    k = key(s); ts = toks(s)
    for gi, g in enumerate(ALIAS):
        if k in g or any(t in g for t in ts) or any(len(x) >= 4 and (k.startswith(x)) for x in g): return gi
    return None
def same(a, b):
    if not a or not b: return None
    ka, kb = key(a), key(b)
    if not ka or not kb: return None
    if ka == kb: return True
    ga, gb = group(a), group(b)
    if ga is not None and ga == gb: return True
    if ga is not None and gb is not None and ga != gb: return False
    if len(min(ka, kb, key=len)) >= 4 and (ka in kb or kb in ka): return True
    ta, tb = toks(a), toks(b)
    if ta and tb and len(ta[0]) >= 4 and ta[0] == tb[0]: return True
    return False
