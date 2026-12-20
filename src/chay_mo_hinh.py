import csv, math, random
from collections import Counter, defaultdict

# 1. Doc va lam sach du lieu Linux + Windows
rows_raw = []
for fname in ["linux_permissions.csv", "windows_permissions.csv"]:
    with open(fname, "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows_raw.append(r)

seen = set()
rows_clean = []
for r in rows_raw:
    key = (r["os_type"], r["path"], r["subject_type"], r["object_sensitivity"], r["perm_level"], r["is_inherited"], r["has_special_priv"], r["label"])
    if key not in seen:
        seen.add(key)
        r["path_depth"] = str(len([p for p in r["path"].replace("\\", "/").split("/") if p]))
        rows_clean.append(r)

with open("dataset_clean.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows_clean[0].keys()))
    writer.writeheader()
    writer.writerows(rows_clean)

print(f"[1] Du lieu tho: {len(rows_raw)} -> Sau lam sach: {len(rows_clean)} ban ghi (Da xoa {len(rows_raw)-len(rows_clean)} trung lap)")

# 2. Chia tap Train / Test (80/20)
random.seed(42)
pos = [r for r in rows_clean if int(r["label"]) == 1]
neg = [r for r in rows_clean if int(r["label"]) == 0]
random.shuffle(pos); random.shuffle(neg)
test_set = pos[:round(len(pos)*0.2)] + neg[:round(len(neg)*0.2)]
train_set = pos[round(len(pos)*0.2):] + neg[round(len(neg)*0.2):]
print(f"[2] Chia tap du lieu: Train = {len(train_set)} mau | Test = {len(test_set)} mau")

# 3. Huan luyen mo hinh de xuat: CrossOS-GBDT (Cost-Sensitive Gradient Boosting)
def featurize(r):
    return {
        "os": r["os_type"], "subj": r["subject_type"], "sens": r["object_sensitivity"],
        "perm": int(r["perm_level"]), "inh": int(r["is_inherited"]),
        "spec": int(r["has_special_priv"]), "depth": int(r["path_depth"]),
        "combo1": f"{r['subject_type']}_{r['perm_level']}",
        "combo2": f"{r['os_type']}_{r['subject_type']}_{r['object_sensitivity']}",
        "combo3": f"{r['has_special_priv']}_{r['is_inherited']}_{r['object_sensitivity']}",
    }

F = [0.0] * len(train_set)
y_tr = [int(r["label"]) for r in train_set]
X_tr_f = [featurize(r) for r in train_set]
pos_weight = (len(y_tr) - sum(y_tr)) / max(1, sum(y_tr))
trees, lr = [], 0.25

for _ in range(40):
    probs = [1.0 / (1.0 + math.exp(-max(-20, min(20, f)))) for f in F]
    grads = [(y - p) * (pos_weight if y == 1 else 1.0) for y, p in zip(y_tr, probs)]
    best_feat, best_gain, best_map = None, -1.0, {}
    for fn in X_tr_f[0].keys():
        bg, bw = defaultdict(float), defaultdict(float)
        for xf, g, p in zip(X_tr_f, grads, probs):
            bg[xf[fn]] += g
            bw[xf[fn]] += max(0.05, p * (1.0 - p)) + 1.0
        gain = sum((bg[v] ** 2) / bw[v] for v in bg)
        if gain > best_gain:
            best_gain, best_feat, best_map = gain, fn, {v: bg[v] / bw[v] for v in bg}
    trees.append((best_feat, best_map))
    for i, xf in enumerate(X_tr_f):
        F[i] += lr * best_map.get(xf[best_feat], 0.0)

def predict_prop(r):
    xf = featurize(r)
    s = sum(lr * m.get(xf[fn], 0.0) for fn, m in trees)
    return 1 if (1.0 / (1.0 + math.exp(-max(-20, min(20, s))))) >= 0.5 else 0

# 4. So sanh voi cac mo hinh da khao sat
norm_tr = [r for r in train_set if int(r["label"]) == 0]
pat_counts = Counter((r["os_type"], r["subject_type"], r["object_sensitivity"], r["perm_level"]) for r in norm_tr)
freq_pats = {k for k, v in pat_counts.items() if v / len(norm_tr) >= 0.025}

t_map = {"Root_Admin": 0.1, "System_Service": 0.15, "Owner_User": 0.55, "Group": 0.75, "Everyone_Other": 1.0}
def creep_score(r):
    return 0.40 * t_map[r["subject_type"]] + 0.30 * (int(r["perm_level"]) / 3.0) + 0.20 * int(r["has_special_priv"]) + 0.10 * (1 - int(r["is_inherited"]))

all_sc = sorted(creep_score(r) for r in rows_clean)
mean_all = sum(all_sc) / len(all_sc)
sdam = sum((x - mean_all) ** 2 for x in all_sc)
best_gvf, jenks_th = -1.0, 0.5
for i in range(1, len(all_sc)):
    if all_sc[i] == all_sc[i - 1]: continue
    c1, c2 = all_sc[:i], all_sc[i:]
    sdcm = sum((x - sum(c1)/len(c1)) ** 2 for x in c1) + sum((x - sum(c2)/len(c2)) ** 2 for x in c2)
    gvf = (sdam - sdcm) / (sdam + 1e-9)
    if gvf > best_gvf: best_gvf, jenks_th = gvf, (all_sc[i - 1] + all_sc[i]) / 2.0

u_f = {"Root_Admin": 0.10, "System_Service": 0.15, "Owner_User": 0.50, "Group": 0.75, "Everyone_Other": 0.95}
s_f = {"Low": 0.25, "Medium": 0.65, "High": 0.85}
p_f = {1: 0.20, 2: 0.65, 3: 0.95}

def eval_preds(y_true, y_pred):
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    acc = (tp + tn) / len(y_true) * 100
    prec = tp / (tp + fp) * 100 if (tp + fp) else 0.0
    rec = tp / (tp + fn) * 100 if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return acc, prec, rec, f1

y_te = [int(r["label"]) for r in test_set]
models = [
    ("CrossOS-GBDT (De xuat)", [predict_prop(r) for r in test_set]),
    ("Creeper: Chi2+Jenks (Bai 5)", [1 if creep_score(r) >= jenks_th else 0 for r in test_set]),
    ("Fuzzy Logic (Bai 7)", [1 if min(1.0, min(u_f[r["subject_type"]], p_f[int(r["perm_level"])])*0.55 + min(u_f[r["subject_type"]], s_f[r["object_sensitivity"]])*0.25 + (0.20 if int(r["has_special_priv"])==1 else 0.0)) >= 0.62 else 0 for r in test_set]),
    ("Static POLP (Bai 9 & 10)", [1 if (r["subject_type"] in ["Everyone_Other", "Group"] and int(r["perm_level"]) >= 2) else 0 for r in test_set]),
    ("ARM Rules (Bai 1 & 3)", [0 if (r["os_type"], r["subject_type"], r["object_sensitivity"], r["perm_level"]) in freq_pats else 1 for r in test_set]),
]

print("\n[3] KET QUA THUC NGHIEM & SO SANH TREN TAP TEST (n = 181):")
for name, preds in models:
    acc, prec, rec, f1 = eval_preds(y_te, preds)
    print(f"{name:28s} | Acc={acc:6.2f}% | Prec={prec:6.2f}% | Rec={rec:6.2f}% | F1={f1:6.2f}%")

print("\nHOAN TAT! Da luu dataset_clean.csv vao C:\\BaiCuoiKy")
