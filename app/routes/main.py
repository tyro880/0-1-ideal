from flask import Blueprint, render_template, jsonify, request
from datetime import datetime, timedelta
from sqlalchemy import func
from app.models import Member, Bill, SplitRatio
from app import db

main = Blueprint('main', __name__)


@main.route('/')
def index():
    return render_template('index.html')


@main.route('/api/dashboard')
def dashboard():
    today = datetime.now().date()
    first_day = today.replace(day=1)
    
    bills = Bill.query.filter(
        Bill.date >= first_day,
        Bill.date <= today
    ).all()
    
    monthly_total = sum(b.amount for b in bills)
    
    recent_bills = Bill.query.order_by(
        Bill.date.desc(), Bill.id.desc()
    ).limit(10).all()
    
    members = Member.query.all()
    
    return jsonify({
        'monthly_total': round(monthly_total, 2),
        'bill_count': len(recent_bills),
        'member_count': len(members),
        'recent_bills': [b.to_dict() for b in recent_bills]
    })


@main.route('/api/bills')
def get_bills():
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
    
    bills = query.order_by(Bill.date.desc(), Bill.id.desc()).all()
    
    return jsonify({
        'bills': [b.to_dict() for b in bills]
    })
