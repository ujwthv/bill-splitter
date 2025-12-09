from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import login_required, current_user
from forms.bill_forms import CreateBillForm
from app import db
from models.bill import Bill
from models.item import Item, ItemAssignment, BillParticipant
from models.settlement import Settlement
import pdfkit

bills = Blueprint("bills", __name__)


@bills.route("/bill/create", methods=["GET", "POST"])
@login_required
def create_bill():
    form = CreateBillForm()
    if form.validate_on_submit():
        bill = Bill(name=form.name.data, owner_id=current_user.id)
        db.session.add(bill)
        db.session.commit()
        return redirect(url_for("bills.view_bill", bill_id=bill.id))
    return render_template("create_bill.html", form=form)


@bills.route("/bill/<int:bill_id>", methods=["GET", "POST"])
@login_required
def view_bill(bill_id):
    bill = Bill.query.get_or_404(bill_id)

    participants = BillParticipant.query.filter_by(bill_id=bill.id).all()
    participant_map = {p.id: p for p in participants}

    # ADD ITEM: equal split among selected participants, WITH payer
    if request.method == "POST" and "item_name" in request.form:
        name = request.form["item_name"].strip()
        cost_raw = request.form.get("cost", "0").strip()
        payer_raw = request.form.get("payer_id", "").strip()

        if not name or not cost_raw or not payer_raw:
            return redirect(url_for("bills.view_bill", bill_id=bill.id))

        try:
            cost = float(cost_raw)
            payer_id = int(payer_raw)
        except ValueError:
            return redirect(url_for("bills.view_bill", bill_id=bill.id))

        if payer_id not in participant_map:
            return redirect(url_for("bills.view_bill", bill_id=bill.id))

        item = Item(
            name=name,
            cost=cost,
            bill_id=bill.id,
            payer_id=payer_id,
        )
        db.session.add(item)
        db.session.flush()  # get item.id

        selected_participants = request.form.getlist("participants")
        for pid in selected_participants:
            pid_int = int(pid)
            if pid_int in participant_map:
                db.session.add(
                    ItemAssignment(item_id=item.id, participant_id=pid_int)
                )

        db.session.commit()
        return redirect(url_for("bills.view_bill", bill_id=bill.id))

    items = Item.query.filter_by(bill_id=bill.id).all()

    # Per-participant amounts
    # share_amount[pid]  = how much of the bill they are responsible for
    # paid_amount[pid]   = how much they actually paid
    # balances[pid]      = share_amount - paid_amount (net: >0 owes, <0 should receive)
    share_amount = {p.id: 0.0 for p in participants}
    paid_amount = {p.id: 0.0 for p in participants}
    balances = {p.id: 0.0 for p in participants}
    total_cost = 0.0

    # For UI: which participants share each item
    item_participants = {item.id: [] for item in items}

    for item in items:
        total_cost += item.cost
        assignments = ItemAssignment.query.filter_by(item_id=item.id).all()
        responsible_ids = [ia.participant_id for ia in assignments]

        # Names for UI display
        item_participants[item.id] = [
            participant_map[pid].name
            for pid in responsible_ids
            if pid in participant_map
        ]

        # charge each responsible participant their share
        if responsible_ids:
            share = item.cost / len(responsible_ids)
            for pid in responsible_ids:
                if pid in share_amount:
                    share_amount[pid] += share

        # credit the payer with the full amount they paid
        if item.payer_id is not None and item.payer_id in paid_amount:
            paid_amount[item.payer_id] += item.cost

    # compute net balances = share - paid
    for pid in balances.keys():
        balances[pid] = round(share_amount[pid] - paid_amount[pid], 2)

    # Percent of total per participant (based on their share of the bill)
    if total_cost > 0:
        percentages = {
            pid: (share_amount[pid] / total_cost) * 100
            for pid in balances.keys()
        }
    else:
        percentages = {pid: 0.0 for pid in balances}

    settlements = Settlement.query.filter_by(bill_id=bill.id).all()

    # suggested settlements directly on bill page
    owes = []  # >0 → owes money
    owed = []  # <0 → must receive money

    for pid, bal in balances.items():
        if bal > 0:
            owes.append([pid, bal])
        elif bal < 0:
            owed.append([pid, -bal])

    owes.sort(key=lambda x: -x[1])  # largest debt first
    owed.sort(key=lambda x: -x[1])  # largest receivable first

    settlements_preview = []
    i = j = 0
    while i < len(owes) and j < len(owed):
        payer_id, payer_amt = owes[i]       # this person pays
        receiver_id, receiver_amt = owed[j] # this person receives

        payment = min(payer_amt, receiver_amt)
        settlements_preview.append({
            "payer": participant_map[payer_id].name,
            "receiver": participant_map[receiver_id].name,
            "amount": round(payment, 2),
        })

        owes[i][1] -= payment
        owed[j][1] -= payment

        if owes[i][1] == 0:
            i += 1
        if owed[j][1] == 0:
            j += 1

    # bill URL for QR code
    bill_url = url_for("bills.view_bill", bill_id=bill.id, _external=True)

    return render_template(
        "view_bill.html",
        bill=bill,
        items=items,
        participants=participants,
        participant_map=participant_map,
        balances=balances,
        percentages=percentages,
        total_cost=total_cost,
        total_items=len(items),
        item_participants=item_participants,
        settlements=settlements,
        bill_url=bill_url,
        share_amount=share_amount,
        paid_amount=paid_amount,
        settlements_preview=settlements_preview,
    )


