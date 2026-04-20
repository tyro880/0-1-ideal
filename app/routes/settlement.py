from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from app.models import Member, Bill
from app.settlement import SettlementCalculator
from collections import defaultdict

settlement = Blueprint('settlement', __name__)


@settlement.route('/balances')
def get_balances():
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
    member_dict = {m.id: m for m in members}
    
    balances = SettlementCalculator.calculate_balances(
        start_date=start, end_date=end
    )
    
    result = []
    for member in members:
        balance = balances.get(member.id, 0)
        amount_info = SettlementCalculator.calculate_net_amounts(
            member.id, start_date=start, end_date=end
        )
        result.append({
            'member_id': member.id,
            'member_name': member.name,
            'balance': round(balance, 2),
            'total_paid': amount_info['total_paid'],
            'total_owed': amount_info['total_owed'],
            'net': amount_info['net']
        })
    
    return jsonify({
        'date_range': date_range,
        'start_date': start.isoformat() if start else None,
        'end_date': end.isoformat() if end else None,
        'balances': result
    })


@settlement.route('/transfers')
def get_transfers():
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
    member_dict = {m.id: m for m in members}
    
    balances = SettlementCalculator.calculate_balances(
        start_date=start, end_date=end
    )
    
    transfers = SettlementCalculator.optimize_transfers(balances)
    
    result = []
    for transfer in transfers:
        from_member = member_dict.get(transfer['from'])
        to_member = member_dict.get(transfer['to'])
        result.append({
            'from_id': transfer['from'],
            'from_name': from_member.name if from_member else 'Unknown',
            'to_id': transfer['to'],
            'to_name': to_member.name if to_member else 'Unknown',
            'amount': transfer['amount']
        })
    
    return jsonify({
        'date_range': date_range,
        'start_date': start.isoformat() if start else None,
        'end_date': end.isoformat() if end else None,
        'transfers': result
    })
