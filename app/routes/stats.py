from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from sqlalchemy import func
from collections import defaultdict
from app.models import Member, Bill, BillSplit
from app import db

stats = Blueprint('stats', __name__)


@stats.route('/categories')
def category_stats():
    date_range = request.args.get('date_range', 'this_month')
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)
    
    today = datetime.now().date()
    
    if date_range == 'this_month':
        start = today.replace(day=1)
        end = today
    elif date_range == 'last_month':
        end = today.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
    else:
        start = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
    
    query = db.session.query(
        Bill.category,
        func.sum(Bill.amount).label('total')
    )
    
    if start:
        query = query.filter(Bill.date >= start)
    if end:
        query = query.filter(Bill.date <= end)
    
    query = query.group_by(Bill.category)
    results = query.all()
    
    categories = {
        'rent': '房租',
        'utilities': '水电',
        'food': '餐饮',
        'daily': '日用品',
        'other': '其他'
    }
    
    data = []
    total_amount = 0
    for category, amount in results:
        if amount:
            data.append({
                'category': category,
                'category_name': categories.get(category, category),
                'amount': round(amount, 2)
            })
            total_amount += amount
    
    return jsonify({
        'date_range': date_range,
        'start_date': start.isoformat() if start else None,
        'end_date': end.isoformat() if end else None,
        'total': round(total_amount, 2),
        'categories': data
    })


@stats.route('/members')
def member_stats():
    date_range = request.args.get('date_range', 'this_month')
    start_date = request.args.get('start_date', type=str)
    end_date = request.args.get('end_date', type=str)
    
    today = datetime.now().date()
    
    if date_range == 'this_month':
        start = today.replace(day=1)
        end = today
    elif date_range == 'last_month':
        end = today.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
    else:
        start = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
        end = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
    
    members = Member.query.all()
    
    bill_query = db.session.query(
        Bill.payer_id,
        func.sum(Bill.amount).label('total_paid')
    )
    if start:
        bill_query = bill_query.filter(Bill.date >= start)
    if end:
        bill_query = bill_query.filter(Bill.date <= end)
    bill_query = bill_query.group_by(Bill.payer_id)
    paid_by_member = {row.payer_id: row.total_paid for row in bill_query.all()}
    
    split_query = db.session.query(
        BillSplit.member_id,
        func.sum(BillSplit.amount).label('total_owed')
    ).join(Bill)
    if start:
        split_query = split_query.filter(Bill.date >= start)
    if end:
        split_query = split_query.filter(Bill.date <= end)
    split_query = split_query.group_by(BillSplit.member_id)
    owed_by_member = {row.member_id: row.total_owed for row in split_query.all()}
    
    data = []
    for member in members:
        paid = paid_by_member.get(member.id, 0)
        owed = owed_by_member.get(member.id, 0)
        net = paid - owed
        data.append({
            'member_id': member.id,
            'member_name': member.name,
            'total_paid': round(paid, 2),
            'total_owed': round(owed, 2),
            'net': round(net, 2)
        })
    
    return jsonify({
        'date_range': date_range,
        'start_date': start.isoformat() if start else None,
        'end_date': end.isoformat() if end else None,
        'members': data
    })


@stats.route('/monthly')
def monthly_trend():
    months_count = request.args.get('months', 6, type=int)
    
    today = datetime.now().date()
    
    result = []
    for i in range(months_count - 1, -1, -1):
        month_start = today.replace(day=1)
        for _ in range(i):
            if month_start.month == 1:
                month_start = month_start.replace(year=month_start.year - 1, month=12)
            else:
                month_start = month_start.replace(month=month_start.month - 1)
        
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1, day=1) - timedelta(days=1)
        
        total = db.session.query(
            func.sum(Bill.amount)
        ).filter(
            Bill.date >= month_start,
            Bill.date <= month_end
        ).scalar() or 0
        
        result.append({
            'month': month_start.strftime('%Y-%m'),
            'month_name': month_start.strftime('%Y年%m月'),
            'total': round(total, 2)
        })
    
    return jsonify({
        'months': months_count,
        'trend': result
    })