@bills.route("/bill/<int:bill_id>/participants/add", methods=["POST"])
@login_required
def add_participant(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    name = request.form.get("participant_name", "").strip()
    if name:
        db.session.add(BillParticipant(bill_id=bill.id, name=name))
        db.session.commit()
    return redirect(url_for("bills.view_bill", bill_id=bill.id))


@bills.route("/bill/<int:bill_id>/item/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(bill_id, item_id):
    bill = Bill.query.get_or_404(bill_id)
    item = Item.query.filter_by(id=item_id, bill_id=bill.id).first_or_404()

    ItemAssignment.query.filter_by(item_id=item.id).delete()
    db.session.delete(item)
    db.session.commit()

    return redirect(url_for("bills.view_bill", bill_id=bill.id))


@bills.route("/bill/<int:bill_id>/settlements")
@login_required
def bill_settlements(bill_id):
    bill = Bill.query.get_or_404(bill_id)

    participants = BillParticipant.query.filter_by(bill_id=bill.id).all()
    participant_map = {p.id: p for p in participants}

    items = Item.query.filter_by(bill_id=bill.id).all()
    share_amount = {p.id: 0.0 for p in participants}
    paid_amount = {p.id: 0.0 for p in participants}
    balances = {p.id: 0.0 for p in participants}

    for item in items:
        assignments = ItemAssignment.query.filter_by(item_id=item.id).all()
        responsible_ids = [ia.participant_id for ia in assignments]

        if responsible_ids:
            share = item.cost / len(responsible_ids)
            for pid in responsible_ids:
                if pid in share_amount:
                    share_amount[pid] += share

        if item.payer_id is not None and item.payer_id in paid_amount:
            paid_amount[item.payer_id] += item.cost

    for pid in balances.keys():
        balances[pid] = round(share_amount[pid] - paid_amount[pid], 2)

    owes = []
    owed = []

    for pid, bal in balances.items():
        if bal > 0:
            owes.append([pid, bal])
        elif bal < 0:
            owed.append([pid, -bal])

    owes.sort(key=lambda x: -x[1])
    owed.sort(key=lambda x: -x[1])

    settlements = []
    i = j = 0
    while i < len(owes) and j < len(owed):
        payer_id, payer_amt = owes[i]
        receiver_id, receiver_amt = owed[j]

        payment = min(payer_amt, receiver_amt)
        settlements.append({
            "payer": participant_map[payer_id].name,
            "receiver": participant_map[receiver_id].name,
            "amount": round(payment, 2),
        })

        owes[i][1] -= payment
        owed[j][1] -= payment

        if owes[i][1] == 0:
            i += 1
        if owed[j][1] == 0:
            j += 1

    return render_template(
        "settlements.html",
        bill=bill,
        settlements=settlements,
    )


@bills.route("/bill/<int:bill_id>/settle/<int:payer>/<int:receiver>/<float:amount>")
@login_required
def settle(bill_id, payer, receiver, amount):
    settlement = Settlement(
        bill_id=bill_id,
        payer_id=payer,
        receiver_id=receiver,
        amount=amount,
        settled=True,
    )
    db.session.add(settlement)
    db.session.commit()
    return redirect(url_for("bills.bill_settlements", bill_id=bill_id))


@bills.route("/bill/<int:bill_id>/pdf")
@login_required
def bill_pdf(bill_id):
    bill = Bill.query.get_or_404(bill_id)

    participants = BillParticipant.query.filter_by(bill_id=bill.id).all()
    participant_map = {p.id: p for p in participants}
    items = Item.query.filter_by(bill_id=bill.id).all()
    share_amount = {p.id: 0.0 for p in participants}
    paid_amount = {p.id: 0.0 for p in participants}
    balances = {p.id: 0.0 for p in participants}
    total_cost = 0.0

    item_participants = {item.id: [] for item in items}

    for item in items:
        total_cost += item.cost
        assignments = ItemAssignment.query.filter_by(item_id=item.id).all()
        responsible_ids = [ia.participant_id for ia in assignments]

        item_participants[item.id] = [
            participant_map[pid].name
            for pid in responsible_ids
            if pid in participant_map
        ]

        if responsible_ids:
            share = item.cost / len(responsible_ids)
            for pid in responsible_ids:
                if pid in share_amount:
                    share_amount[pid] += share

        if item.payer_id is not None and item.payer_id in paid_amount:
            paid_amount[item.payer_id] += item.cost

    for pid in balances.keys():
        balances[pid] = round(share_amount[pid] - paid_amount[pid], 2)

    owes = []
    owed = []
    for pid, bal in balances.items():
        if bal > 0:
            owes.append([pid, bal])
        elif bal < 0:
            owed.append([pid, -bal])

    owes.sort(key=lambda x: -x[1])
    owed.sort(key=lambda x: -x[1])

    settlements = []
    i = j = 0
    while i < len(owes) and j < len(owed):
        payer_id, payer_amt = owes[i]
        receiver_id, receiver_amt = owed[j]
        payment = min(payer_amt, receiver_amt)
        settlements.append({
            "payer": participant_map[payer_id].name,
            "receiver": participant_map[receiver_id].name,
            "amount": round(payment, 2),
        })
        owes[i][1] -= payment
        owed[j][1] -= payment
        if owes[i][1] == 0:
            i += 1
        if owed[j][1] == 0:
            j += 1

    html = render_template(
        "bill_pdf.html",
        bill=bill,
        participants=participants,
        items=items,
        balances=balances,
        settlements=settlements,
        total_cost=total_cost,
        participant_map=participant_map,
        item_participants=item_participants,
        share_amount=share_amount,
        paid_amount=paid_amount,
    )

    path_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

    pdf = pdfkit.from_string(html, False, configuration=config)
    return pdf, 200, {
        "Content-Type": "application/pdf",
        "Content-Disposition": f"attachment; filename={bill.name}.pdf",
    }
