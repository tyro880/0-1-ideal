import os
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from datetime import datetime
from app.models import Member, Bill, SplitRatio, BillSplit
from app.settlement import BillSplitter
from app import db

bills = Blueprint('bills', __name__)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@bills.route('/')
def get_all():
    member_id = request.args.get('member_id', type=int)
    category = request.args.get('category', type=str)
    date_range = request.args.get('date_range', type=str)
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)
    
    query = Bill.query
    
    if member_id:
        query = query.filter(Bill.payer_id == member_id)
    
    if category and category != 'all':
        query = query.filter(Bill.category == category)
    
    today = datetime.now().date()
    if date_range == 'this_month':
        first_day = today.replace(day=1)
        query = query.filter(Bill.date >= first_day, Bill.date <= today)
    elif date_range == 'last_month':
        last_month_end = today.replace(day=1) - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        query = query.filter(Bill.date >= last_month_start, Bill.date <= last_month_end)
    
    if start_date:
        query = query.filter(Bill.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Bill.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    bills_list = query.order_by(Bill.date.desc(), Bill.id.desc()).all()
    
    return jsonify([b.to_dict() for b in bills_list])


@bills.route('/<int:bill_id>')
def get_one(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    return jsonify(bill.to_dict())


@bills.route('/', methods=['POST'])
def create():
    data = request.form.to_dict()
    
    if not data.get('payer_id') or not data.get('amount') or not data.get('description'):
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        amount = float(data['amount'])
        if amount < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid amount'}), 400
    
    date_str = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    try:
        bill_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format'}), 400
    
    bill = Bill(
        payer_id=int(data['payer_id']),
        amount=round(amount, 2),
        description=data['description'],
        category=data.get('category', 'other'),
        date=bill_date,
        split_type=data.get('split_type', 'even'),
        split_ratio_id=int(data['split_ratio_id']) if data.get('split_ratio_id') else None,
        notes=data.get('notes')
    )
    
    if 'receipt' in request.files:
        file = request.files['receipt']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"{datetime.now().timestamp()}_{file.filename}")
            upload_folder = current_app.config['UPLOAD_FOLDER']
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)
            file_path = os.path.join(upload_folder, filename)
            file.save(file_path)
            bill.receipt_photo = filename
    
    db.session.add(bill)
    db.session.flush()
    
    members = Member.query.all()
    selected_members_data = data.get('selected_members')
    
    try:
        if bill.split_type == 'even':
            splits = BillSplitter.split_bill_evenly(bill, members)
        elif bill.split_type == 'ratio':
            ratio = SplitRatio.query.get(bill.split_ratio_id)
            if not ratio:
                db.session.rollback()
                return jsonify({'error': 'Invalid split ratio'}), 400
            splits = BillSplitter.split_bill_by_ratio(bill, ratio, members)
        elif bill.split_type == 'selected':
            if not selected_members_data:
                db.session.rollback()
                return jsonify({'error': 'Missing selected members data'}), 400
            import json
            selected_data = json.loads(selected_members_data)
            bill.selected_members = selected_data
            splits = BillSplitter.split_bill_selected(bill, selected_data, members)
        else:
            db.session.rollback()
            return jsonify({'error': 'Invalid split type'}), 400
    except ValueError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
    
    for split in splits:
        db.session.add(split)
    
    db.session.commit()
    return jsonify(bill.to_dict()), 201


@bills.route('/<int:bill_id>', methods=['PUT'])
def update(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    data = request.form.to_dict()
    
    if 'payer_id' in data:
        bill.payer_id = int(data['payer_id'])
    if 'amount' in data:
        try:
            amount = float(data['amount'])
            if amount < 0:
                raise ValueError
            bill.amount = round(amount, 2)
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid amount'}), 400
    if 'description' in data:
        bill.description = data['description']
    if 'category' in data:
        bill.category = data['category']
    if 'date' in data:
        try:
            bill.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format'}), 400
    
    db.session.commit()
    return jsonify(bill.to_dict())


@bills.route('/<int:bill_id>', methods=['DELETE'])
def delete(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    
    if bill.receipt_photo:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, bill.receipt_photo)
        if os.path.exists(file_path):
            os.remove(file_path)
    
    BillSplit.query.filter_by(bill_id=bill_id).delete()
    
    db.session.delete(bill)
    db.session.commit()
    return jsonify({'message': 'Bill deleted'}), 200
