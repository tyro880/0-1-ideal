import requests
import json

BASE_URL = 'http://127.0.0.1:5001'

def print_response(title, response):
    print(f'\n=== {title} ===')
    print(f'Status: {response.status_code}')
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except:
        print(response.text)

print('=' * 60)
print('开始功能验证测试')
print('=' * 60)

print('\n--- 步骤 1: 添加 3 个成员 ---')

print('\n添加张三:')
response = requests.post(f'{BASE_URL}/members/', 
    json={'name': '张三', 'contact': '13800138001', 'room_info': '房间A'})
print_response('添加张三', response)
member1 = response.json()

print('\n添加李四:')
response = requests.post(f'{BASE_URL}/members/', 
    json={'name': '李四', 'contact': '13800138002', 'room_info': '房间B'})
print_response('添加李四', response)
member2 = response.json()

print('\n添加王五:')
response = requests.post(f'{BASE_URL}/members/', 
    json={'name': '王五', 'contact': '13800138003', 'room_info': '房间C'})
print_response('添加王五', response)
member3 = response.json()

print('\n--- 步骤 2: 获取成员列表确认 ---')
response = requests.get(f'{BASE_URL}/members/')
print_response('成员列表', response)
members = response.json()

print('\n--- 步骤 3: 添加账单 ---')

print('\n账单1: 张三付房租 3000 元，大家均摊')
from datetime import date
today = date.today().isoformat()

form_data = {
    'payer_id': member1['id'],
    'amount': '3000.00',
    'description': '房租',
    'category': 'rent',
    'date': today,
    'split_type': 'even'
}
response = requests.post(f'{BASE_URL}/bills/', data=form_data)
print_response('添加房租账单', response)

print('\n账单2: 李四付餐饮 150 元，大家均摊')
form_data = {
    'payer_id': member2['id'],
    'amount': '150.00',
    'description': '餐饮',
    'category': 'food',
    'date': today,
    'split_type': 'even'
}
response = requests.post(f'{BASE_URL}/bills/', data=form_data)
print_response('添加餐饮账单', response)

print('\n账单3: 王五付电费 200 元，只选张三和王五分摊（平均）')
selected_data = {
    'mode': 'even',
    'members': [
        {'id': member1['id']},
        {'id': member3['id']}
    ]
}
form_data = {
    'payer_id': member3['id'],
    'amount': '200.00',
    'description': '电费',
    'category': 'utilities',
    'date': today,
    'split_type': 'selected',
    'selected_members': json.dumps(selected_data)
}
response = requests.post(f'{BASE_URL}/bills/', data=form_data)
print_response('添加电费账单', response)

print('\n--- 步骤 4: 查看账单列表 ---')
response = requests.get(f'{BASE_URL}/bills/')
print_response('账单列表', response)

print('\n--- 步骤 5: 智能结算 - 查看余额 ---')
response = requests.get(f'{BASE_URL}/settlement/balances?date_range=this_month')
print_response('成员余额', response)
balances = response.json()

print('\n--- 步骤 6: 智能结算 - 最优转账方案 ---')
response = requests.get(f'{BASE_URL}/settlement/transfers?date_range=this_month')
print_response('转账方案', response)
transfers = response.json()

print('\n' + '=' * 60)
print('手动验证计算:')
print('=' * 60)

print("""
用户期望的计算:
- 张三净余额 = 3000(房租) + 100(电费一半) - 1000(房租分摊) - 50(餐饮分摊) - 100(电费分摊) = 1950(应收)
- 李四净余额 = 0 - 1000 - 50 - 0 = -1050(应付)
- 王五净余额 = 0 + 100(电费一半) - 1000 - 50 - 100 = -1050(应付)
- 最优解: 李四付给张三 1050，王五付给张三 1050，共 2 笔。
""")

print('\n系统计算的余额:')
for b in balances['balances']:
    status = '应收' if b['net'] >= 0 else '应付'
    print(f"  {b['member_name']}: 净余额 = {b['net']} ({status})")

print('\n系统计算的转账方案:')
for t in transfers['transfers']:
    print(f"  {t['from_name']} 应向 {t['to_name']} 支付 ¥{t['amount']}")

print('\n' + '=' * 60)
print('验证结果:')
print('=' * 60)

expected = {
    '张三': 1950,
    '李四': -1050,
    '王五': -1050
}

all_correct = True
for b in balances['balances']:
    expected_net = expected[b['member_name']]
    if abs(b['net'] - expected_net) > 0.01:
        print(f"❌ {b['member_name']}: 期望 {expected_net}, 实际 {b['net']}")
        all_correct = False
    else:
        print(f"✅ {b['member_name']}: {b['net']} (正确)")

expected_transfers = [
    {'from': '李四', 'to': '张三', 'amount': 1050},
    {'from': '王五', 'to': '张三', 'amount': 1050}
]

print(f'\n转账方案数量: {len(transfers["transfers"])} (期望 2 笔)')

transfer_dict = {}
for t in transfers['transfers']:
    key = f"{t['from_name']}→{t['to_name']}"
    transfer_dict[key] = t['amount']

for et in expected_transfers:
    key = f"{et['from']}→{et['to']}"
    if key in transfer_dict and abs(transfer_dict[key] - et['amount']) < 0.01:
        print(f"✅ {key}: ¥{transfer_dict[key]} (正确)")
    else:
        print(f"❌ 期望 {key}: ¥{et['amount']}")
        all_correct = False

if all_correct:
    print('\n🎉 所有验证通过！算法正确！')
else:
    print('\n⚠️  验证不通过，需要检查算法！')
