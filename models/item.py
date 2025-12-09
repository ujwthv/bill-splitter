from app import db


class BillParticipant(db.Model):
    __tablename__ = "bill_participant"

    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bill.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)

    def __repr__(self):
        return f"<BillParticipant {self.name} (bill {self.bill_id})>"


class Item(db.Model):
    __tablename__ = "item"

    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bill.id"), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    cost = db.Column(db.Float, nullable=False)
    # unused with option E, but left for schema stability
    payer_id = db.Column(db.Integer, db.ForeignKey("bill_participant.id"), nullable=True)


class ItemAssignment(db.Model):
    __tablename__ = "item_assignment"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("item.id"), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey("bill_participant.id"), nullable=False)
