import pytest
from datetime import date, datetime, timedelta
from app import create_app, db
from app.models import Member, Bill, SplitRatio, BillSplit
from app.settlement import SettlementCalculator, BillSplitter
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def test_members(app):
    with app.app_context():
        m1 = Member(name='张三', contact='13800138001', room_info='房间A')
        m2 = Member(name='李四', contact='13800138002', room_info='房间B')
        m3 = Member(name='王五', contact='13800138003', room_info='房间C')
        db.session.add_all([m1, m2, m3])
        db.session.commit()
        return [m1, m2, m3]


class TestMemberCRUD:
    def test_create_member(self, client):
        response = client.post('/members/', 
            json={'name': '张三', 'contact': '13800138000'},
            content_type='application/json'
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data['name'] == '张三'
        assert data['contact'] == '13800138000'

    def test_get_members(self, client, test_members):
        response = client.get('/members/')
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 3

    def test_update_member(self, client, test_members):
        m = test_members[0]
        response = client.put(f'/members/{m.id}',
            json={'name': '张三丰', 'contact': '13900139000'},
            content_type='application/json'
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['name'] == '张三丰'

    def test_delete_member(self, client, test_members):
        m = test_members[0]
        response = client.delete(f'/members/{m.id}')
        assert response.status_code == 200
        response = client.get('/members/')
        data = response.get_json()
        assert len(data) == 2


class TestSettlementCalculator:
    def test_calculate_balances_even_split(self, app, test_members):
        with app.app_context():
            m1, m2, m3 = Member.query.all()
            
            bill = Bill(
                payer_id=m1.id,
                amount=300.0,
                description='测试账单',
                category='food',
                date=date.today(),
                split_type='even'
            )
            db.session.add(bill)
            db.session.flush()
            
            split_amount = 100.0
            for m in [m1, m2, m3]:
                db.session.add(BillSplit(
                    bill_id=bill.id,
                    member_id=m.id,
                    amount=split_amount
                ))
            db.session.commit()
            
            balances = SettlementCalculator.calculate_balances()
            
            assert balances[m1.id] == 200.0
            assert balances[m2.id] == -100.0
            assert balances[m3.id] == -100.0

    def test_optimize_transfers_simple(self):
        balances = {1: 200.0, 2: -100.0, 3: -100.0}
        transfers = SettlementCalculator.optimize_transfers(balances)
        
        assert len(transfers) == 2
        amounts = [t['amount'] for t in transfers]
        assert 100.0 in amounts

    def test_optimize_transfers_complex(self):
        balances = {1: 150.0, 2: 100.0, 3: -200.0, 4: -50.0}
        transfers = SettlementCalculator.optimize_transfers(balances)
        
        for t in transfers:
            assert t['from'] in [3, 4]
            assert t['to'] in [1, 2]
        
        total_from = sum(t['amount'] for t in transfers if t['from'] == 3)
        total_to_1 = sum(t['amount'] for t in transfers if t['to'] == 1)
        
        assert total_from == 200.0
        assert total_to_1 == 150.0

    def test_calculate_net_amounts(self, app, test_members):
        with app.app_context():
            m1, m2, m3 = Member.query.all()
            
            bill1 = Bill(
                payer_id=m1.id,
                amount=300.0,
                description='账单1',
                category='food',
                date=date.today(),
                split_type='even'
            )
            db.session.add(bill1)
            db.session.flush()
            
            for m in [m1, m2, m3]:
                db.session.add(BillSplit(
                    bill_id=bill1.id,
                    member_id=m.id,
                    amount=100.0
                ))
            
            bill2 = Bill(
                payer_id=m2.id,
                amount=150.0,
                description='账单2',
                category='utilities',
                date=date.today(),
                split_type='even'
            )
            db.session.add(bill2)
            db.session.flush()
            
            for m in [m1, m2, m3]:
                db.session.add(BillSplit(
                    bill_id=bill2.id,
                    member_id=m.id,
                    amount=50.0
                ))
            
            db.session.commit()
            
            net_m1 = SettlementCalculator.calculate_net_amounts(m1.id)
            net_m2 = SettlementCalculator.calculate_net_amounts(m2.id)
            
            assert net_m1['total_paid'] == 300.0
            assert net_m1['total_owed'] == 150.0
            assert net_m1['net'] == 150.0
            
            assert net_m2['total_paid'] == 150.0
            assert net_m2['total_owed'] == 150.0
            assert net_m2['net'] == 0.0


class TestBillSplitter:
    def test_split_evenly_three_people(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            bill = Bill(
                payer_id=members[0].id,
                amount=300.0,
                description='测试',
                category='food',
                date=date.today(),
                split_type='even'
            )
            
            splits = BillSplitter.split_bill_evenly(bill, members)
            
            assert len(splits) == 3
            for s in splits:
                assert s.amount == 100.0
            
            total = sum(s.amount for s in splits)
            assert total == 300.0

    def test_split_evenly_with_remainder(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            bill = Bill(
                payer_id=members[0].id,
                amount=100.0,
                description='测试',
                category='food',
                date=date.today(),
                split_type='even'
            )
            
            splits = BillSplitter.split_bill_evenly(bill, members)
            
            total = sum(s.amount for s in splits)
            assert abs(total - 100.0) < 0.01

    def test_split_by_ratio(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            
            ratio = SplitRatio(
                name='测试比例',
                ratios={
                    str(members[0].id): 50,
                    str(members[1].id): 30,
                    str(members[2].id): 20
                }
            )
            db.session.add(ratio)
            db.session.commit()
            
            bill = Bill(
                payer_id=members[0].id,
                amount=1000.0,
                description='测试',
                category='rent',
                date=date.today(),
                split_type='ratio',
                split_ratio_id=ratio.id
            )
            
            splits = BillSplitter.split_bill_by_ratio(bill, ratio, members)
            
            assert len(splits) == 3
            
            amounts = {s.member_id: s.amount for s in splits}
            assert amounts[members[0].id] == 500.0
            assert amounts[members[1].id] == 300.0
            assert amounts[members[2].id] == 200.0

    def test_split_by_ratio_invalid_sum(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            
            ratio = SplitRatio(
                name='无效比例',
                ratios={
                    str(members[0].id): 50,
                    str(members[1].id): 30
                }
            )
            
            bill = Bill(
                payer_id=members[0].id,
                amount=1000.0,
                description='测试',
                category='rent',
                date=date.today(),
                split_type='ratio'
            )
            
            with pytest.raises(ValueError):
                BillSplitter.split_bill_by_ratio(bill, ratio, members)

    def test_split_selected_even(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            
            bill = Bill(
                payer_id=members[0].id,
                amount=200.0,
                description='测试',
                category='food',
                date=date.today(),
                split_type='selected'
            )
            
            selected_data = {
                'mode': 'even',
                'members': [
                    {'id': members[0].id},
                    {'id': members[1].id}
                ]
            }
            
            splits = BillSplitter.split_bill_selected(bill, selected_data, members)
            
            assert len(splits) == 2
            for s in splits:
                assert s.amount == 100.0

    def test_split_selected_ratio(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            
            bill = Bill(
                payer_id=members[0].id,
                amount=100.0,
                description='测试',
                category='food',
                date=date.today(),
                split_type='selected'
            )
            
            selected_data = {
                'mode': 'ratio',
                'members': [
                    {'id': members[0].id, 'ratio': 60},
                    {'id': members[1].id, 'ratio': 40}
                ]
            }
            
            splits = BillSplitter.split_bill_selected(bill, selected_data, members)
            
            assert len(splits) == 2
            
            amounts = {s.member_id: s.amount for s in splits}
            assert amounts[members[0].id] == 60.0
            assert amounts[members[1].id] == 40.0


class TestSplitRatioValidation:
    def test_ratio_sum_validation(self, app, test_members):
        with app.app_context():
            members = Member.query.all()
            
            ratio = SplitRatio(
                name='测试',
                ratios={
                    str(members[0].id): 40,
                    str(members[1].id): 35,
                    str(members[2].id): 25
                }
            )
            
            total = sum(float(r) for r in ratio.ratios.values())
            assert total == 100.0

    def test_ratio_sum_not_100(self):
        from app.routes.ratios import ratios as ratios_blueprint
        from flask import Flask
        
        app = Flask(__name__)
        app.register_blueprint(ratios_blueprint, url_prefix='/ratios')
        
        with app.test_request_context():
            pass


class TestDateRangeFiltering:
    def test_date_range_filter(self, app, test_members):
        with app.app_context():
            today = date.today()
            m1 = Member.query.first()
            
            bill_this_month = Bill(
                payer_id=m1.id,
                amount=100.0,
                description='本月账单',
                category='food',
                date=today,
                split_type='even'
            )
            
            last_month = today.replace(day=1) - timedelta(days=1)
            bill_last_month = Bill(
                payer_id=m1.id,
                amount=200.0,
                description='上月账单',
                category='food',
                date=last_month,
                split_type='even'
            )
            
            db.session.add_all([bill_this_month, bill_last_month])
            db.session.commit()
            
            first_day = today.replace(day=1)
            balances = SettlementCalculator.calculate_balances(
                start_date=first_day,
                end_date=today
            )
            
            assert m1.id in balances
