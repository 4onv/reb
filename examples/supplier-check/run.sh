#!/usr/bin/env bash
# An Arabic-speaking buyer checks a Turkish supplier, with its written consent.
# Everything is invented. Usage: ./run.sh   (needs `reb` on PATH, or set REB=/path/to/reb)
set -euo pipefail
cd "$(dirname "$0")"
REB="${REB:-reb}"
D="data"
get() { python3 -c "import json,sys; d=json.load(sys.stdin); print($1)"; }

for LANG_ in ar en; do
  WS="engagement/$LANG_"
  rm -rf "$WS" && mkdir -p "$WS"
  r() { "$REB" -w "$WS" --json "$@"; }
  t() { if [ "$LANG_" = ar ]; then echo "$1"; else echo "$2"; fi; }

  echo "== [$LANG_] 1. open the file: engaged mode, because the supplier agreed in writing"
  r init --name "Supplier check" --subject "Örnek Dolap Sanayi" --mode engaged --profile dd-evidence --language "$LANG_" \
    --authorization "$(t 'موافقة المورد الخطية بتاريخ 2026-10-01 (مُختلقة)' 'written consent of the supplier, 2026-10-01 (invented)')" >/dev/null

  echo "== [$LANG_] 2. what the supplier handed over"
  STATEMENT=$(r ingest "$D/supplier-statement.txt" --custody subject_held --origin "supplier sales office" | get 'd["source"]["id"]')
  ORDERS=$(r ingest "$D/orders.csv" --custody subject_held --origin "supplier order system" --kind event_log | get 'd["source"]["id"]')
  INVOICES=()
  for f in "$D"/invoices/*.xml; do
    INVOICES+=("$(r ingest "$f" --custody subject_held --origin "supplier accounting" | get 'd["source"]["id"]')")
  done

  echo "== [$LANG_] 3. what the supplier says (testimony, quoted from the statement)"
  SAYS_TIME=$(r evidence --source "$STATEMENT" --authority testimony --layer operations --location "line 4" \
    --fact "$(t 'يقول المورد إن الطلبات تُسلَّم خلال 15 يوماً على الأكثر.' 'The supplier says orders are delivered within 15 days at most.')" \
    --quote "Siparişler en geç 15 gün içinde teslim edilir." | get 'd["id"]')
  SAYS_SHARE=$(r evidence --source "$STATEMENT" --authority testimony --layer revenue --location "line 5" \
    --fact "$(t 'يقول المورد إن حصة أي عميل لا تتجاوز 25% من المبيعات.' 'The supplier says no customer exceeds 25% of sales.')" \
    --quote "Hiçbir müşterinin cirodaki payı yüzde 25'i geçmez." | get 'd["id"]')

  echo "== [$LANG_] 4. what the records show"
  LOG=$(r eventlog "$ORDERS" --case-column order_no --activity-column step --time-column date --entity delivery)
  LOG_EV=$(echo "$LOG" | get 'd["evidence_id"]')
  DAYS=$(echo "$LOG" | get 'round(d["cycle_time_hours"]["median"] / 24)')
  SALES=$(r invoices "${INVOICES[@]}" --direction sales)
  SALES_EV=$(echo "$SALES" | get 'd["evidence_id"]')
  SHARE=$(echo "$SALES" | get 'round(d["top1_share"] * 100)')

  echo "== [$LANG_] 5. claims, and stated against enacted"
  claim() { r claim "$@" >/dev/null; }
  claim --layer operations --kind stated --metric delivery_days --value 15 --unit days --entity delivery --evidence "$SAYS_TIME" \
    --statement "$(t 'المورد يَعِد بالتسليم خلال 15 يوماً على الأكثر.' 'The supplier promises delivery within 15 days at most.')"
  claim --layer operations --kind enacted --metric delivery_days --value "$DAYS" --unit days --entity delivery --evidence "$LOG_EV" \
    --statement "$(t "وسيط مدة التسليم في قائمة الطلبات $DAYS يوماً (8 طلبات)." "The median delivery time in the order list is $DAYS days (8 orders).")"
  claim --layer revenue --kind stated --metric largest_customer_percent --value 25 --unit % --entity sales --item rev.concentration \
    --evidence "$SAYS_SHARE" --statement "$(t 'المورد يقول إن أكبر عميل لا يتجاوز 25% من المبيعات.' 'The supplier says its largest customer is at most 25% of sales.')"
  claim --layer revenue --kind enacted --metric largest_customer_percent --value "$SHARE" --unit % --entity sales --item rev.concentration \
    --evidence "$SALES_EV" --statement "$(t "عميل واحد يمثل $SHARE% من الفواتير المُسلَّمة (5 فواتير)." "One customer makes up $SHARE% of the invoices handed over (5 invoices).")"
  for metric in delivery_days largest_customer_percent; do
    r compare --metric "$metric" | get '[(p["stated_value"], p["enacted_value"]) for p in d["pairs"]]'
  done

  echo "== [$LANG_] 6. what is still unknown, and the cheapest way to find out"
  ask() { r unknown add "$@" >/dev/null; }
  ask --layer regulation --item legal.ownership --required-authority public_record \
    --question "$(t 'من يملك الشركة، ومن المفوَّض بالتوقيع على العقد؟' 'Who owns the company, and who may sign the contract?')" \
    --probe "$(t 'اطلب رقم MERSIS واقرأ السجل التجاري والجريدة الرسمية للسجل.' 'Ask for the MERSIS number and read the trade registry and its gazette.')"
  ask --layer equipment --item ops.capacity-check --required-authority system_record \
    --question "$(t 'هل تكفي المكائن والورديات لإنتاج 200 خزانة شهرياً كما يقول المورد؟' 'Can the machines and shifts make 200 cabinets a month, as the supplier says?')" \
    --probe "$(t 'اطلب فواتير الكهرباء لستة أشهر، وعُدّ المكائن العاملة في زيارة.' 'Ask for six months of electricity bills, and count the running machines on a visit.')"
  ask --layer customer --item rev.customer-confirmation \
    --question "$(t 'هل يؤكد أكبر عميل العلاقة والفواتير؟' 'Does the largest customer confirm the relationship and the invoices?')" \
    --probe "$(t 'ابحث عن جهة الاتصال من السجل لا من المورد.' 'Find the contact through the registry, not through the supplier.')"

  "$REB" -w "$WS" report --lang "$LANG_" --out "report.$LANG_.md" >/dev/null
  echo "   wrote report.$LANG_.md"
done
