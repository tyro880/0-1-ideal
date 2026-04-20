from datetime import datetime
from app import db


class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(200), nullable=True)
    room_info = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bills = db.relationship('Bill', backref='payer', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'contact': self.contact,
            'room_info': self.room_info
        }


class SplitRatio(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200), nullable=True)
    ratios = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'ratios': self.ratios
        }


class Bill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    payer_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.Date, nullable=False)
    split_type = db.Column(db.String(50), nullable=False)
    split_ratio_id = db.Column(db.Integer, db.ForeignKey('split_ratio.id'), nullable=True)
    selected_members = db.Column(db.JSON, nullable=True)
    receipt_photo = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    ratio = db.relationship('SplitRatio', backref='bills', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'payer_id': self.payer_id,
            'payer_name': self.payer.name if self.payer else None,
            'amount': round(self.amount, 2),
            'description': self.description,
            'category': self.category,
            'date': self.date.isoformat() if self.date else None,
            'split_type': self.split_type,
            'split_ratio_id': self.split_ratio_id,
            'selected_members': self.selected_members,
            'receipt_photo': self.receipt_photo,
            'notes': self.notes
        }


class BillSplit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bill.id'), nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)

    bill = db.relationship('Bill', backref='splits', lazy=True)
    member = db.relationship('Member', backref='splits', lazy=True)
