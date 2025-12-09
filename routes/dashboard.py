from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app import db
from models.bill import Bill
from models.item import Item, ItemAssignment, BillParticipant

dashboard = Blueprint("dashboard", __name__)


@dashboard.route("/")
@login_required
def dashboard_home():
    # Simple dashboard: just list bills
    bills = Bill.query.filter_by(owner_id=current_user.id).all()
    return render_template("dashboard.html", bills=bills)


@dashboard.route("/analysis")
@login_required
def dashboard_analysis():
    bills = Bill.query.filter_by(owner_id=current_user.id).all()

    # Total per bill
    bill_totals = {}
    for bill in bills:
        total = db.session.query(db.func.coalesce(db.func.sum(Item.cost), 0.0)) \
            .filter(Item.bill_id == bill.id) \
            .scalar()
        bill_totals[bill.id] = float(total or 0.0)

    # Participant totals: amount owed across all bills
    participant_totals = {}  # name -> amount
    for bill in bills:
        participants = BillParticipant.query.filter_by(bill_id=bill.id).all()
        participant_map = {p.id: p for p in participants}
        items = Item.query.filter_by(bill_id=bill.id).all()
        balances = {p.id: 0.0 for p in participants}

        for item in items:
            assignments = ItemAssignment.query.filter_by(item_id=item.id).all()
            responsible_ids = [ia.participant_id for ia in assignments]
            if responsible_ids:
                share = item.cost / len(responsible_ids)
                for pid in responsible_ids:
                    balances[pid] += share

        for pid, amount in balances.items():
            name = participant_map[pid].name
            participant_totals[name] = participant_totals.get(name, 0.0) + amount

    bill_labels = [bill.name for bill in bills]
    bill_values = [bill_totals.get(bill.id, 0.0) for bill in bills]

    participant_labels = list(participant_totals.keys())
    participant_values = [participant_totals[name] for name in participant_labels]

    total_spent = sum(bill_values)
    total_bills = len(bills)
    total_participants = len(participant_labels)

    return render_template(
        "analysis.html",
        bills=bills,
        bill_labels=bill_labels,
        bill_values=bill_values,
        participant_labels=participant_labels,
        participant_values=participant_values,
        total_spent=total_spent,
        total_bills=total_bills,
        total_participants=total_participants,
    )
