from app import db

class Settlement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bill.id"), nullable=False)
    payer_id = db.Column(db.Integer, db.ForeignKey("bill_participant.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("bill_participant.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    settled = db.Column(db.Boolean, default=False)
