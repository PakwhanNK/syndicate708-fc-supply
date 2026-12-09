import re, glob, os, pandas as pd
D = "/home/claude/repos/apwiki/common/source/docs/"
n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
# display names from the autopilots index (sorted by manufacturer)
idx = open(D+"common-autopilots.rst", encoding="utf-8", errors="ignore").read()
disp = {}
for name, ref in re.findall(r":ref:`([^<`]+?)\s*<([\w\-\.:]+)>`", idx):
    disp.setdefault(ref.split(":")[-1], []).append(name.strip())
pages = []
for p in glob.glob(D+"common-*.rst"):
    t = open(p, encoding="utf-8", errors="ignore").read(); page = os.path.basename(p)[:-4]
    lab = re.findall(r"label(?:l)?ed\s+(?:starting\s+with\s+)?[\"“'`]+([\w\-\.]+)", t, re.S)
    lab += re.findall(r"sub-folders?\s+label(?:l)?ed\s*\n?\s*(?:starting\s+with\s+)?[\"“'`]+([\w\-\.]+)", t, re.S)
    head = re.sub(r"\s+", " ", t[:3000])
    m = re.search(r"(?:produced|manufactured|made|designed|developed|sold|built|created|offered)\s+(?:in-house\s+)?by\s+`?(?:the\s+)?([A-Z0-9][\w\-\.&'’ ]{1,45}?)(?:`|<|[\.,;\(\)]|\s+(?:and|for|in|with|that|which|is|it|team|company)\b)", head)
    pages.append(dict(page=page, labels=sorted(set(x.rstrip(".") for x in lab)), produced_by=m.group(1).strip() if m else "",
                      display="; ".join(disp.get(page, []))))
W = pd.DataFrame(pages); W.to_pickle("wiki_pages.pkl")
print(len(W), "pages;", (W.labels.map(len) > 0).sum(), "with firmware labels;", (W.produced_by != "").sum(), "with produced-by;", (W.display != "").sum(), "in autopilot index")

# toctree entries in the autopilot index: "Display Name <common-page>"
for name, ref in re.findall(r"^\s{3,}([^\n<:]+?)\s*<(common-[\w\-\.]+)>\s*$", idx, re.M):
    disp.setdefault(ref, []).append(name.strip())
W["display"] = W.page.map(lambda p: "; ".join(disp.get(p, [])))
import difflib
hw = [os.path.basename(d.rstrip("/")) for d in glob.glob("/home/claude/repos/ap/libraries/AP_HAL_ChibiOS/hwdef/*/")]
lab2page = {}
for _, r in W.iterrows():
    for L in r.labels: lab2page.setdefault(n(L).replace("bdshot",""), r.page)
keys = {}
for _, r in W.iterrows():
    for k in [r.page.replace("common-","").replace("-overview","")] + [x for x in r.display.split("; ") if x]:
        keys[n(k)] = r.page
out = []
for b in hw:
    nb = n(b).replace("bdshot","")
    if nb in lab2page: out.append((b, lab2page[nb], "firmware label")); continue
    m = difflib.get_close_matches(nb, keys.keys(), n=1, cutoff=0.88)
    if m: out.append((b, keys[m[0]], f"name match ({m[0]})"))
M = pd.DataFrame(out, columns=["board","page","link"]).merge(W[["page","produced_by","display"]], on="page")
M.to_csv("ap_wiki_map.csv", index=False)
print(len(hw), "hwdef dirs;", len(M), "mapped to a wiki page;", (M.produced_by!="").sum(), "with produced-by;", (M.display!="").sum(), "with index display name")
print(M.sample(12, random_state=1).to_string())
