"""Réduit une réponse d'outil MCP Graneet à l'essentiel.
Usage : python3 outils/reduire.py <type> <entree> <sortie>
type : chantier | situations | commandes | factures
Écrit <sortie> = {"data": [...]} avec uniquement les champs utiles.
Affiche : <nb> hasMore=<true|false>"""
import json, sys

CHAMPS = {
    "chantier": ["id", "name", "amountExVAT", "totalBilledAmountExVAT", "amountReceivedIncVAT",
                 "cumulativeProgressPercentage", "totalOrderAmountExVAT", "totalSupplierInvoiceAmountExVAT"],
    "situations": ["id", "name", "invoiceNumber", "billingDate", "paymentDeadline", "status",
                   "totalToBePaidIncVAT", "remainingToBePaidIncVAT",
                   {"progressStatement": ["id", "nonCumulativeProgressAmountExVAT", "cumulativeProgressAmountExVAT",
                                          "cumulativeProgressPercentage"]},
                   {"payments": ["paidAt"]}],
    "commandes": ["id", "orderNumber", "orderDate", "name", "status", "amountExVAT", {"supplier": ["name"]}],
    "factures": ["id", "invoiceNumber", "name", "billingDate", "status", "amountIncVAT",
                 {"type": ["name"]}, {"supplier": ["name"]},
                 {"supplierInvoiceProjects": ["projectId", "amountExVAT"]},
                 {"supplierInvoicePayments": ["paidAt", "amountPaidIncVAT", "isDeduction"]},
                 {"ordersSupplierInvoices": ["orderId"]}],
}


def reduire(obj, spec):
    if isinstance(obj, list):
        return [reduire(o, spec) for o in obj]
    if not isinstance(obj, dict):
        return obj
    res = {}
    for s in spec:
        if isinstance(s, dict):
            for k, sub in s.items():
                if k in obj and obj[k] is not None:
                    res[k] = reduire(obj[k], sub)
        elif s in obj:
            res[s] = obj[s]
    return res


def parse(texte):
    try:
        return json.loads(texte)
    except ValueError:
        pos = [i for i in (texte.find("{"), texte.find("[")) if i >= 0]
        if not pos:
            raise SystemExit("Aucun JSON trouvé")
        return json.JSONDecoder().raw_decode(texte[min(pos):])[0]


def normaliser(d):
    for _ in range(5):
        if isinstance(d, str):
            d = parse(d)
        elif isinstance(d, list) and d and isinstance(d[0], dict) and "text" in d[0] and "data" not in d[0]:
            d = parse(d[0]["text"])
        elif isinstance(d, dict) and "result" in d and "data" not in d:
            d = d["result"]
        else:
            break
    return d


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in CHAMPS:
        raise SystemExit(__doc__)
    typ, entree, sortie = sys.argv[1:]
    d = normaliser(parse(open(entree, encoding="utf-8").read()))
    if isinstance(d, list):
        d = {"data": d}
    data = d.get("data") or []
    meta = d.get("metadata") or {}
    more = bool(meta.get("hasMore", d.get("hasMore", False)))
    json.dump({"data": [reduire(x, CHAMPS[typ]) for x in data]}, open(sortie, "w", encoding="utf-8"), ensure_ascii=False)
    print(len(data), "hasMore=" + str(more).lower())


main()
