"""Convertit les réponses brutes de Graneet (un chantier) en 4 jeux JSON
pour le site de suivi des affaires : chantier, situations, commandes, factures.
Usage : GRANEET_PROJET=<id projet Graneet> python3 snapshot.py <dossier_reponses_brutes> <dossier_sortie> [chantier_id]
Avec chantier_id, écrit aussi <dossier_sortie>/upsert.sql à exécuter tel quel dans Supabase
(met à jour graneet_donnees, derniere_synchro et le point de marge du jour).
Fichiers bruts attendus : chantier_*.json, situations_*.json, commandes_*.json, factures_*.json
(une réponse d'outil Graneet par fichier ; les pages en double sont dédupliquées par id).
Les montants Graneet sont en centimes : ils sont divisés par 100."""
import glob, json, os, sys
from datetime import datetime, timezone

PROJET = int(os.environ.get("GRANEET_PROJET", "195858"))
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
code = open(os.path.abspath(__file__), encoding="utf-8").read()
now = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")


def load(prefix):
    items = {}
    for f in sorted(glob.glob(os.path.join(src, prefix + "_*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        if isinstance(d, list) and d and isinstance(d[0], dict) and "text" in d[0]:
            d = json.loads(d[0]["text"])
        if isinstance(d, dict) and "result" in d and len(d) == 1:
            d = d["result"]
        if isinstance(d, str):
            d = json.loads(d)
        for x in d.get("data", []):
            items[x.get("id", len(items))] = x
    if not items and prefix == "chantier":
        raise SystemExit(f"Aucune donnée pour {prefix}")
    return list(items.values())


LOTS = {}


def c(v):
    return round((float(v or 0)) / 100, 2)


def d10(v):
    return str(v or "")[:10]


def write(name, columns, rows):
    n = len(rows) if isinstance(rows, list) else sum(len(v) for v in rows.values())
    meta = [{"label": "snapshot.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Extrait de Graneet le", "value": now},
            {"label": "Lignes", "value": str(n)}]
    json.dump({"columns": columns, "rows": rows, "meta": meta},
              open(os.path.join(out, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    LOTS[name] = rows
    print(name, n)


p = next(x for x in load("chantier") if x.get("id") == PROJET)
write("chantier", ["chantier", "marche", "facture_graneet", "encaisse", "avancement", "commandes_graneet", "factures_graneet"],
      [{"chantier": p.get("name"), "marche": c(p.get("amountExVAT")), "facture_graneet": c(p.get("totalBilledAmountExVAT")),
        "encaisse": c(p.get("amountReceivedIncVAT")), "avancement": round(float(p.get("cumulativeProgressPercentage") or 0) / 100, 4),
        "commandes_graneet": c(p.get("totalOrderAmountExVAT")), "factures_graneet": c(p.get("totalSupplierInvoiceAmountExVAT"))}])

STB = {"PAID": "Payée", "AWAITING_PAYMENT": "En attente", "PARTIALLY_PAID": "Part. payée", "LOST": "Perdue"}
rows = []
for b in load("situations"):
    ps = b.get("progressStatement") or {}
    pays = sorted(d10(x.get("paidAt")) for x in (b.get("payments") or []))
    rows.append({"id": ps.get("id"), "situation": b.get("name"), "numero": b.get("invoiceNumber"), "date": d10(b.get("billingDate")),
                 "echeance": d10(b.get("paymentDeadline")), "montant_ht": c(ps.get("nonCumulativeProgressAmountExVAT")),
                 "cumul_ht": c(ps.get("cumulativeProgressAmountExVAT")),
                 "avancement": round(float(ps.get("cumulativeProgressPercentage") or 0) / 100, 4),
                 "net_a_payer": c(b.get("totalToBePaidIncVAT")), "statut": STB.get(b.get("status"), b.get("status")),
                 "date_paiement": pays[-1] if pays else "", "reste": c(b.get("remainingToBePaidIncVAT"))})
rows.sort(key=lambda r: r["date"])
write("situations", ["id", "situation", "numero", "date", "echeance", "montant_ht", "cumul_ht", "avancement", "net_a_payer", "statut", "date_paiement", "reste"], rows)

STO = {"PROCESSED": "Traitée", "DELIVERED": "Livrée", "PARTIALLY_DELIVERED": "Partiellement livrée", "DRAFT": "Brouillon",
       "TO_VALIDATE": "À valider", "PRICE_REQUEST": "Demande de prix", "REJECTED": "Refusée"}
STI = {"TO_PROCESS": "À traiter", "TO_VALIDATE": "À valider", "TO_PAY": "À payer", "PARTIALLY_PAID": "Part. payée",
       "PAYMENT_IN_PROGRESS": "Paiement en cours", "PAID": "Payée", "DIRECT_PAYMENT": "Paiement direct", "REFUSED": "Refusée", "DISPUTED": "Litige"}
cmds = load("commandes")
byid = {str(o["id"]): o for o in cmds}
fact, nums, sans, pay = {}, {}, [], {}
for s in load("factures"):
    ht = sum(float(x.get("amountExVAT") or 0) for x in (s.get("supplierInvoiceProjects") or []) if x.get("projectId") == PROJET) / 100
    if not ht:
        continue
    ttc = float(s.get("amountIncVAT") or 0)
    for x in (s.get("supplierInvoicePayments") or []):
        if ttc and not x.get("isDeduction"):
            dd = d10(x.get("paidAt"))
            pay[dd] = pay.get(dd, 0) + float(x.get("amountPaidIncVAT") or 0) / ttc * ht
    ids = [str(l.get("orderId")) for l in (s.get("ordersSupplierInvoices") or []) if str(l.get("orderId")) in byid]
    if not ids:
        sans.append({"id": s.get("id"), "d": d10(s.get("billingDate")), "f": (s.get("supplier") or {}).get("name", ""), "no": s.get("invoiceNumber") or s.get("name") or "",
                     "t": (s.get("type") or {}).get("name", ""), "m": round(ht, 2), "st": STI.get(s.get("status"), s.get("status"))})
        continue
    tot = sum(float(byid[i].get("amountExVAT") or 0) for i in ids) or 1
    for i in ids:
        part = ht * float(byid[i].get("amountExVAT") or 0) / tot if len(ids) > 1 else ht
        fact[i] = fact.get(i, 0) + part
        nums.setdefault(i, []).append(s.get("invoiceNumber") or "")
rows = [{"id": o.get("id"), "n": str(o.get("orderNumber") or "").split(" ")[0], "d": d10(o.get("orderDate")), "f": (o.get("supplier") or {}).get("name", ""),
         "l": o.get("name") or "", "s": STO.get(o.get("status"), o.get("status")), "m": c(o.get("amountExVAT")),
         "fa": round(fact.get(str(o["id"]), 0), 2), "fn": ", ".join(x for x in nums.get(str(o["id"]), []) if x)} for o in cmds]
rows.sort(key=lambda r: r["d"])
write("commandes", ["id", "n", "d", "f", "l", "s", "m", "fa", "fn"], rows)
dep = {}
for x in [x for x in sans if x["t"] == "DEPLACEMENT PRO"]:
    k = x["d"][:7]; dep.setdefault(k, []).append(x)
sans = [x for x in sans if x["t"] != "DEPLACEMENT PRO"] + [
    {"d": k + "-01", "f": "Cartes / notes de frais", "no": f"Frais de déplacement {k} ({len(v)} factures)", "t": "DEPLACEMENT PRO",
     "m": round(sum(x["m"] for x in v), 2), "st": "Payée" if all(x["st"] == "Payée" for x in v) else "Mixte"} for k, v in dep.items()]
sans.sort(key=lambda r: r["d"])
write("factures", ["sans_commande", "paiements"], {"sans_commande": sans, "paiements": sorted([k, round(v, 2)] for k, v in pay.items() if k)})

if len(sys.argv) > 3:
    cid = sys.argv[3]
    vals = ",\n".join(f"('{cid}', '{k}', $j${json.dumps(v, ensure_ascii=False, separators=(',', ':'))}$j$::jsonb, now())" for k, v in LOTS.items())
    sql = ("insert into public.graneet_donnees (chantier_id, jeu, lignes, extrait_le) values\n" + vals +
           "\non conflict (chantier_id, jeu) do update set lignes = excluded.lignes, extrait_le = excluded.extrait_le;\n"
           f"update public.chantiers set derniere_synchro = now() where id = '{cid}';\n"
           f"select marge, marge_pct from public.calculer_marge('{cid}', 'auto');\n")
    open(os.path.join(out, "upsert.sql"), "w", encoding="utf-8").write(sql)
    print("upsert.sql", len(sql), "caractères")
    # Envoi direct à Supabase (fonction importer_graneet) si SYNC_TOKEN est défini : pas de SQL à recopier.
    tok = os.environ.get("SYNC_TOKEN")
    if tok:
        import re, urllib.request
        page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "index.html"), encoding="utf-8").read()
        url = re.search(r"SUPABASE_URL = '([^']+)'", page).group(1)
        key = re.search(r"SUPABASE_KEY = '([^']+)'", page).group(1)
        body = json.dumps({"p_token": tok, "p_chantier": cid, "p_lots": LOTS}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url + "/rest/v1/rpc/importer_graneet", data=body, method="POST",
                                     headers={"apikey": key, "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            print("ENVOI OK", urllib.request.urlopen(req, timeout=60).read().decode("utf-8")[:200])
        except Exception as e:
            detail = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
            raise SystemExit(f"ENVOI ÉCHEC : {e} {detail}")
