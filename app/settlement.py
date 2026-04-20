from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy import func
from app.models import Member, Bill, BillSplit, db


class SettlementCalculator:
    @staticmethod
    def calculate_balances(bills=None, members=None, start_date=None, end_date=None):
        if members is None:
            members = Member.query.all()
        
        if bills is None:
            query = Bill.query
            if start_date:
                query = query.filter(Bill.date >= start_date)
            if end_date:
                query = query.filter(Bill.date <= end_date)
            bills = query.all()
        
        member_ids = [m.id for m in members]
        balances = defaultdict(float)
        
        for bill in bills:
            if bill.payer_id in member_ids:
                balances[bill.payer_id] += bill.amount
            
            for split in bill.splits:
                if split.member_id in member_ids:
                    balances[split.member_id] -= split.amount
        
        return dict(balances)
    
    @staticmethod
    def calculate_net_amounts(member_id, start_date=None, end_date=None):
        query = Bill.query
        if start_date:
            query = query.filter(Bill.date >= start_date)
        if end_date:
            query = query.filter(Bill.date <= end_date)
        bills = query.filter(Bill.payer_id == member_id).all()
        
        total_paid = sum(b.amount for b in bills)
        
        split_query = BillSplit.query.join(Bill)
        if start_date:
            split_query = split_query.filter(Bill.date >= start_date)
        if end_date:
            split_query = split_query.filter(Bill.date <= end_date)
        splits = split_query.filter(BillSplit.member_id == member_id).all()
        
        total_owed = sum(s.amount for s in splits)
        
        net = total_paid - total_owed
        return {
            'total_paid': round(total_paid, 2),
            'total_owed': round(total_owed, 2),
            'net': round(net, 2)
        }
    
    @staticmethod
    def optimize_transfers(balances):
        debtors = []
        creditors = []
        
        for member_id, balance in balances.items():
            rounded = round(balance, 2)
            if rounded < -0.01:
                debtors.append((member_id, -rounded))
            elif rounded > 0.01:
                creditors.append((member_id, rounded))
        
        transfers = []
        
        while debtors and creditors:
            debtor_id, debtor_amount = debtors[0]
            creditor_id, creditor_amount = creditors[0]
            
            if abs(debtor_amount - creditor_amount) < 0.01:
                transfers.append({
                    'from': debtor_id,
                    'to': creditor_id,
                    'amount': round(debtor_amount, 2)
                })
                debtors.pop(0)
                creditors.pop(0)
            elif debtor_amount < creditor_amount:
                transfers.append({
                    'from': debtor_id,
                    'to': creditor_id,
                    'amount': round(debtor_amount, 2)
                })
                new_amount = creditor_amount - debtor_amount
                if new_amount > 0.01:
                    creditors[0] = (creditor_id, new_amount)
                else:
                    creditors.pop(0)
                debtors.pop(0)
            else:
                transfers.append({
                    'from': debtor_id,
                    'to': creditor_id,
                    'amount': round(creditor_amount, 2)
                })
                new_amount = debtor_amount - creditor_amount
                if new_amount > 0.01:
                    debtors[0] = (debtor_id, new_amount)
                else:
                    debtors.pop(0)
                creditors.pop(0)
        
        return transfers


class BillSplitter:
    @staticmethod
    def split_bill_evenly(bill, members):
        if not members:
            return []
        
        num_members = len(members)
        per_person = bill.amount / num_members
        
        splits = []
        for member in members:
            splits.append(BillSplit(
                bill_id=bill.id,
                member_id=member.id,
                amount=round(per_person, 2)
            ))
        
        total = sum(s.amount for s in splits)
        if abs(total - bill.amount) > 0.001:
            diff = bill.amount - total
            splits[0].amount = round(splits[0].amount + diff, 2)
        
        return splits
    
    @staticmethod
    def split_bill_by_ratio(bill, ratio, members):
        ratio_data = ratio.ratios
        
        splits = []
        total_ratio = 0
        
        for member_id, member_ratio in ratio_data.items():
            if isinstance(member_id, str) and member_id.isdigit():
                member_id = int(member_id)
            total_ratio += float(member_ratio)
        
        if abs(total_ratio - 100) > 0.01:
            raise ValueError("Ratio sum must be 100%")
        
        for member_id, member_ratio in ratio_data.items():
            if isinstance(member_id, str) and member_id.isdigit():
                member_id = int(member_id)
            ratio_percent = float(member_ratio) / 100
            amount = bill.amount * ratio_percent
            splits.append(BillSplit(
                bill_id=bill.id,
                member_id=member_id,
                amount=round(amount, 2)
            ))
        
        return splits
    
    @staticmethod
    def split_bill_selected(bill, selected_data, members):
        if not selected_data:
            return []
        
        mode = selected_data.get('mode', 'even')
        members_data = selected_data.get('members', [])
        
        if mode == 'even':
            selected_member_ids = [m.get('id') for m in members_data]
            selected_members = [m for m in members if m.id in selected_member_ids]
            return BillSplitter.split_bill_evenly(bill, selected_members)
        elif mode == 'ratio':
            total_ratio = sum(float(m.get('ratio', 0)) for m in members_data)
            
            if abs(total_ratio - 100) > 0.01:
                raise ValueError("Ratio sum must be 100%")
            
            splits = []
            for m_data in members_data:
                member_id = m_data.get('id')
                ratio = float(m_data.get('ratio', 0))
                amount = bill.amount * (ratio / 100)
                splits.append(BillSplit(
                    bill_id=bill.id,
                    member_id=member_id,
                    amount=round(amount, 2)
                ))
            
            return splits
        
        return []
